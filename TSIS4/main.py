import pygame

import db
import config as cfg
import ui
from game import Game, Sfx, WIDTH, HEIGHT


def run_game(screen, clock, settings, sfx, best):
    game = Game(settings, sfx, best)
    while not game.over:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    game.over = True              # Esc ends the run
                else:
                    game.turn(event.key)
        game.step()
        game.draw(screen)
        pygame.display.flip()
        clock.tick(game.speed)                    # speed = steps per second, as in Practice 10
    pygame.time.wait(400)
    return game


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Snake")
    clock = pygame.time.Clock()

    settings = cfg.load_settings()
    sfx = Sfx(settings["sound"])
    db_ok = db.init_db()
    name = ""
    state = "menu"

    while True:
        if state == "menu":
            state, name = ui.main_menu(screen, clock, name, db_ok)
        elif state == "settings":
            ui.settings_screen(screen, clock, settings, sfx)
            state = "menu"
        elif state == "leaderboard":
            ui.leaderboard_screen(screen, clock, db.top10())
            state = "menu"
        elif state in ("play", "game"):
            best = db.personal_best(name)         # personal best is shown during the game
            game = run_game(screen, clock, settings, sfx, best)
            if not db_ok:
                db_ok = db.init_db()              # try again in case the database was started later
            saved = db.save_result(name, game.score, game.level)
            state = ui.game_over_screen(screen, clock, game.score, game.level, best, saved)
            if state == "retry":
                state = "game"


if __name__ == "__main__":
    main()