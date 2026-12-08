import sys
import pygame

import config as cfg
from game import WIDTH, HEIGHT, SNAKE_COLORS

FPS = 60
_fonts = {}


def font(size):
    if size not in _fonts:
        _fonts[size] = pygame.font.SysFont("arial", size, bold=True)
    return _fonts[size]


def text(surf, s, size, pos, color=(255, 255, 255), align="center"):
    img = font(size).render(s, True, color)
    surf.blit(img, img.get_rect(**{align: pos}))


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
        pygame.draw.rect(surf, (60, 140, 80) if hover else (40, 90, 60), self.rect, border_radius=10)
        pygame.draw.rect(surf, (190, 240, 200), self.rect, 2, border_radius=10)
        text(surf, self.text, 22, self.rect.center)

    def clicked(self, event):
        return (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and self.rect.collidepoint(event.pos))


def main_menu(screen, clock, name, db_ok):
    """Main menu with username entry. Returns (action, username)."""
    cx = WIDTH // 2
    buttons = {"play": Button("Play", (cx, 300)),
               "leaderboard": Button("Leaderboard", (cx, 360)),
               "settings": Button("Settings", (cx, 420)),
               "quit": Button("Quit", (cx, 480))}
    hint_until = 0
    while True:
        for e in pygame.event.get():
            action = None
            if e.type == pygame.QUIT:
                _quit()
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_RETURN:
                    action = "play"
                elif e.key == pygame.K_BACKSPACE:
                    name = name[:-1]
                elif e.unicode and e.unicode.isprintable() and len(name) < 20:
                    name += e.unicode
            for key, b in buttons.items():
                if b.clicked(e):
                    action = key
            if action == "quit":
                _quit()
            if action == "play" and not name.strip():
                hint_until = pygame.time.get_ticks() + 1500      # username is required
            elif action:
                return action, name.strip()

        screen.fill((15, 25, 20))
        text(screen, "SNAKE", 56, (cx, 90), (90, 230, 120))
        text(screen, "Username:", 22, (cx, 165), (190, 200, 190))
        box = pygame.Rect(0, 0, 300, 44)
        box.center = (cx, 210)
        pygame.draw.rect(screen, (30, 45, 40), box, border_radius=8)
        pygame.draw.rect(screen, (190, 240, 200), box, 2, border_radius=8)
        text(screen, name + "|", 24, box.center)
        if pygame.time.get_ticks() < hint_until:
            text(screen, "Enter a username first", 18, (cx, 252), (240, 90, 90))
        for b in buttons.values():
            b.draw(screen)
        status = "Database: connected" if db_ok else "Database: OFFLINE (results are not saved)"
        text(screen, status, 16, (cx, HEIGHT - 20), (90, 200, 120) if db_ok else (240, 120, 90))
        pygame.display.flip()
        clock.tick(FPS)


def settings_screen(screen, clock, settings, sfx):
    """Grid overlay, snake color and sound. Saved to settings.json."""
    cx = WIDTH // 2
    b_grid = Button("", (cx, 200), (280, 46))
    b_color = Button("", (cx, 270), (280, 46))
    b_sound = Button("", (cx, 340), (280, 46))
    b_back = Button("Back", (cx, 450))
    colors = list(SNAKE_COLORS)
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                _quit()
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                cfg.save_settings(settings)
                return
            if b_grid.clicked(e):
                settings["grid"] = not settings["grid"]
            if b_color.clicked(e):
                settings["snake_color"] = colors[(colors.index(settings["snake_color"]) + 1) % len(colors)]
            if b_sound.clicked(e):
                settings["sound"] = not settings["sound"]
                sfx.enabled = settings["sound"]          # applied immediately
            if b_back.clicked(e):
                cfg.save_settings(settings)
                return
        b_grid.text = f"Grid overlay: {'ON' if settings['grid'] else 'OFF'}"
        b_color.text = f"Snake color: {settings['snake_color']}"
        b_sound.text = f"Sound: {'ON' if settings['sound'] else 'OFF'}"
        screen.fill((15, 25, 20))
        text(screen, "SETTINGS", 44, (cx, 110), (90, 230, 120))
        for b in (b_grid, b_color, b_sound, b_back):
            b.draw(screen)
        color = SNAKE_COLORS[settings["snake_color"]]
        for i in range(4):                               # small snake preview
            pygame.draw.rect(screen, color, (cx + 160 + i * 21, 260, 20, 20))
        pygame.display.flip()
        clock.tick(FPS)


def leaderboard_screen(screen, clock, rows):
    """rows: list of (username, score, level, played_at) or None if the database is unavailable."""
    cx = WIDTH // 2
    b_back = Button("Back", (cx, HEIGHT - 40))
    head = (160, 180, 160)
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                _quit()
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                return
            if b_back.clicked(e):
                return
        screen.fill((15, 25, 20))
        text(screen, "TOP 10", 40, (cx, 45), (255, 210, 60))
        text(screen, "#", 18, (40, 100), head)
        text(screen, "Username", 18, (80, 100), head, align="midleft")
        text(screen, "Score", 18, (340, 100), head)
        text(screen, "Level", 18, (420, 100), head)
        text(screen, "Date", 18, (520, 100), head)
        if rows is None:
            text(screen, "Database unavailable", 24, (cx, 280), (240, 120, 90))
        elif not rows:
            text(screen, "No scores yet", 24, (cx, 280), head)
        else:
            for i, (name, score, level, played_at) in enumerate(rows):
                y = 140 + i * 36
                text(screen, str(i + 1), 20, (40, y))
                text(screen, str(name), 20, (80, y), align="midleft")
                text(screen, str(score), 20, (340, y))
                text(screen, str(level), 20, (420, y))
                text(screen, played_at.strftime("%Y-%m-%d"), 18, (520, y))
        b_back.draw(screen)
        pygame.display.flip()
        clock.tick(FPS)


def game_over_screen(screen, clock, score, level, best, saved):
    """best = personal best BEFORE this game. Returns 'retry' or 'menu'."""
    cx = WIDTH // 2
    b_retry = Button("Retry", (cx, 400))
    b_menu = Button("Main Menu", (cx, 465))
    new_best = score > best
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                _quit()
            if b_retry.clicked(e):
                return "retry"
            if b_menu.clicked(e):
                return "menu"
        screen.fill((15, 25, 20))
        text(screen, "GAME OVER", 52, (cx, 100), (230, 70, 70))
        text(screen, f"Score: {score}", 32, (cx, 190))
        text(screen, f"Level reached: {level}", 28, (cx, 240))
        text(screen, f"Personal best: {max(best, score)}", 28, (cx, 285), (255, 210, 60))
        if new_best:
            text(screen, "New personal best!", 24, (cx, 325), (90, 230, 120))
        status = "Result saved" if saved else "Database unavailable: result not saved"
        text(screen, status, 18, (cx, 360), (160, 180, 160) if saved else (240, 120, 90))
        b_retry.draw(screen)
        b_menu.draw(screen)
        pygame.display.flip()
        clock.tick(FPS)