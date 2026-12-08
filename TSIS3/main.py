import pygame

import persistence
import ui
from racer import Game, Sfx, WIDTH, HEIGHT, FPS


def run_game(screen, clock, settings, sfx):
    game = Game(settings, sfx)
    while not game.over:
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                game.over = True          # Esc ends the run
        game.update(pygame.key.get_pressed())
        game.draw(screen)
        pygame.display.flip()
    pygame.time.wait(400)
    return game.result()


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Racer")
    clock = pygame.time.Clock()

    settings = persistence.load_settings()
    sfx = Sfx(settings["sound"])
    name = ""
    state = "menu"

    while True:
        if state == "menu":
            state = ui.main_menu(screen, clock)
        elif state == "settings":
            ui.settings_screen(screen, clock, settings, sfx)
            state = "menu"
        elif state == "leaderboard":
            ui.leaderboard_screen(screen, clock, persistence.load_leaderboard())
            state = "menu"
        elif state == "play":
            entered = ui.username_screen(screen, clock, name)
            if entered is None:
                state = "menu"
            else:
                name = entered
                state = "game"
        elif state == "game":
            result = run_game(screen, clock, settings, sfx)
            persistence.add_score(name, result["score"], result["distance"], result["coins"])
            state = ui.game_over_screen(screen, clock, result)
            if state == "retry":
                state = "game"


if __name__ == "__main__":
    main()