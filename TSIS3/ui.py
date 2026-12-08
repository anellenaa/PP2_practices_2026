import sys
import pygame

import persistence
from racer import WIDTH, HEIGHT, FPS, CAR_COLORS

_fonts = {}


def font(size):
    if size not in _fonts:
        _fonts[size] = pygame.font.SysFont("arial", size, bold=True)
    return _fonts[size]


def text(surf, s, size, pos, color=(255, 255, 255), align="center"):
    img = font(size).render(s, True, color)
    surf.blit(img, img.get_rect(**{"center" if align == "center" else align: pos}))


def _quit():
    pygame.quit()
    sys.exit()


class Button:
    def __init__(self, label, center, size=(240, 46)):
        self.text = label
        self.rect = pygame.Rect(0, 0, *size)
        self.rect.center = center

    def draw(self, surf):
        hover = self.rect.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(surf, (90, 120, 200) if hover else (60, 70, 100), self.rect, border_radius=10)
        pygame.draw.rect(surf, (200, 210, 255), self.rect, 2, border_radius=10)
        text(surf, self.text, 22, self.rect.center)

    def clicked(self, event):
        return (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and self.rect.collidepoint(event.pos))


def main_menu(screen, clock):
    cx = WIDTH // 2
    buttons = {"play": Button("Play", (cx, 250)),
               "leaderboard": Button("Leaderboard", (cx, 320)),
               "settings": Button("Settings", (cx, 390)),
               "quit": Button("Quit", (cx, 460))}
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                _quit()
            for key, b in buttons.items():
                if b.clicked(e):
                    if key == "quit":
                        _quit()
                    return key
        screen.fill((20, 25, 40))
        text(screen, "RACER", 60, (cx, 130), (255, 210, 60))
        for b in buttons.values():
            b.draw(screen)
        pygame.display.flip()
        clock.tick(FPS)


def settings_screen(screen, clock, settings, sfx):
    cx = WIDTH // 2
    b_sound = Button("", (cx, 230), (260, 46))
    b_color = Button("", (cx, 300), (260, 46))
    b_diff = Button("", (cx, 370), (260, 46))
    b_back = Button("Back", (cx, 480))
    colors = list(CAR_COLORS)
    diffs = ["easy", "normal", "hard"]
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                _quit()
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                persistence.save_settings(settings)
                return
            if b_sound.clicked(e):
                settings["sound"] = not settings["sound"]
                sfx.enabled = settings["sound"]          # applied immediately
            if b_color.clicked(e):
                settings["car_color"] = colors[(colors.index(settings["car_color"]) + 1) % len(colors)]
            if b_diff.clicked(e):
                settings["difficulty"] = diffs[(diffs.index(settings["difficulty"]) + 1) % len(diffs)]
            if b_back.clicked(e):
                persistence.save_settings(settings)
                return
        b_sound.text = f"Sound: {'ON' if settings['sound'] else 'OFF'}"
        b_color.text = f"Car color: {settings['car_color']}"
        b_diff.text = f"Difficulty: {settings['difficulty']}"
        screen.fill((20, 25, 40))
        text(screen, "SETTINGS", 44, (cx, 120), (255, 210, 60))
        for b in (b_sound, b_color, b_diff, b_back):
            b.draw(screen)
        pygame.draw.rect(screen, CAR_COLORS[settings["car_color"]], (345, 280, 30, 40), border_radius=6)
        pygame.display.flip()
        clock.tick(FPS)


def username_screen(screen, clock, default=""):
    """Returns the entered name, or None if the player pressed Esc."""
    cx = WIDTH // 2
    name = default
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                _quit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    return None
                if e.key == pygame.K_RETURN and name.strip():
                    return name.strip()
                if e.key == pygame.K_BACKSPACE:
                    name = name[:-1]
                elif e.unicode and e.unicode.isprintable() and len(name) < 12:
                    name += e.unicode
        screen.fill((20, 25, 40))
        text(screen, "Enter your name", 34, (cx, 200))
        box = pygame.Rect(0, 0, 300, 50)
        box.center = (cx, 280)
        pygame.draw.rect(screen, (40, 50, 80), box, border_radius=8)
        pygame.draw.rect(screen, (200, 210, 255), box, 2, border_radius=8)
        text(screen, name + "|", 26, box.center)
        text(screen, "Enter - start    Esc - back", 18, (cx, 350), (160, 170, 200))
        pygame.display.flip()
        clock.tick(FPS)


def game_over_screen(screen, clock, result):
    cx = WIDTH // 2
    b_retry = Button("Retry", (cx, 430))
    b_menu = Button("Main Menu", (cx, 495))
    title = "FINISH!" if result["finished"] else "Game Over"
    color = (90, 230, 120) if result["finished"] else (230, 70, 70)
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                _quit()
            if b_retry.clicked(e):
                return "retry"
            if b_menu.clicked(e):
                return "menu"
        screen.fill((20, 25, 40))
        text(screen, title, 52, (cx, 130), color)
        text(screen, f"Score: {result['score']}", 32, (cx, 230))
        text(screen, f"Distance: {result['distance']} m", 28, (cx, 285))
        text(screen, f"Coins: {result['coins']}", 28, (cx, 330))
        b_retry.draw(screen)
        b_menu.draw(screen)
        pygame.display.flip()
        clock.tick(FPS)


def leaderboard_screen(screen, clock, entries):
    cx = WIDTH // 2
    b_back = Button("Back", (cx, 550))
    head = (160, 170, 200)
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                _quit()
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                return
            if b_back.clicked(e):
                return
        screen.fill((20, 25, 40))
        text(screen, "TOP 10", 40, (cx, 50), (255, 210, 60))
        text(screen, "#", 18, (30, 100), head)
        text(screen, "Name", 18, (60, 100), head, align="midleft")
        text(screen, "Score", 18, (270, 100), head)
        text(screen, "Dist", 18, (345, 100), head)
        for i, r in enumerate(entries[:10]):
            y = 140 + i * 38
            text(screen, str(i + 1), 20, (30, y))
            text(screen, str(r["name"]), 20, (60, y), align="midleft")
            text(screen, str(r["score"]), 20, (270, y))
            text(screen, f"{r['distance']}m", 20, (345, y))
        if not entries:
            text(screen, "No scores yet", 24, (cx, 300), head)
        b_back.draw(screen)
        pygame.display.flip()
        clock.tick(FPS)