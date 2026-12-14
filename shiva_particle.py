"""Fullscreen Lord Shiva particle animation."""

from pathlib import Path
import random
import sys

try:
    import numpy as np
except ImportError:
    print("Missing dependency: numpy. Install it with: py -m pip install numpy")
    sys.exit(1)

try:
    import pygame
except ImportError:
    print("Missing dependency: pygame-ce. Install it with: py -m pip install pygame-ce")
    sys.exit(1)

try:
    from PIL import Image, UnidentifiedImageError
except ImportError:
    print("Missing dependency: pillow. Install it with: py -m pip install pillow")
    sys.exit(1)

FPS = 60
FORMATION_TIME = 6.0
FINAL_REVEAL_START = 5.2
NUM_PARTICLES = 35000
IMAGE_FILE = "lord-shiva-wallpaper-for-pc.jpg"
PROJECT_DIR = Path(__file__).resolve().parent


def load_image(screen_size):
    image_path = PROJECT_DIR / IMAGE_FILE
    if not image_path.is_file():
        print(f"Image not found: {image_path}")
        sys.exit(1)

    try:
        original = Image.open(image_path).convert("RGB")
    except (OSError, UnidentifiedImageError) as error:
        print(f"Could not open image '{image_path}': {error}")
        sys.exit(1)

    width, height = screen_size
    image_ratio = original.width / original.height
    screen_ratio = width / height
    if image_ratio > screen_ratio:
        new_size = (width, max(1, round(width / image_ratio)))
    else:
        new_size = (max(1, round(height * image_ratio)), height)

    image = original.resize(new_size, Image.Resampling.LANCZOS)
    return image, (width - new_size[0]) // 2, (height - new_size[1]) // 2


def create_particles(image_array, offset_x, offset_y, width, height):
    _, image_width, _ = image_array.shape
    pixels = image_array.reshape(-1, 3)
    particle_count = min(NUM_PARTICLES, len(pixels))
    rng = np.random.default_rng()
    indices = rng.choice(len(pixels), particle_count, replace=False)

    target_x = offset_x + indices % image_width
    target_y = offset_y + indices // image_width
    colors = pixels[indices].copy()

    sides = rng.integers(0, 4, particle_count)
    start_x = np.empty(particle_count, dtype=np.float32)
    start_y = np.empty(particle_count, dtype=np.float32)
    top, right = sides == 0, sides == 1
    bottom, left = sides == 2, sides == 3
    start_x[top] = rng.integers(0, width, top.sum())
    start_y[top] = rng.integers(-500, -20, top.sum())
    start_x[right] = rng.integers(width + 20, width + 500, right.sum())
    start_y[right] = rng.integers(0, height, right.sum())
    start_x[bottom] = rng.integers(0, width, bottom.sum())
    start_y[bottom] = rng.integers(height + 20, height + 500, bottom.sum())
    start_x[left] = rng.integers(-500, -20, left.sum())
    start_y[left] = rng.integers(0, height, left.sum())

    order = rng.permutation(particle_count)
    stagger = np.arange(particle_count, dtype=np.float32) / particle_count * 4.8
    travel_time = rng.uniform(1.1, 1.7, particle_count).astype(np.float32)
    return {
        "target_x": target_x[order].astype(np.float32),
        "target_y": target_y[order].astype(np.float32),
        "colors": colors[order],
        "start_x": start_x[order],
        "start_y": start_y[order],
        "stagger": stagger,
        "travel_time": travel_time[order],
    }


def smoothstep(value):
    return value * value * (3.0 - 2.0 * value)


def main():
    pygame.init()
    try:
        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        width, height = screen.get_size()
        pygame.display.set_caption("Shiva - Particle Animation")
        clock = pygame.time.Clock()

        image, offset_x, offset_y = load_image((width, height))
        particles = create_particles(np.asarray(image), offset_x, offset_y, width, height)
        final_surface = pygame.image.fromstring(image.tobytes(), image.size, image.mode)
        background = [
            (random.randrange(width), random.randrange(height), random.choice((1, 1, 1, 2)), random.randrange(25, 71))
            for _ in range(250)
        ]
        positions_x = particles["start_x"].copy()
        positions_y = particles["start_y"].copy()
        start_time = pygame.time.get_ticks()
        running = True

        while running:
            clock.tick(FPS)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_r:
                        start_time = pygame.time.get_ticks()
                        positions_x[:] = particles["start_x"]
                        positions_y[:] = particles["start_y"]

            elapsed = (pygame.time.get_ticks() - start_time) / 1000.0
            screen.fill((1, 2, 7))
            for x, y, size, brightness in background:
                pygame.draw.rect(screen, (brightness, brightness, min(brightness + 10, 255)), (x, y, size, size))

            local = np.maximum(0.0, (elapsed - particles["stagger"]) / particles["travel_time"])
            progress = smoothstep(np.minimum(local, 1.0))
            positions_x[:] = particles["start_x"] + (particles["target_x"] - particles["start_x"]) * progress
            positions_y[:] = particles["start_y"] + (particles["target_y"] - particles["start_y"]) * progress
            visible = elapsed >= particles["stagger"]
            valid = visible & (positions_x >= 0) & (positions_x < width) & (positions_y >= 0) & (positions_y < height)
            x_pixels = positions_x[valid].astype(np.intp)
            y_pixels = positions_y[valid].astype(np.intp)
            screen_pixels = pygame.surfarray.pixels3d(screen)
            screen_pixels[x_pixels, y_pixels] = particles["colors"][valid]
            del screen_pixels

            if elapsed >= FINAL_REVEAL_START:
                reveal_progress = min(1.0, (elapsed - FINAL_REVEAL_START) / (FORMATION_TIME - FINAL_REVEAL_START))
                final_surface.set_alpha(round(255 * smoothstep(reveal_progress)))
                screen.blit(final_surface, (offset_x, offset_y))

            pygame.display.flip()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
