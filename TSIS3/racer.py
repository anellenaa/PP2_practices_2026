import array
import random
import pygame

WIDTH, HEIGHT = 400, 600
FPS = 60
CAR_W, CAR_H = 40, 70
COIN_R = 14

LANES = 4                      # virtual lanes: used only for spawning obstacles
LANE_W = WIDTH // LANES
FINISH_DISTANCE = 1000         # meters to the finish line
METERS_PER_PX = 0.05

GRAY = (60, 60, 60)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (220, 40, 40)

CAR_COLORS = {"blue": (40, 90, 220), "red": (220, 40, 40),
              "green": (40, 170, 80), "yellow": (240, 200, 0)}
TRAFFIC_COLORS = [(220, 40, 40), (230, 230, 230), (150, 80, 200), (240, 140, 0)]
COIN_COLORS = {1: (205, 127, 50), 2: (200, 200, 200), 3: (255, 210, 0)}   # from Practice 11
POWER_COLORS = {"nitro": (255, 140, 0), "shield": (80, 170, 255), "repair": (80, 220, 100)}

# difficulty: (starting enemy speed, spawn interval multiplier: smaller = more frequent)
DIFFICULTY = {"easy": (4, 1.4), "normal": (5, 1.0), "hard": (6, 0.7)}

N = 10                         # from Practice 11: every N points the enemy gets faster
NITRO_FRAMES = 4 * FPS         # nitro lasts 4 seconds (task says 3-5)
BLOCKERS = ("traffic", "barrier", "pothole", "movingbarrier")   # touching these = crash


def lane_x(i):
    return i * LANE_W + LANE_W // 2


class Sfx:
    """Simple sounds generated in code (no sound files needed)."""

    def __init__(self, enabled=True):
        self.enabled = enabled
        self.sounds = {}
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1)
            self.sounds = {"coin": self._tone(880, 80),
                           "power": self._tone(660, 160),
                           "crash": self._tone(110, 400)}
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


class Obj:
    """Any object on the road: car, obstacle, coin, power-up."""

    def __init__(self, kind, cx, w, h, **kw):
        self.kind = kind
        self.rect = pygame.Rect(0, 0, w, h)
        self.rect.midbottom = (cx, 0)      # spawns just above the top edge of the screen
        self.vx = 0
        self.ttl = None                    # lifetime in frames (for power-ups)
        self.value = 0
        self.ptype = None
        self.color = None
        self.__dict__.update(kw)


class Game:
    def __init__(self, settings, sfx):
        self.sfx = sfx
        self.car_color = CAR_COLORS.get(settings["car_color"], CAR_COLORS["blue"])
        self.enemy_speed, self.spawn_mult = DIFFICULTY.get(settings["difficulty"], DIFFICULTY["normal"])

        self.font = pygame.font.SysFont("arial", 24)
        self.hud_font = pygame.font.SysFont("arial", 18)
        self.small_font = pygame.font.SysFont("arial", 16, bold=True)

        self.player = pygame.Rect(WIDTH // 2 - CAR_W // 2, HEIGHT - CAR_H - 20, CAR_W, CAR_H)
        self.objs = []
        self.coins_collected = 0     # total weight of collected coins (Practice 11)
        self.next_speedup = N        # (Practice 11)
        self.distance = 0.0
        self.bonus = 0
        self.line_offset = 0
        self.scroll = 5
        self.active = None           # [type, frames left or None]
        self.slow = 0                # frames of slowdown (oil / speed bump)
        self.boost = 0               # frames of speed-up (nitro strip)
        self.over = False
        self.finished = False
        self.timers = {"traffic": 60, "hazard": 120, "power": 400, "event": 480}

    # ---------- properties ----------
    @property
    def level(self):
        return int(self.distance // 200)

    @property
    def score(self):
        return int(self.coins_collected * 10 + self.distance + self.bonus)

    def result(self):
        return {"score": self.score, "distance": int(self.distance),
                "coins": self.coins_collected, "finished": self.finished}

    # ---------- safe spawn logic ----------
    def _free_lanes(self):
        """Lanes that have no blocking objects near the top of the screen."""
        busy = set()
        for o in self.objs:
            if o.kind in BLOCKERS and o.rect.top < 260:
                for l in range(LANES):
                    if o.rect.right > l * LANE_W and o.rect.left < (l + 1) * LANE_W:
                        busy.add(l)
        return [l for l in range(LANES) if l not in busy]

    def _pick_lane(self):
        free = self._free_lanes()
        # after spawning, at least one lane must stay free
        return random.choice(free) if len(free) >= 2 else None

    def _clear(self, rect, pad=15):
        """True if a new object does not overlap other objects in the spawn zone."""
        zone = rect.inflate(pad * 2, pad * 2)
        return not any(zone.colliderect(o.rect) for o in self.objs if o.rect.top < 200)

    def _interval(self, lo, hi):
        # the farther the player drives, the more often objects appear
        return max(20, int(random.randint(lo, hi) * self.spawn_mult / (1 + 0.15 * self.level)))

    def _spawn(self):
        t = self.timers
        for k in t:
            t[k] -= 1

        # traffic cars (the enemies from Practice 10)
        if t["traffic"] <= 0:
            t["traffic"] = self._interval(70, 130)
            lane = self._pick_lane()
            if lane is not None:
                self.objs.append(Obj("traffic", lane_x(lane), CAR_W, CAR_H,
                                     color=random.choice(TRAFFIC_COLORS)))

        # lane hazards
        if t["hazard"] <= 0:
            t["hazard"] = self._interval(100, 200)
            lane = self._pick_lane()
            if lane is not None:
                kind = random.choice(["barrier", "oil", "pothole"])
                w, h = {"barrier": (80, 22), "oil": (70, 44), "pothole": (44, 32)}[kind]
                self.objs.append(Obj(kind, lane_x(lane), w, h))

        # coins with a random weight (Practice 10-11)
        if not any(o.kind == "coin" for o in self.objs) and random.random() < 0.02:
            weight = random.choice([1, 1, 1, 2, 2, 3])
            coin = Obj("coin", random.randint(COIN_R, WIDTH - COIN_R), COIN_R * 2, COIN_R * 2,
                       value=weight, color=COIN_COLORS[weight])
            if self._clear(coin.rect, 10):
                self.objs.append(coin)

        # power-ups (they disappear if not collected)
        if t["power"] <= 0:
            p = Obj("powerup", random.randint(30, WIDTH - 30), 34, 34,
                    ptype=random.choice(["nitro", "shield", "repair"]), ttl=6 * FPS)
            if self._clear(p.rect, 10):
                self.objs.append(p)
                t["power"] = random.randint(420, 720)
            else:
                t["power"] = 15      # try again soon

        # dynamic road events
        if t["event"] <= 0:
            t["event"] = self._interval(480, 840)
            kind = random.choice(["movingbarrier", "speedbump", "nitrostrip"])
            if kind == "movingbarrier":
                if len(self._free_lanes()) == LANES:
                    self.objs.append(Obj("movingbarrier", random.randint(50, WIDTH - 50), 90, 22,
                                         vx=random.choice([-3, 3])))
            elif kind == "speedbump":
                self.objs.append(Obj("speedbump", WIDTH // 2, LANE_W * 2 - 10, 18))
            else:
                self.objs.append(Obj("nitrostrip", lane_x(random.randrange(LANES)), LANE_W - 20, 90))

    # ---------- game logic ----------
    def _crash(self, o):
        """Returns True if the game is over."""
        if self.active and self.active[0] == "shield":
            self.active = None           # the shield absorbs one hit
            self.objs.remove(o)
            self.sfx.play("power")
            return False
        self.over = True
        self.sfx.play("crash")
        return True

    def _pickup(self, o):
        if o.ptype == "repair":
            # instantly remove the nearest obstacle / car ahead of the player
            ahead = [t for t in self.objs if t.kind in BLOCKERS and t.rect.bottom < self.player.top]
            if ahead:
                self.objs.remove(max(ahead, key=lambda t: t.rect.bottom))
        elif self.active is not None:
            return                       # only one power-up at a time: this one stays on the road
        else:
            self.active = [o.ptype, NITRO_FRAMES if o.ptype == "nitro" else None]
        self.objs.remove(o)
        self.bonus += 50
        self.sfx.play("power")

    def update(self, keys):
        if self.over:
            return

        # road scroll speed
        scroll = 5
        if self.active and self.active[0] == "nitro":
            scroll += 4
        if self.boost > 0:
            scroll += 3
            self.boost -= 1
        if self.slow > 0:
            scroll = max(2, scroll - 3)
            self.slow -= 1
        self.scroll = scroll

        # player movement (same as Practice 10)
        if (keys[pygame.K_LEFT] or keys[pygame.K_a]) and self.player.left > 0:
            self.player.x -= 6
        if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) and self.player.right < WIDTH:
            self.player.x += 6

        # distance and finish
        self.distance += scroll * METERS_PER_PX
        if self.distance >= FINISH_DISTANCE:
            self.distance = FINISH_DISTANCE
            self.finished = True
            self.over = True
            self.bonus += 500
            return

        # active power-up timer
        if self.active and self.active[1] is not None:
            self.active[1] -= 1
            if self.active[1] <= 0:
                self.active = None

        self._spawn()

        # move objects
        for o in self.objs[:]:
            dy = scroll
            if o.kind == "traffic":
                dy = max(1, scroll + self.enemy_speed - 5)   # enemy speed grows (Practice 11)
            o.rect.y += dy
            if o.kind == "movingbarrier":
                o.rect.x += o.vx
                if o.rect.left < 0 or o.rect.right > WIDTH:
                    o.vx = -o.vx
            if o.ttl is not None:
                o.ttl -= 1
                if o.ttl <= 0:
                    self.objs.remove(o)
                    continue
            if o.rect.top > HEIGHT:
                self.objs.remove(o)

        # collisions
        hit = self.player.inflate(-8, -10)
        for o in self.objs[:]:
            if not hit.colliderect(o.rect):
                continue
            k = o.kind
            if k == "coin":
                self.coins_collected += o.value
                self.objs.remove(o)
                self.sfx.play("coin")
                while self.coins_collected >= self.next_speedup:   # Practice 11
                    self.enemy_speed += 1
                    self.next_speedup += N
            elif k == "powerup":
                self._pickup(o)
            elif k in BLOCKERS:
                if self._crash(o):
                    return
            elif k == "oil":
                self.slow = 90
            elif k == "speedbump":
                self.slow = 40
            elif k == "nitrostrip":
                self.boost = 120

    # ---------- drawing ----------
    def draw(self, screen):
        screen.fill(GRAY)
        self.line_offset = (self.line_offset + self.scroll) % 60
        for i in range(1, LANES):
            for y in range(-60, HEIGHT, 60):
                pygame.draw.rect(screen, WHITE, (i * LANE_W - 3, y + self.line_offset, 6, 30))

        for o in self.objs:
            self._draw_obj(screen, o)

        self._draw_car(screen, self.player, self.car_color)
        if self.active and self.active[0] == "shield":
            pygame.draw.ellipse(screen, POWER_COLORS["shield"], self.player.inflate(24, 24), 3)
        if self.active and self.active[0] == "nitro":
            p = self.player
            pygame.draw.polygon(screen, (255, 140, 0),
                                [(p.centerx - 10, p.bottom), (p.centerx + 10, p.bottom),
                                 (p.centerx, p.bottom + 25)])
        self._draw_hud(screen)

    @staticmethod
    def _draw_car(screen, rect, color):
        pygame.draw.rect(screen, color, rect, border_radius=6)
        pygame.draw.rect(screen, (170, 220, 255), (rect.x + 6, rect.y + 14, rect.w - 12, 14), border_radius=3)
        pygame.draw.rect(screen, (170, 220, 255), (rect.x + 6, rect.y + 44, rect.w - 12, 10), border_radius=3)

    def _draw_obj(self, screen, o):
        r, k = o.rect, o.kind
        if k == "traffic":
            self._draw_car(screen, r, o.color)
        elif k == "barrier":
            pygame.draw.rect(screen, WHITE, r)
            for x in range(0, r.w, 20):
                pygame.draw.rect(screen, RED, (r.x + x, r.y, 10, r.h))
        elif k == "movingbarrier":
            pygame.draw.rect(screen, (255, 200, 0), r)
            for x in range(0, r.w, 20):
                pygame.draw.rect(screen, BLACK, (r.x + x, r.y, 10, r.h))
        elif k == "oil":
            pygame.draw.ellipse(screen, (15, 15, 25), r)
        elif k == "pothole":
            pygame.draw.ellipse(screen, (25, 25, 25), r)
            pygame.draw.ellipse(screen, (110, 110, 110), r, 2)
        elif k == "speedbump":
            pygame.draw.rect(screen, (230, 200, 40), r, border_radius=6)
            for x in range(0, r.w, 24):
                pygame.draw.rect(screen, BLACK, (r.x + x, r.y, 12, r.h))
        elif k == "nitrostrip":
            pygame.draw.rect(screen, (40, 200, 90), r)
            pygame.draw.polygon(screen, WHITE, [(r.centerx, r.y + 10), (r.x + 12, r.bottom - 10),
                                                (r.right - 12, r.bottom - 10)])
        elif k == "coin":
            pygame.draw.circle(screen, o.color, r.center, COIN_R)
            label = self.small_font.render(str(o.value), True, BLACK)   # coin weight
            screen.blit(label, label.get_rect(center=r.center))
        elif k == "powerup":
            if o.ttl < 120 and (o.ttl // 8) % 2 == 0:
                return                                                   # blinks before disappearing
            pygame.draw.circle(screen, POWER_COLORS[o.ptype], r.center, 17)
            pygame.draw.circle(screen, WHITE, r.center, 17, 2)
            label = self.small_font.render(o.ptype[0].upper(), True, WHITE)
            screen.blit(label, label.get_rect(center=r.center))

    def _draw_hud(self, screen):
        # as in Practice 11: Speed on the left, Coins on the right
        speed_text = self.font.render(f"Speed: {self.enemy_speed}", True, WHITE)
        screen.blit(speed_text, (10, 10))
        text = self.font.render(f"Coins: {self.coins_collected}", True, WHITE)
        screen.blit(text, (WIDTH - text.get_width() - 10, 10))

        # score and distance
        score = self.hud_font.render(f"Score: {self.score}", True, WHITE)
        screen.blit(score, (10, 40))
        left = max(0, FINISH_DISTANCE - int(self.distance))
        dist = self.hud_font.render(f"{int(self.distance)}/{FINISH_DISTANCE} m  (left {left})", True, WHITE)
        screen.blit(dist, (WIDTH - dist.get_width() - 10, 40))

        # progress bar to the finish
        pygame.draw.rect(screen, (30, 30, 30), (0, 66, WIDTH, 6))
        pygame.draw.rect(screen, (80, 220, 100), (0, 66, int(WIDTH * self.distance / FINISH_DISTANCE), 6))

        # active power-up and remaining time
        if self.active:
            name, frames = self.active
            label = name.upper() + ": " + (f"{frames / FPS:.1f}s" if frames is not None else "until hit")
            img = self.font.render(label, True, POWER_COLORS[name])
            screen.blit(img, img.get_rect(midtop=(WIDTH // 2, 82)))