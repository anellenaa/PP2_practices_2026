import random
import pygame

pygame.init()

WIDTH, HEIGHT = 400, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Racer")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 24)
small_font = pygame.font.SysFont("arial", 16, bold=True)
big_font = pygame.font.SysFont("arial", 48)

GRAY = (60, 60, 60)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (220, 40, 40)
BLUE = (40, 90, 220)

CAR_W, CAR_H = 40, 70
COIN_R = 14

# Coin weights: weight -> color (heavier coin = more points)
COIN_COLORS = {1: (205, 127, 50), 2: (200, 200, 200), 3: (255, 210, 0)}  # bronze, silver, gold

N = 10   # every N points the enemy becomes faster


def reset_game():
    """Create a fresh game state (used at start and after Game Over)."""
    player = pygame.Rect(WIDTH // 2 - CAR_W // 2, HEIGHT - CAR_H - 20, CAR_W, CAR_H)
    enemy = pygame.Rect(random.randint(0, WIDTH - CAR_W), -CAR_H, CAR_W, CAR_H)
    return player, enemy


player, enemy = reset_game()
coin = None          # coin is None when there is no coin on the road
coin_weight = 1
coins_collected = 0  # total weight of all collected coins
next_speedup = N     # score needed for the next enemy speed increase
enemy_speed = 5
line_offset = 0
game_over = False

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_r and game_over:
            player, enemy = reset_game()
            coin = None
            coins_collected = 0
            next_speedup = N
            enemy_speed = 5
            game_over = False

    if not game_over:
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] and player.left > 0:
            player.x -= 6
        if keys[pygame.K_RIGHT] and player.right < WIDTH:
            player.x += 6

        enemy.y += enemy_speed
        if enemy.top > HEIGHT:
            enemy.x = random.randint(0, WIDTH - CAR_W)
            enemy.bottom = 0

        # Random coin with a random weight (1, 2 or 3)
        if coin is None and random.random() < 0.02:
            coin = pygame.Rect(random.randint(0, WIDTH - COIN_R * 2), -COIN_R * 2, COIN_R * 2, COIN_R * 2)
            coin_weight = random.choice([1, 1, 1, 2, 2, 3])   # light coins are more common

        if coin is not None:
            coin.y += 4
            if coin.colliderect(player):
                coins_collected += coin_weight    # add the weight, not just +1
                coin = None
                # Enemy gets faster each time the player earns another N points
                if coins_collected >= next_speedup:
                    enemy_speed += 1
                    next_speedup += N
            elif coin.top > HEIGHT:
                coin = None

        if player.colliderect(enemy):
            game_over = True

    # ---------- Drawing ----------
    screen.fill(GRAY)
    line_offset = (line_offset + 5) % 60
    for y in range(-60, HEIGHT, 60):
        pygame.draw.rect(screen, WHITE, (WIDTH // 2 - 3, y + line_offset, 6, 30))

    pygame.draw.rect(screen, BLUE, player)
    pygame.draw.rect(screen, RED, enemy)
    if coin is not None:
        pygame.draw.circle(screen, COIN_COLORS[coin_weight], coin.center, COIN_R)
        label = small_font.render(str(coin_weight), True, BLACK)   # show the weight on the coin
        screen.blit(label, label.get_rect(center=coin.center))

    # Coins counter (top right) and enemy speed (top left)
    text = font.render(f"Coins: {coins_collected}", True, WHITE)
    screen.blit(text, (WIDTH - text.get_width() - 10, 10))
    speed_text = font.render(f"Speed: {enemy_speed}", True, WHITE)
    screen.blit(speed_text, (10, 10))

    if game_over:
        over = big_font.render("Game Over", True, WHITE)
        screen.blit(over, (WIDTH // 2 - over.get_width() // 2, HEIGHT // 2 - 40))
        hint = font.render("Press R to restart", True, WHITE)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT // 2 + 20))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()