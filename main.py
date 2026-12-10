
import pygame
import sys
import os
import random

pygame.init()

if not pygame.mixer.get_init():
    pygame.mixer.init()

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
SOUND_DIR = os.path.join("assets", "sounds")

ANIMATION_SPEED = 0.35
TRANSITION_DURATION = 2.5

STATIC_UPDATE_SPEED = 0.06
STATIC_FADE_START = 1.0
STATIC_FADE_END = 2.5
STATIC_VOLUME = 0.20

MESSAGE_START = 2.8
MESSAGE_FADE_DURATION = 1.0

BUTTON_START = 5.0
BUTTON_FADE_DURATION = 1.0

POKES_PER_STAGE = list(range(1, 12))

window.fill(WHITE)

loading_font = pygame.font.SysFont(None, 42)
loading_text = loading_font.render("poking...", True, (80, 80, 80))

window.blit(
    loading_text,
    loading_text.get_rect(center=(WIDTH // 2, HEIGHT // 2))
)

pygame.display.flip()

scaled_image_cache = {}


def load_image(folder, filename):
    path = os.path.join(folder, filename)
    return pygame.image.load(path).convert_alpha()


def load_animation(folder, filenames):
    return [
        load_image(folder, filename)
        for filename in filenames
    ]


def remove_white_background(image):
    image = image.copy().convert_alpha()

    width, height = image.get_size()

    for x in range(width):
        for y in range(height):
            r, g, b, a = image.get_at((x, y))

            if r > 235 and g > 235 and b > 235:
                image.set_at((x, y), (255, 255, 255, 0))

    bounds = image.get_bounding_rect()
    if bounds.width and bounds.height:
        image = image.subsurface(bounds).copy()

    return image


face_stages = []

for stage in range(11):
    frame_a = f"frame-{stage * 2 + 1}.png"
    frame_b = f"frame-{stage * 2 + 2}.png"

    face_stages.append(
        load_animation(FACE_DIR, [frame_a, frame_b])
    )


sad_animation = load_animation(
    FACE_DIR,
    ["frame-23.png", "frame-24.png"]
)

title_animation = [
    remove_white_background(frame)
    for frame in load_animation(
        UI_DIR,
        ["title-1.png", "title-2.png"]
    )
]

play_animation = [
    remove_white_background(frame)
    for frame in load_animation(
        UI_DIR,
        ["play-1.png", "play-2.png"]
    )
]

again_animation = [
    remove_white_background(frame)
    for frame in load_animation(
        UI_DIR,
        ["again-1.png", "again-2.png"]
    )
]

message_animation = load_animation(
    UI_DIR,
    ["pleasestop-1.png", "pleasestop-2.png"]
)

message_animation = [
    remove_white_background(frame)
    for frame in message_animation
]

static_sound = pygame.mixer.Sound(
    os.path.join(SOUND_DIR, "static.ogg")
)
static_sound.set_volume(STATIC_VOLUME)

static_channel = None


def draw_image(image, center, max_width, max_height, alpha=255):
    original_width, original_height = image.get_size()

    scale = min(
        max_width / original_width,
        max_height / original_height
    )

    new_width = max(1, int(original_width * scale))
    new_height = max(1, int(original_height * scale))

    cache_key = (id(image), new_width, new_height)

    if cache_key not in scaled_image_cache:
        scaled_image_cache[cache_key] = pygame.transform.smoothscale(
            image,
            (new_width, new_height)
        )

    scaled_image = scaled_image_cache[cache_key]
    scaled_image.set_alpha(int(alpha))

    rect = scaled_image.get_rect(center=center)
    canvas.blit(scaled_image, rect)

    return rect


def get_animation_frame(animation, elapsed):
    frame_index = int(elapsed / ANIMATION_SPEED) % len(animation)
    return animation[frame_index]


def get_viewport():
    window_width, window_height = window.get_size()

    scale = min(
        window_width / WIDTH,
        window_height / HEIGHT
    )

    display_width = max(1, int(WIDTH * scale))
    display_height = max(1, int(HEIGHT * scale))

    offset_x = (window_width - display_width) // 2
    offset_y = (window_height - display_height) // 2

    return scale, offset_x, offset_y, display_width, display_height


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


def generate_static():
    noise = pygame.Surface((120, 120))

    for x in range(120):
        for y in range(120):
            brightness = random.randint(0, 255)
            noise.set_at(
                (x, y),
                (brightness, brightness, brightness)
            )

    return pygame.transform.scale(noise, (WIDTH, HEIGHT))


def fade_in(elapsed, start, duration):
    progress = max(0, min((elapsed - start) / duration, 1))
    return int(255 * progress * progress * (3 - 2 * progress))


TITLE = "title"
TRANSITION = "transition"
PLAYING = "playing"
ENDING = "ending"

game_state = TITLE

current_stage = 0
current_pokes = 0

animation_timer = 0
transition_timer = 0
ending_timer = 0
static_timer = 0

static_surface = generate_static()

play_rect = None
face_rect = None
again_rect = None


def start_transition():
    global game_state, transition_timer, animation_timer

    game_state = TRANSITION
    transition_timer = 0
    animation_timer = 0


def start_game():
    global game_state, current_stage, current_pokes, animation_timer

    game_state = PLAYING
    current_stage = 0
    current_pokes = 0
    animation_timer = 0


def start_ending():
    global game_state, ending_timer, animation_timer, static_timer
    global static_surface, static_channel

    game_state = ENDING
    ending_timer = 0
    animation_timer = 0
    static_timer = 0
    static_surface = generate_static()

    static_channel = static_sound.play()


def register_poke():
    global current_stage, current_pokes

    current_pokes += 1

    required_pokes = POKES_PER_STAGE[current_stage]

    if current_pokes >= required_pokes:

        if current_stage < 10:
            current_stage += 1
            current_pokes = 0
        else:
            start_ending()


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
        static_timer += dt

        if static_timer >= STATIC_UPDATE_SPEED:
            static_surface = generate_static()
            static_timer = 0

        if static_channel and ending_timer >= STATIC_FADE_START:
            fade_progress = min(
                (ending_timer - STATIC_FADE_START)
                / (STATIC_FADE_END - STATIC_FADE_START),
                1
            )

            static_channel.set_volume(
                STATIC_VOLUME * (1 - fade_progress)
            )

            if fade_progress >= 1:
                static_channel.stop()
                static_channel = None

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
                    register_poke()

            elif game_state == ENDING:

                if ending_timer >= BUTTON_START + BUTTON_FADE_DURATION:
                    if again_rect and again_rect.collidepoint(mouse_position):
                        if static_channel:
                            static_channel.stop()
                            static_channel = None

                        game_state = TITLE
                        current_stage = 0
                        current_pokes = 0
                        animation_timer = 0

    canvas.fill(WHITE)

    play_rect = None
    face_rect = None
    again_rect = None

    if game_state == TITLE or game_state == TRANSITION:

        progress = 0

        if game_state == TRANSITION:
            progress = min(
                transition_timer / TRANSITION_DURATION,
                1
            )

        smooth_progress = progress * progress * (3 - 2 * progress)

        alpha = int(255 * (1 - min(progress / 0.35, 1)))

        title_frame = get_animation_frame(
            title_animation, animation_timer
        )

        happy_frame = get_animation_frame(
            face_stages[0], animation_timer
        )

        play_frame = get_animation_frame(
            play_animation, animation_timer
        )

        draw_image(
            title_frame,
            (WIDTH // 2, 135),
            850, 220,
            alpha
        )

        face_size = 310 + (190 * smooth_progress)

        draw_image(
            happy_frame,
            (WIDTH // 2, 470),
            face_size, face_size
        )

        play_rect = draw_image(
            play_frame,
            (WIDTH // 2, 815),
            760, 220,
            alpha
        )

    elif game_state == PLAYING:

        face_frame = get_animation_frame(
            face_stages[current_stage], animation_timer
        )

        face_rect = draw_image(
            face_frame,
            (WIDTH // 2, HEIGHT // 2),
            500, 500
        )

    elif game_state == ENDING:

        sad_frame = get_animation_frame(
            sad_animation, animation_timer
        )

        draw_image(
            sad_frame,
            (WIDTH // 2, 300),
            350, 350
        )

        if ending_timer < STATIC_FADE_END:

            if ending_timer < STATIC_FADE_START:
                static_alpha = 255
            else:
                fade_progress = (
                    (ending_timer - STATIC_FADE_START)
                    / (STATIC_FADE_END - STATIC_FADE_START)
                )

                static_alpha = 255 * (1 - fade_progress)

            static_surface.set_alpha(int(static_alpha))
            canvas.blit(static_surface, (0, 0))

        if ending_timer >= MESSAGE_START:

            message_frame = get_animation_frame(
                message_animation, animation_timer
            )

            message_alpha = fade_in(
                ending_timer,
                MESSAGE_START,
                MESSAGE_FADE_DURATION
            )

            draw_image(
                message_frame,
                (WIDTH // 2, 585),
                400, 120,
                message_alpha
            )

        if ending_timer >= BUTTON_START:

            again_frame = get_animation_frame(
                again_animation, animation_timer
            )

            again_alpha = fade_in(
                ending_timer,
                BUTTON_START,
                BUTTON_FADE_DURATION
            )

            again_rect = draw_image(
                again_frame,
                (WIDTH // 2, 770),
                560, 200,
                again_alpha
            )

    window.fill(WHITE)

    scale, offset_x, offset_y, display_width, display_height = get_viewport()

    scaled_canvas = pygame.transform.scale(
        canvas,
        (display_width, display_height)
    )

    window.blit(scaled_canvas, (offset_x, offset_y))

    pygame.display.flip()


if static_channel:
    static_channel.stop()

pygame.quit()
sys.exit()
