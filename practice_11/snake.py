import random
import pygame

pygame.init()

CELL = 20
COLS, ROWS = 30, 25
HUD_H = 40
screen = pygame.display.set_mode((COLS * CELL, ROWS * CELL + HUD_H))
pygame.display.set_caption("Snake")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 24)
small_font = pygame.font.SysFont("arial", 14, bold=True)
big_font = pygame.font.SysFont("arial", 48)

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 200, 0)
DARK_GREEN = (0, 120, 0)
GRAY = (110, 110, 110)

# Food weights: weight -> color (heavier food = more points)
FOOD_COLORS = {1: (220, 40, 40), 2: (255, 140, 0), 3: (170, 60, 220)}
FOOD_LIFETIME = 6000    # food disappears after 6 seconds (in milliseconds)
SCORE_PER_LEVEL = 6     # next level every 6 points

walls = set()
for c in range(COLS):
    walls.add((c, 0))
    walls.add((c, ROWS - 1))
for r in range(ROWS):
    walls.add((0, r))
    walls.add((COLS - 1, r))


def new_food(snake):
    """Return (cell, weight, spawn_time): random free cell, random weight, current time."""
    free = [(c, r) for c in range(COLS) for r in range(ROWS)
            if (c, r) not in walls and (c, r) not in snake]
    weight = random.choice([1, 1, 1, 2, 2, 3])   # light food is more common
    return random.choice(free), weight, pygame.time.get_ticks()


def draw_cell(cell, color):
    c, r = cell
    pygame.draw.rect(screen, color, (c * CELL, r * CELL + HUD_H, CELL - 1, CELL - 1))


def reset_game():
    snake = [(COLS // 2, ROWS // 2), (COLS // 2 - 1, ROWS // 2), (COLS // 2 - 2, ROWS // 2)]
    return snake, (1, 0)


snake, direction = reset_game()
food, food_weight, food_time = new_food(snake)
score = 0
level = 1
speed = 8
game_over = False

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP and direction != (0, 1):
                direction = (0, -1)
            elif event.key == pygame.K_DOWN and direction != (0, -1):
                direction = (0, 1)
            elif event.key == pygame.K_LEFT and direction != (1, 0):
                direction = (-1, 0)
            elif event.key == pygame.K_RIGHT and direction != (-1, 0):
                direction = (1, 0)
            elif event.key == pygame.K_r and game_over:
                snake, direction = reset_game()
                food, food_weight, food_time = new_food(snake)
                score, level, speed = 0, 1, 8
                game_over = False

    if not game_over:
        head = (snake[0][0] + direction[0], snake[0][1] + direction[1])

        if head in walls or head in snake:
            game_over = True
        else:
            snake.insert(0, head)
            if head == food:
                score += food_weight                 # score grows by the food weight
                snake.extend([snake[-1]] * (food_weight - 1))   # heavier food = longer snake
                food, food_weight, food_time = new_food(snake)
                # Level depends on score, speed grows with level
                new_level = score // SCORE_PER_LEVEL + 1
                if new_level > level:
                    speed += 2 * (new_level - level)
                    level = new_level
            else:
                snake.pop()

        # Timer: if the food was not eaten in time, it disappears and a new one appears
        if pygame.time.get_ticks() - food_time > FOOD_LIFETIME:
            food, food_weight, food_time = new_food(snake)

    # ---------- Drawing ----------
    screen.fill(BLACK)
    for wall in walls:
        draw_cell(wall, GRAY)
    for i, part in enumerate(snake):
        draw_cell(part, DARK_GREEN if i == 0 else GREEN)
    draw_cell(food, FOOD_COLORS[food_weight])
    label = small_font.render(str(food_weight), True, WHITE)    # weight written on the food
    screen.blit(label, label.get_rect(center=(food[0] * CELL + CELL // 2, food[1] * CELL + HUD_H + CELL // 2)))

    # Score, level and the time left before the food disappears
    left = max(0, (FOOD_LIFETIME - (pygame.time.get_ticks() - food_time)) // 1000 + 1)
    hud = font.render(f"Score: {score}   Level: {level}   Food timer: {left}", True, WHITE)
    screen.blit(hud, (10, 8))

    if game_over:
        over = big_font.render("Game Over", True, WHITE)
        screen.blit(over, (COLS * CELL // 2 - over.get_width() // 2, ROWS * CELL // 2))
        hint = font.render("Press R to restart", True, WHITE)
        screen.blit(hint, (COLS * CELL // 2 - hint.get_width() // 2, ROWS * CELL // 2 + 60))

    pygame.display.flip()
    clock.tick(speed)

pygame.quit()