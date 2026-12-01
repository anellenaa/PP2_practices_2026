import random
import pygame

pygame.init()

WIDTH, HEIGHT = 400, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Racer")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 24)
big_font = pygame.font.SysFont("arial", 48)

GRAY = (60, 60, 60)
WHITE = (255, 255, 255)
RED = (220, 40, 40)
BLUE = (40, 90, 220)
YELLOW = (255, 210, 0)

CAR_W, CAR_H = 40, 70
COIN_R = 12


def reset_game():
    """Create a fresh game state (used at start and after Game Over)."""
    player = pygame.Rect(WIDTH // 2 - CAR_W // 2, HEIGHT - CAR_H - 20, CAR_W, CAR_H)
    enemy = pygame.Rect(random.randint(0, WIDTH - CAR_W), -CAR_H, CAR_W, CAR_H)
    return player, enemy


player, enemy = reset_game()
coin = None          # coin is None when there is no coin on the road
coins_collected = 0
enemy_speed = 5
line_offset = 0      # used to animate the road lines
game_over = False

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        # Press R to restart after Game Over
        if event.type == pygame.KEYDOWN and event.key == pygame.K_r and game_over:
            player, enemy = reset_game()
            coin = None
            coins_collected = 0
            enemy_speed = 5
            game_over = False

    if not game_over:
        # Player movement with arrow keys, the car cannot leave the road
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] and player.left > 0:
            player.x -= 6
        if keys[pygame.K_RIGHT] and player.right < WIDTH:
            player.x += 6

        # Enemy moves down; when it leaves the screen it appears at the top again
        enemy.y += enemy_speed
        if enemy.top > HEIGHT:
            enemy.x = random.randint(0, WIDTH - CAR_W)
            enemy.bottom = 0

        # Coins appear randomly: every frame there is a small chance to spawn one
        if coin is None and random.random() < 0.02:
            coin = pygame.Rect(random.randint(0, WIDTH - COIN_R * 2), -COIN_R * 2, COIN_R * 2, COIN_R * 2)

        if coin is not None:
            coin.y += 4
            if coin.colliderect(player):      # player picked up the coin
                coins_collected += 1
                coin = None
            elif coin.top > HEIGHT:           # coin was missed
                coin = None

        # Collision with the enemy ends the game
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
        pygame.draw.circle(screen, YELLOW, coin.center, COIN_R)

    # Number of collected coins in the top right corner
    text = font.render(f"Coins: {coins_collected}", True, WHITE)
    screen.blit(text, (WIDTH - text.get_width() - 10, 10))

    if game_over:
        over = big_font.render("Game Over", True, WHITE)
        screen.blit(over, (WIDTH // 2 - over.get_width() // 2, HEIGHT // 2 - 40))
        hint = font.render("Press R to restart", True, WHITE)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT // 2 + 20))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()