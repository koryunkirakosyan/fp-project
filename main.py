import math
import pygame

# ---------------- Settings ----------------

WIDTH, HEIGHT = 900, 600

BG_COLOR = (235, 235, 225)
LINE_COLOR = (40, 40, 40)
CAR_COLOR = (220, 60, 50)
SENSOR_COLOR = (0, 120, 255)

FPS = 60
TURN_RATE = 4.0

START = (450, 115, 0)

SENSOR_ANGLES = [-40, -20, 0, 20, 40]
KP = 0.05
SENSOR_DISTANCE = 25
# ---------------- CAR ----------------

class Car:
    def __init__(self, x, y, heading):
        self.x = x
        self.y = y
        self.heading = heading
        self.speed = 8.0

    def move(self, steer):
        """Turn the car, then move it forward."""
        steer = max(-1.0, min(1.0, steer))

        self.heading += steer * TURN_RATE

        rad = math.radians(self.heading)

        self.x += math.cos(rad) * self.speed
        self.y += math.sin(rad) * self.speed

    def draw(self, screen):
        rad = math.radians(self.heading)

        nose = (
            self.x + math.cos(rad) * 14,
            self.y + math.sin(rad) * 14
        )

        left = (
            self.x + math.cos(rad + 2.5) * 10,
            self.y + math.sin(rad + 2.5) * 10
        )

        right = (
            self.x + math.cos(rad - 2.5) * 10,
            self.y + math.sin(rad - 2.5) * 10
        )

        pygame.draw.polygon(
            screen,
            CAR_COLOR,
            [nose, left, right]
        )


# ---------------- TRACK ----------------

def make_track():
    """Draw the track on its own surface."""

    track = pygame.Surface((WIDTH, HEIGHT))
    track.fill(BG_COLOR)

    pygame.draw.ellipse(
        track,
        LINE_COLOR,
        (100, 100, 700, 400),
        30
    )

    return track


# ---------------- SENSE ----------------

def sensor_points(car):
    """Return the coordinates of five sensors."""

    points = []

    for angle in SENSOR_ANGLES:
        rad = math.radians(car.heading + angle)

        sx = car.x + math.cos(rad) * SENSOR_DISTANCE
        sy = car.y + math.sin(rad) * SENSOR_DISTANCE

        points.append((sx, sy))

    return points


def on_line(track, x, y):
    """Check whether a point is inside the window and on the dark line."""

    if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
        return False

    r, g, b, _ = track.get_at((int(x), int(y)))

    return r + g + b < 300


def read_sensors(car, track):
    """Check whether each sensor detects the dark line."""

    points = sensor_points(car)
    readings = []

    for x, y in points:
        readings.append(on_line(track, x, y))

    return readings



# ---------------- THINK ----------------

last_steer = 0.0
control_mode = "proportional"

def brain(readings):
    global last_steer
    seen = [angle for angle, on in zip(SENSOR_ANGLES, readings) if on]

    if not seen:
        return last_steer

    error = sum(seen) / len(seen)

    
    last_steer = KP * error

    
    return last_steer

def brain_bang_bang(readings):
    global last_steer

    left = readings[0]
    right = readings[-1]

    if left and right:
        last_steer = 0.0
    elif left and not right:
        last_steer = -1.0
    elif not left and right:
        last_steer = 1.0

    return last_steer

# ---------------- MANUAL DRIVING ----------------

def keyboard_steer():
    keys = pygame.key.get_pressed()

    if keys[pygame.K_LEFT]:
        return -1.0

    if keys[pygame.K_RIGHT]:
        return 1.0

    return 0.0


# ---------------- MAIN ----------------

def main():
    global control_mode
    pygame.init()

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Self-driving 2D car")

    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 26)

    track = make_track()

    car = Car(*START)

    autopilot = False
    frames_off_line = 0
    steer = 0.0

    running = True
   
    wobble = 0.0
    prev_steer = 0.0
    frames = 0
    frames_without_line = 0

    while running:

        # Handle keyboard and window events
        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:

                if event.key == pygame.K_ESCAPE:
                    running = False

                elif event.key == pygame.K_a:
                    autopilot = not autopilot

                elif event.key == pygame.K_r:
                    car = Car(*START)
                    frames_off_line = 0

                    wobble = 0.0
                    prev_steer = 0.0
                    frames = 0
                    frames_without_line = 0
                
                elif event.key == pygame.K_UP:
                    car.speed += 0.5
                
                elif event.key == pygame.K_DOWN:
                    car.speed = max(0, car.speed - 0.5)

                elif event.key == pygame.K_1:
                    control_mode = "bang_bang"

                elif event.key == pygame.K_2:
                    control_mode = "proportional"


        # SENSE
        readings = read_sensors(car, track)
        if any(readings):
            frames_without_line = 0
        else:
            frames_without_line += 1
       
        if frames_without_line >= 30:
            car.speed = 0
       
        # THINK
        if autopilot:
            if control_mode == "bang_bang":
                steer = brain_bang_bang(readings)
            else:
                steer = brain(readings)
        else:
            steer = keyboard_steer()


        # ACT
        if frames_without_line < 30:
            car.move(steer)

        wobble += abs(steer - prev_steer)
        prev_steer = steer
        frames += 1

        # Check whether the car is off the line
        if not on_line(track, car.x, car.y):
            frames_off_line += 1

        # Draw the track
        screen.blit(track, (0, 0))

        # Draw the car
        car.draw(screen)

        # Draw the sensors
        for (sx, sy) in sensor_points(car):
            pygame.draw.circle(
                screen,
                SENSOR_COLOR,
                (int(sx), int(sy)),
                4
            )

        # Display information
        mode = "AUTOPILOT" if autopilot else "MANUAL"

        wobble_score = wobble / frames if frames > 0 else 0.0

        text = f"{mode}   {control_mode.upper()}   steer {steer:+.2f}   frames off line: {frames_off_line}   wobble: {wobble_score:.3f}"

        screen.blit(font.render(text, True, (20, 20, 20)), (12, 12))

        screen.blit(
            font.render(
                "[A] autopilot   [1] Bang-Bang   [2] Proportional   [R] reset   [Esc] quit",
                True,
                (90, 90, 90)
            ),
            (12, 36)
        )
        if frames_without_line >= 30:
            lost_text = font.render(
                "LINE LOST: STOPPED",
                True,
                (220, 0, 0)
            )
            screen.blit(lost_text, (12, 60))

        # Show the updated frame
        pygame.display.flip()

        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
