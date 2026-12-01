import random
import pygame

pygame.init()

CELL = 20                  # size of one grid cell in pixels
COLS, ROWS = 30, 25        # grid size (the border cells are walls)
HUD_H = 40                 # top panel with score and level
screen = pygame.display.set_mode((COLS * CELL, ROWS * CELL + HUD_H))
pygame.display.set_caption("Snake")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 24)
big_font = pygame.font.SysFont("arial", 48)

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 200, 0)
DARK_GREEN = (0, 120, 0)
RED = (220, 40, 40)
GRAY = (110, 110, 110)

# Walls: all cells on the border of the grid
walls = set()
for c in range(COLS):
    walls.add((c, 0))
    walls.add((c, ROWS - 1))
for r in range(ROWS):
    walls.add((0, r))
    walls.add((COLS - 1, r))


def random_food(snake):
    """Return a random cell that is not a wall and not part of the snake."""
    free = [(c, r) for c in range(COLS) for r in range(ROWS)
            if (c, r) not in walls and (c, r) not in snake]
    return random.choice(free)


def reset_game():
    """Create a fresh game state (used at start and after Game Over)."""
    snake = [(COLS // 2, ROWS // 2), (COLS // 2 - 1, ROWS // 2), (COLS // 2 - 2, ROWS // 2)]
    return snake, (1, 0), random_food(snake)


def draw_cell(cell, color):
    c, r = cell
    pygame.draw.rect(screen, color, (c * CELL, r * CELL + HUD_H, CELL - 1, CELL - 1))


snake, direction, food = reset_game()
score = 0
level = 1
foods_in_level = 0      # foods eaten on the current level
FOODS_PER_LEVEL = 4     # eat 4 foods -> next level
speed = 8               # frames per second = snake speed
game_over = False

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            # The snake cannot turn back into itself
            if event.key == pygame.K_UP and direction != (0, 1):
                direction = (0, -1)
            elif event.key == pygame.K_DOWN and direction != (0, -1):
                direction = (0, 1)
            elif event.key == pygame.K_LEFT and direction != (1, 0):
                direction = (-1, 0)
            elif event.key == pygame.K_RIGHT and direction != (-1, 0):
                direction = (1, 0)
            elif event.key == pygame.K_r and game_over:
                snake, direction, food = reset_game()
                score, level, foods_in_level, speed = 0, 1, 0, 8
                game_over = False

    if not game_over:
        # New head position = old head + direction
        head = (snake[0][0] + direction[0], snake[0][1] + direction[1])

        # Game over if the snake hits a wall (leaves the playing area) or itself
        if head in walls or head in snake:
            game_over = True
        else:
            snake.insert(0, head)
            if head == food:
                score += 1
                foods_in_level += 1
                food = random_food(snake)
                # Next level: faster snake
                if foods_in_level == FOODS_PER_LEVEL:
                    level += 1
                    foods_in_level = 0
                    speed += 2
            else:
                snake.pop()   # no food eaten: the tail moves forward

    # ---------- Drawing ----------
    screen.fill(BLACK)
    for wall in walls:
        draw_cell(wall, GRAY)
    for i, part in enumerate(snake):
        draw_cell(part, DARK_GREEN if i == 0 else GREEN)
    draw_cell(food, RED)

    # Score and level counters
    hud = font.render(f"Score: {score}   Level: {level}", True, WHITE)
    screen.blit(hud, (10, 8))

    if game_over:
        over = big_font.render("Game Over", True, WHITE)
        screen.blit(over, (COLS * CELL // 2 - over.get_width() // 2, ROWS * CELL // 2))
        hint = font.render("Press R to restart", True, WHITE)
        screen.blit(hint, (COLS * CELL // 2 - hint.get_width() // 2, ROWS * CELL // 2 + 60))

    pygame.display.flip()
    clock.tick(speed)

pygame.quit()