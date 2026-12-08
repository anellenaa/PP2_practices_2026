import array
import random
import pygame

CELL = 20
COLS, ROWS = 30, 25
HUD_H = 60                     # two rows: score/level/timer and best/power-up
WIDTH, HEIGHT = COLS * CELL, ROWS * CELL + HUD_H

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (110, 110, 110)
GRID = (35, 35, 35)
OBSTACLE = (160, 100, 40)

SNAKE_COLORS = {"green": (0, 200, 0), "blue": (60, 140, 255),
                "yellow": (240, 200, 0), "pink": (240, 100, 170)}

# From Practice 11: food weights, food timer, level every 6 points
FOOD_COLORS = {1: (220, 40, 40), 2: (255, 140, 0), 3: (170, 60, 220)}
FOOD_LIFETIME = 6000           # milliseconds
SCORE_PER_LEVEL = 6

POISON_COLOR = (110, 0, 40)
POISON_LIFETIME = 8000
POWER_LIFETIME = 8000          # a power-up disappears from the field after 8 s
POWER_DURATION = 5000          # speed / slow effect lasts 5 s; shield lasts until it is used
# type -> (name, color, symbol)
POWER_INFO = {"speed": ("SPEED", (255, 160, 0), "+"),
              "slow": ("SLOW", (0, 200, 220), "-"),
              "shield": ("SHIELD", (200, 220, 255), "O")}
OBSTACLE_START_LEVEL = 3

KEY_DIRS = {pygame.K_UP: (0, -1), pygame.K_w: (0, -1),
            pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
            pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0),
            pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0)}

# Walls: all cells on the border of the grid (same as Practice 10)
walls = set()
for c in range(COLS):
    walls.add((c, 0))
    walls.add((c, ROWS - 1))
for r in range(ROWS):
    walls.add((0, r))
    walls.add((COLS - 1, r))


class Sfx:
    """Simple sounds generated in code (no sound files needed)."""

    def __init__(self, enabled=True):
        self.enabled = enabled
        self.sounds = {}
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1)
            self.sounds = {"eat": self._tone(880, 70), "bad": self._tone(220, 200),
                           "power": self._tone(660, 150), "over": self._tone(110, 400)}
        except Exception:
            self.sounds = {}

    @staticmethod
    def _tone(freq, ms):
        rate = 22050
        buf = array.array("h")
        for i in range(int(rate * ms / 1000)):
            buf.append(5000 if (i * freq * 2 // rate) % 2 == 0 else -5000)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()


class Game:
    def __init__(self, settings, sfx, best):
        self.settings = settings
        self.sfx = sfx
        self.best = best                 # personal best loaded from the database
        self.font = pygame.font.SysFont("arial", 24)
        self.hud_font = pygame.font.SysFont("arial", 18)
        self.small_font = pygame.font.SysFont("arial", 14, bold=True)

        self.snake = [(COLS // 2, ROWS // 2), (COLS // 2 - 1, ROWS // 2), (COLS // 2 - 2, ROWS // 2)]
        self.direction = (1, 0)
        self.last_move = (1, 0)          # direction of the last real step (blocks 180-degree turns)
        self.score = 0
        self.level = 1
        self.base_speed = 8
        self.over = False

        self.blocks = set()              # obstacles inside the field (from level 3)
        self.poison = None               # (cell, spawn_time)
        self.power = None                # (cell, type, spawn_time)
        self.active = None               # [type, end_time or None]
        now = pygame.time.get_ticks()
        self.next_poison = now + 10000
        self.next_power = now + 8000
        self.food = None
        self._new_food()

    # ---------- helpers ----------
    @property
    def speed(self):
        s = self.base_speed
        if self.active and self.active[0] == "speed":
            s += 5
        elif self.active and self.active[0] == "slow":
            s = max(4, s - 5)
        return s

    def _item_cells(self):
        cells = set()
        if self.food:
            cells.add(self.food)
        if self.poison:
            cells.add(self.poison[0])
        if self.power:
            cells.add(self.power[0])
        return cells

    def _random_free_cell(self):
        """Random cell that is not a wall, obstacle, snake part or another item."""
        taken = set(self.snake) | walls | self.blocks | self._item_cells()
        free = [(c, r) for c in range(COLS) for r in range(ROWS) if (c, r) not in taken]
        return random.choice(free) if free else None

    def _new_food(self):
        self.food = None
        cell = self._random_free_cell()
        if cell is None:                 # the board is full
            self.over = True
            return
        self.food = cell
        self.food_weight = random.choice([1, 1, 1, 2, 2, 3])   # light food is more common
        self.food_time = pygame.time.get_ticks()

    def _all_reachable(self):
        """True if every free cell can be reached from the snake head (obstacles never trap the snake)."""
        free = {(c, r) for c in range(COLS) for r in range(ROWS)
                if (c, r) not in walls and (c, r) not in self.blocks}
        start = self.snake[0]
        seen = {start}
        stack = [start]
        while stack:
            c, r = stack.pop()
            for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (c + dc, r + dr)
                if n in free and n not in seen:
                    seen.add(n)
                    stack.append(n)
        return len(seen) == len(free)

    def _generate_blocks(self):
        """Place new obstacles: more of them on every level, never near the head or on items."""
        self.blocks = set()
        count = min(4 + 2 * (self.level - OBSTACLE_START_LEVEL), 20)
        head = self.snake[0]
        taken = set(self.snake) | walls | self._item_cells()
        for _ in range(300):
            if len(self.blocks) >= count:
                break
            cell = (random.randint(1, COLS - 2), random.randint(1, ROWS - 2))
            if cell in taken or cell in self.blocks:
                continue
            if abs(cell[0] - head[0]) <= 3 and abs(cell[1] - head[1]) <= 3:
                continue                 # keep a safe zone around the head
            self.blocks.add(cell)
            if not self._all_reachable():
                self.blocks.discard(cell)

    def _end(self):
        self.over = True
        self.sfx.play("over")

    # ---------- input ----------
    def turn(self, key):
        d = KEY_DIRS.get(key)
        if d and d != (-self.last_move[0], -self.last_move[1]):
            self.direction = d

    # ---------- one game step ----------
    def _update_timers(self, now):
        # Active effect ends
        if self.active and self.active[1] is not None and now >= self.active[1]:
            self.active = None

        # Food disappears after a timer (Practice 11)
        if now - self.food_time > FOOD_LIFETIME:
            self._new_food()

        # Poison food: appears from time to time, only when the snake is long enough
        if self.poison and now - self.poison[1] > POISON_LIFETIME:
            self.poison = None
        elif self.poison is None and now >= self.next_poison and len(self.snake) > 4:
            cell = self._random_free_cell()
            if cell:
                self.poison = (cell, now)
                self.next_poison = now + random.randint(8000, 14000)

        # Power-ups: disappear from the field if not collected
        if self.power and now - self.power[2] > POWER_LIFETIME:
            self.power = None
        elif self.power is None and now >= self.next_power:
            cell = self._random_free_cell()
            if cell:
                self.power = (cell, random.choice(list(POWER_INFO)), now)
                self.next_power = now + random.randint(10000, 18000)

    def step(self):
        if self.over:
            return
        now = pygame.time.get_ticks()
        self._update_timers(now)
        if self.over:
            return

        head = (self.snake[0][0] + self.direction[0], self.snake[0][1] + self.direction[1])

        # Wall or obstacle: the shield absorbs one hit, otherwise game over
        if head in walls or head in self.blocks:
            if self.active and self.active[0] == "shield":
                self.active = None
                self.sfx.play("power")   # the snake stays in place this step: turn away!
                return
            self._end()
            return
        if head in self.snake:
            self._end()
            return

        self.last_move = self.direction
        self.snake.insert(0, head)

        if head == self.food:
            self.score += self.food_weight                                   # score grows by the food weight
            self.snake.extend([self.snake[-1]] * (self.food_weight - 1))     # heavier food = longer snake
            self.sfx.play("eat")
            self._new_food()
            # Level depends on score, speed grows with level
            new_level = self.score // SCORE_PER_LEVEL + 1
            if new_level > self.level:
                self.base_speed += 2 * (new_level - self.level)
                self.level = new_level
                if self.level >= OBSTACLE_START_LEVEL:
                    self._generate_blocks()
        else:
            self.snake.pop()

        # Poison: the snake loses 2 segments; if it becomes too short, game over
        if self.poison and head == self.poison[0]:
            self.poison = None
            self.sfx.play("bad")
            if len(self.snake) - 2 <= 1:
                self._end()
                return
            del self.snake[-2:]

        # Power-up: only one effect is active at a time (the new one replaces the old one)
        if self.power and head == self.power[0]:
            ptype = self.power[1]
            self.active = [ptype, None if ptype == "shield" else now + POWER_DURATION]
            self.power = None
            self.sfx.play("power")

    # ---------- drawing ----------
    @staticmethod
    def _draw_cell(screen, cell, color):
        c, r = cell
        pygame.draw.rect(screen, color, (c * CELL, r * CELL + HUD_H, CELL - 1, CELL - 1))

    def _label(self, screen, cell, s, color=WHITE):
        img = self.small_font.render(s, True, color)
        screen.blit(img, img.get_rect(center=(cell[0] * CELL + CELL // 2,
                                              cell[1] * CELL + HUD_H + CELL // 2)))

    def draw(self, screen):
        now = pygame.time.get_ticks()
        screen.fill(BLACK)

        if self.settings.get("grid"):    # optional grid overlay
            for c in range(COLS + 1):
                pygame.draw.line(screen, GRID, (c * CELL, HUD_H), (c * CELL, HEIGHT))
            for r in range(ROWS + 1):
                pygame.draw.line(screen, GRID, (0, HUD_H + r * CELL), (WIDTH, HUD_H + r * CELL))

        for wall in walls:
            self._draw_cell(screen, wall, GRAY)
        for block in self.blocks:
            self._draw_cell(screen, block, OBSTACLE)

        body = SNAKE_COLORS.get(self.settings.get("snake_color"), SNAKE_COLORS["green"])
        dark = tuple(int(v * 0.6) for v in body)
        for i, part in enumerate(self.snake):
            self._draw_cell(screen, part, dark if i == 0 else body)
        if self.active and self.active[0] == "shield":
            c, r = self.snake[0]
            pygame.draw.rect(screen, POWER_INFO["shield"][1],
                             (c * CELL - 2, r * CELL + HUD_H - 2, CELL + 3, CELL + 3), 2)

        if self.food:
            self._draw_cell(screen, self.food, FOOD_COLORS[self.food_weight])
            self._label(screen, self.food, str(self.food_weight))        # weight written on the food
        if self.poison:
            self._draw_cell(screen, self.poison[0], POISON_COLOR)
            self._label(screen, self.poison[0], "X")
        if self.power:
            _, color, symbol = POWER_INFO[self.power[1]]
            cell = self.power[0]
            center = (cell[0] * CELL + CELL // 2, cell[1] * CELL + HUD_H + CELL // 2)
            pygame.draw.circle(screen, color, center, CELL // 2 - 1)
            self._label(screen, cell, symbol, BLACK)

        # HUD row 1: score, level, time left before the food disappears
        left = max(0, (FOOD_LIFETIME - (now - self.food_time)) // 1000 + 1)
        hud = self.font.render(f"Score: {self.score}   Level: {self.level}   Food timer: {left}", True, WHITE)
        screen.blit(hud, (10, 6))
        # HUD row 2: personal best and active power-up
        best = self.hud_font.render(f"Best: {max(self.best, self.score)}", True, (255, 210, 60))
        screen.blit(best, (10, 36))
        if self.active:
            name, color, _ = POWER_INFO[self.active[0]]
            if self.active[1] is None:
                label = f"{name}: ready"
            else:
                label = f"{name}: {max(0, self.active[1] - now) // 1000 + 1}s"
            img = self.hud_font.render(label, True, color)
            screen.blit(img, (WIDTH - img.get_width() - 10, 36))