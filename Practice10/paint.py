import math
import pygame

pygame.init()


def draw_shape(surface, tool, color, start, end, size=2):
    """Draw one shape on a surface. start = where the mouse was pressed, end = current mouse position."""
    x1, y1 = start
    x2, y2 = end
    dx, dy = x2 - x1, y2 - y1

    if tool == "rect":
        # Rectangle: opposite corners are start and end
        rect = pygame.Rect(min(x1, x2), min(y1, y2), abs(dx), abs(dy))
        pygame.draw.rect(surface, color, rect, size)

    elif tool == "circle":
        # Circle: start is the center, distance to the mouse is the radius
        radius = int(math.hypot(dx, dy))
        if radius > 0:
            pygame.draw.circle(surface, color, start, radius, size)


WIDTH, HEIGHT = 900, 650
TOOLBAR_H = 60  # top panel height; the canvas starts below it
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Paint")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 16)

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# Color palette (clickable squares in the toolbar)
PALETTE = [(0, 0, 0), (255, 0, 0), (0, 160, 0), (0, 0, 255),
           (255, 220, 0), (255, 120, 0), (150, 0, 200)]

# Keyboard shortcuts -> tool names
TOOL_KEYS = {
    pygame.K_p: "pencil",
    pygame.K_e: "eraser",
    pygame.K_r: "rect",
    pygame.K_c: "circle",
}
SHAPES = ["rect", "circle"]

# The canvas is a separate surface, so the toolbar never gets painted over
canvas = pygame.Surface((WIDTH, HEIGHT - TOOLBAR_H))
canvas.fill(WHITE)

tool = "pencil"
color = BLACK
size = 3
drawing = False
start_pos = (0, 0)
last_pos = (0, 0)


def to_canvas(pos):
    """Convert screen coordinates to canvas coordinates."""
    return pos[0], pos[1] - TOOLBAR_H


def draw_toolbar():
    pygame.draw.rect(screen, (220, 220, 220), (0, 0, WIDTH, TOOLBAR_H))
    # Palette squares
    for i, c in enumerate(PALETTE):
        rect = pygame.Rect(10 + i * 40, 15, 30, 30)
        pygame.draw.rect(screen, c, rect)
        if c == color:
            pygame.draw.rect(screen, BLACK, rect, 3)  # highlight the chosen color
    # Help text
    text = f"Tool: {tool}   Size: {size}   [P]encil [E]raser [R]ect [C]ircle   +/- size"
    screen.blit(font.render(text, True, BLACK), (300, 5))
    screen.blit(font.render("Click a color square to change color", True, BLACK), (300, 30))


running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:
            if event.key in TOOL_KEYS:
                tool = TOOL_KEYS[event.key]
            elif event.key in (pygame.K_EQUALS, pygame.K_PLUS):
                size = min(size + 1, 30)
            elif event.key == pygame.K_MINUS:
                size = max(size - 1, 1)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if event.pos[1] < TOOLBAR_H:
                # Click on the toolbar: check if a palette color was clicked
                for i, c in enumerate(PALETTE):
                    if pygame.Rect(10 + i * 40, 15, 30, 30).collidepoint(event.pos):
                        color = c
            else:
                drawing = True
                start_pos = last_pos = to_canvas(event.pos)

        elif event.type == pygame.MOUSEMOTION and drawing:
            pos = to_canvas(event.pos)
            # Freehand tools draw directly on the canvas
            if tool == "pencil":
                pygame.draw.line(canvas, color, last_pos, pos, size)
            elif tool == "eraser":
                pygame.draw.line(canvas, WHITE, last_pos, pos, size * 4)
            last_pos = pos

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and drawing:
            drawing = False
            # Shapes are drawn permanently only when the mouse is released
            if tool in SHAPES:
                draw_shape(canvas, tool, color, start_pos, to_canvas(event.pos), size)

    # Drawing the frame
    screen.fill(WHITE)
    screen.blit(canvas, (0, TOOLBAR_H))

    # Live preview of the shape while the mouse is held down
    if drawing and tool in SHAPES:
        preview = canvas.copy()
        draw_shape(preview, tool, color, start_pos, to_canvas(pygame.mouse.get_pos()), size)
        screen.blit(preview, (0, TOOLBAR_H))

    draw_toolbar()
    pygame.display.flip()
    clock.tick(60)

pygame.quit()