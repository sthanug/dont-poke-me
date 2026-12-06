
import pygame
import sys
import os

pygame.init()

# Game settings
WIDTH = 960
HEIGHT = 960
FPS = 60

window = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
pygame.display.set_caption("DON'T POKE ME.")

canvas = pygame.Surface((WIDTH, HEIGHT))
clock = pygame.time.Clock()

WHITE = (255, 255, 255)

FACE_DIR = os.path.join("assets", "images", "face")
UI_DIR = os.path.join("assets", "images", "ui")

ANIMATION_SPEED = 0.35
TRANSITION_DURATION = 2.5

# Load an image from a folder
def load_image(folder, filename):
    path = os.path.join(folder, filename)
    return pygame.image.load(path).convert_alpha()

# Load a two-frame animation
def load_animation(folder, filenames):
    frames = []
    for filename in filenames:
        frames.append(load_image(folder, filename))
    return frames

# Load all 11 face animations
face_stages = []

for stage in range(11):
    frame_a = f"frame-{stage * 2 + 1}.png"
    frame_b = f"frame-{stage * 2 + 2}.png"
    face_stages.append(load_animation(FACE_DIR, [frame_a, frame_b]))

# Load the ending and UI animations
sad_animation = load_animation(FACE_DIR, ["frame-23.png", "frame-24.png"])
title_animation = load_animation(UI_DIR, ["title-1.png", "title-2.png"])
play_animation = load_animation(UI_DIR, ["play-1.png", "play-2.png"])
again_animation = load_animation(UI_DIR, ["again-1.png", "again-2.png"])
message_animation = load_animation(UI_DIR, ["pleasestop-1.png", "pleasestop-2.png"])

# Draw an image while keeping its original proportions
def draw_image(image, center, max_width, max_height, alpha=255):
    original_width, original_height = image.get_size()

    scale = min(max_width / original_width, max_height / original_height)
    new_width = max(1, int(original_width * scale))
    new_height = max(1, int(original_height * scale))

    scaled_image = pygame.transform.smoothscale(image, (new_width, new_height))
    scaled_image.set_alpha(int(alpha))

    rect = scaled_image.get_rect(center=center)
    canvas.blit(scaled_image, rect)

    return rect

# Get the correct frame for an animation
def get_animation_frame(animation, elapsed):
    frame_index = int(elapsed / ANIMATION_SPEED) % len(animation)
    return animation[frame_index]

# Work out how the square game fits inside the window
def get_viewport():
    window_width, window_height = window.get_size()

    scale = min(window_width / WIDTH, window_height / HEIGHT)

    display_width = int(WIDTH * scale)
    display_height = int(HEIGHT * scale)

    offset_x = (window_width - display_width) // 2
    offset_y = (window_height - display_height) // 2

    return scale, offset_x, offset_y, display_width, display_height

# Convert mouse coordinates into game coordinates
def get_game_position(mouse_position):
    scale, offset_x, offset_y, display_width, display_height = get_viewport()

    mouse_x, mouse_y = mouse_position

    if not (
        offset_x <= mouse_x < offset_x + display_width
        and offset_y <= mouse_y < offset_y + display_height
    ):
        return None

    game_x = int((mouse_x - offset_x) / scale)
    game_y = int((mouse_y - offset_y) / scale)

    return game_x, game_y

# Game states
TITLE = "title"
TRANSITION = "transition"
PLAYING = "playing"
ENDING = "ending"

game_state = TITLE

current_stage = 0
animation_timer = 0
transition_timer = 0
ending_timer = 0

play_rect = None
face_rect = None
again_rect = None

# Start the title-to-game transition
def start_transition():
    global game_state, transition_timer, animation_timer

    game_state = TRANSITION
    transition_timer = 0
    animation_timer = 0

# Start a new game
def start_game():
    global game_state, current_stage, animation_timer

    game_state = PLAYING
    current_stage = 0
    animation_timer = 0

# Start the ending sequence
def start_ending():
    global game_state, ending_timer, animation_timer

    game_state = ENDING
    ending_timer = 0
    animation_timer = 0

running = True

while running:
    dt = clock.tick(FPS) / 1000

    animation_timer += dt

    if game_state == TRANSITION:
        transition_timer += dt

        if transition_timer >= TRANSITION_DURATION:
            start_game()

    if game_state == ENDING:
        ending_timer += dt

    # Handle events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.VIDEORESIZE:
            window = pygame.display.set_mode(event.size, pygame.RESIZABLE)

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mouse_position = get_game_position(event.pos)

            if mouse_position is None:
                continue

            if game_state == TITLE:
                if play_rect and play_rect.collidepoint(mouse_position):
                    start_transition()

            elif game_state == PLAYING:
                if face_rect and face_rect.collidepoint(mouse_position):
                    if current_stage < 10:
                        current_stage += 1
                    else:
                        start_ending()

            elif game_state == ENDING:
                if ending_timer >= 2.5:
                    if again_rect and again_rect.collidepoint(mouse_position):
                        game_state = TITLE
                        current_stage = 0
                        animation_timer = 0

    # Draw everything onto the square canvas
    canvas.fill(WHITE)

    play_rect = None
    face_rect = None
    again_rect = None

    if game_state == TITLE or game_state == TRANSITION:
        progress = 0

        if game_state == TRANSITION:
            progress = min(transition_timer / TRANSITION_DURATION, 1)

        smooth_progress = progress * progress * (3 - 2 * progress)
        alpha = 255 * (1 - smooth_progress)

        title_frame = get_animation_frame(title_animation, animation_timer)
        happy_frame = get_animation_frame(face_stages[0], animation_timer)
        play_frame = get_animation_frame(play_animation, animation_timer)

        draw_image(title_frame, (WIDTH // 2, 170), 900, 280, alpha)

        face_size = 150 + (290 * smooth_progress)
        draw_image(happy_frame, (WIDTH // 2, HEIGHT // 2), face_size, face_size)

        play_rect = draw_image(play_frame, (WIDTH // 2, 800), 400, 180, alpha)

    elif game_state == PLAYING:
        face_frame = get_animation_frame(face_stages[current_stage], animation_timer)
        face_rect = draw_image(face_frame, (WIDTH // 2, HEIGHT // 2), 500, 500)

    elif game_state == ENDING:
        sad_frame = get_animation_frame(sad_animation, animation_timer)

        draw_image(sad_frame, (WIDTH // 2, 370), 400, 400)

        if ending_timer >= 1.2:
            message_frame = get_animation_frame(message_animation, animation_timer)
            draw_image(message_frame, (WIDTH // 2, 660), 700, 140)

        if ending_timer >= 2.5:
            again_frame = get_animation_frame(again_animation, animation_timer)
            again_rect = draw_image(again_frame, (WIDTH // 2, 830), 300, 100)

    # Scale the square canvas to fit the window
    window.fill(WHITE)

    scale, offset_x, offset_y, display_width, display_height = get_viewport()

    scaled_canvas = pygame.transform.smoothscale(
        canvas,
        (display_width, display_height)
    )

    window.blit(scaled_canvas, (offset_x, offset_y))

    pygame.display.flip()

pygame.quit()
sys.exit()
