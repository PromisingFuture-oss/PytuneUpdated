import pygame
import sys
import os
import random
import math

pygame.init()
pygame.font.init()

GRID_SIZE = 40
GRID_WIDTH = 12
GRID_HEIGHT = 14

GAME_WIDTH = GRID_WIDTH * GRID_SIZE
GAME_HEIGHT = GRID_HEIGHT * GRID_SIZE
game_surface = pygame.Surface((GAME_WIDTH, GAME_HEIGHT))

UI_TOP_HEIGHT = 40
UI_BOTTOM_HEIGHT = 60

WINDOW_WIDTH = GAME_WIDTH
WINDOW_HEIGHT = UI_TOP_HEIGHT + GAME_HEIGHT + UI_BOTTOM_HEIGHT
# Enable DOUBLEBUF for smoother rendering; fallback if unsupported
try:
    window = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.DOUBLEBUF)
except Exception:
    window = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("Pixel Crosser - Jumpscare Edition")
clock = pygame.time.Clock()
FPS = 60

# --- Font Loading with Fallback (Safest way to handle external assets) ---
try:
    # NOTE: You must ensure 'PressStart2P-Regular.ttf' is in the same directory as the script.
    FONT_PATH = 'PressStart2P-Regular.ttf'
    font_sm = pygame.font.Font(FONT_PATH, 10)
    font_md = pygame.font.Font(FONT_PATH, 14)
    font_lg = pygame.font.Font(FONT_PATH, 24)
    font_xl = pygame.font.Font(FONT_PATH, 32)
except Exception:
    # Fallback to system font if custom font fails
    print("Warning: Custom font 'PressStart2P-Regular.ttf' not found. Using system font.")
    font_sm = pygame.font.SysFont(None, 14)
    font_md = pygame.font.SysFont(None, 20)
    font_lg = pygame.font.SysFont(None, 32)
    font_xl = pygame.font.SysFont(None, 48)

CONST_COLORS = {
    'BG': (29, 40, 51),
    'TEXT': (255, 255, 255),
    'TEXT_DARK': (0, 0, 0),
    'TEXT_YELLOW': (250, 204, 21),
    'TEXT_BLUE': (59, 130, 246),
    'TEXT_GRAY': (107, 114, 128),
    'GAME_BG': (0, 0, 0),
    'GRASS': (34, 139, 34),
    'ROAD': (50, 50, 50),
    'WATER': (0, 119, 190),
    'LOG': (139, 69, 19),   # Log color
    'LILY_PAD': (60, 180, 75),
    'CAR_BLUE': (65, 105, 225),
    'CAR_RED': (220, 20, 60),
    'CAR_GREEN': (50, 205, 50),
    'CAR_YELLOW': (255, 255, 0),
    'MODAL_BORDER': (255, 255, 255),
    'BTN_SHADOW': (0, 0, 0),
    'BTN_EASY': (34, 197, 94),
    'BTN_MEDIUM': (250, 204, 21),
    'BTN_HARD': (239, 68, 68),
    'SPARKLE': (173, 216, 230),
    'MOON': (240, 230, 140),
    'JUMPSCARE_RED': (255, 0, 0),
    'JUMP_WARNING': (255, 255, 0),
}
CAR_COLORS = [CONST_COLORS['CAR_BLUE'], CONST_COLORS['CAR_RED'], CONST_COLORS['CAR_GREEN'], CONST_COLORS['CAR_YELLOW']]

# -------------------- Optimization Caches --------------------
# Avoid creating tiny transient Surfaces every frame (stars, sparkles, logs)
STAR_SURFACE_CACHE: dict[int, pygame.Surface] = {}
def _get_star_surface(size: int) -> pygame.Surface:
    size = max(1, size)
    surf = STAR_SURFACE_CACHE.get(size)
    if surf is None:
        surf = pygame.Surface((size, size))
        surf.fill(CONST_COLORS['TEXT'])
        STAR_SURFACE_CACHE[size] = surf
    return surf

SPARKLE_BASE = pygame.Surface((3,3), pygame.SRCALPHA)
SPARKLE_BASE.fill((*CONST_COLORS['SPARKLE'], 255))

# Initial Row Types - Note: index 0 and 1 are UI rows and don't need real types here
ROW_TYPES = {
    0: 'title', 1: 'score', 2: 'safe', 3: 'road', 4: 'road',
    5: 'water', 6: 'water', 7: 'road', 8: 'road', 9: 'water',
    10: 'water', 11: 'road', 12: 'road', 13: 'safe'
}
ROW_COLORS = {
    'title': (0, 0, 0, 0), 'score': (0, 0, 0, 0), 'safe': CONST_COLORS['GRASS'],
    'road': CONST_COLORS['ROAD'], 'water': CONST_COLORS['WATER'], 'finish': CONST_COLORS['GRASS']
}

ROW_OBSTACLE_CONFIGS = [None] * GRID_HEIGHT

DIFFICULTY_SETTINGS = {
    'easy':   {'speedMult': 0.3, 'minGapMult': 1.5, 'maxGapMult': 1.5, 'water_density': 0.7},
    'medium': {'speedMult': 1.0, 'minGapMult': 1.0, 'maxGapMult': 1.0, 'water_density': 0.9},
    'hard':   {'speedMult': 1.5, 'minGapMult': 0.8, 'maxGapMult': 0.8, 'water_density': 1.1}
}

OBSTACLE_CONFIGS_MAP = {
    'road': [
        {'id': 'blue_car_1', 'baseSpeed': -2.5, 'baseMinGap': 120, 'baseMaxGap': 220, 'size': 1, 'color': 'CAR_BLUE', 'type': 'car_sedan'},
        {'id': 'red_car_1', 'baseSpeed': 3.0,  'baseMinGap': 150, 'baseMaxGap': 250, 'size': 1, 'color': 'CAR_RED', 'type': 'car_suv'},
        {'id': 'green_car_1', 'baseSpeed': -3.5, 'baseMinGap': 100, 'baseMaxGap': 200, 'size': 1, 'color': 'CAR_GREEN', 'type': 'car_sedan'},
        {'id': 'yellow_car_1', 'baseSpeed': 2.0,  'baseMinGap': 140, 'baseMaxGap': 240, 'size': 1, 'color': 'CAR_YELLOW', 'type': 'car_truck'},
        {'id': 'red_car_2', 'baseSpeed': 3.5,  'baseMinGap': 100, 'baseMaxGap': 180, 'size': 1, 'color': 'CAR_RED', 'type': 'car_sedan'},
        {'id': 'green_car_2', 'baseSpeed': -2.5, 'baseMinGap': 140, 'baseMaxGap': 220, 'size': 1, 'color': 'CAR_GREEN', 'type': 'car_suv'},
    ],
    'water': [
        # Log length increased (length_mult=1.5 and 1.2)
        {'id': 'log_long', 'baseSpeed': 1.5,  'baseMinGap': 70, 'baseMaxGap': 140, 'size': 3, 'color': 'LOG', 'length_mult': 1.5, 'type': 'log'}, # Large Log
        {'id': 'log_medium', 'baseSpeed': -1.0, 'baseMinGap': 60, 'baseMaxGap': 120, 'size': 2, 'color': 'LOG', 'length_mult': 1.2, 'type': 'log'}, # Medium Log
    ],
    'jumpscare': [
        {'id': 'jumpscare_car', 'baseSpeed': 10.0, 'baseMinGap': 0, 'baseMaxGap': 0, 'size': 1, 'color': 'JUMPSCARE_RED', 'type': 'car_jumpscare'}
    ]
}

game_state = 'landing'
current_difficulty = 'easy'
score = 0
distance = 0
player = None
obstacles = []
water_sparkles = []
death_particles = []
stars = []
shooting_stars = []
speed_modifier = 1.0
safe_zones_crossed = 0
jumpscare_car_active = False
jump_warning_blink_timer = 0
FINISH_DISTANCE = 25  # distance rows required to spawn finish line
finish_spawned = False  # whether finish line row added

CREATE_SHOOTING_STAR = pygame.USEREVENT + 1
pygame.time.set_timer(CREATE_SHOOTING_STAR, 3000)

class Player:
    def __init__(self):
        self.reset()

    def reset(self):
        self.grid_x = GRID_WIDTH // 2
        self.grid_y = GRID_HEIGHT - 1
        self.x = self.grid_x * GRID_SIZE
        self.y = self.grid_y * GRID_SIZE
        self.old_grid_y = self.grid_y
        self.old_grid_x = self.grid_x
        self.animation_progress = 0
        self.is_animating = False
        self.alive = True
        self.on_log_speed = 0
        self.death_type = None
        self.death_x = 0
        self.death_y = 0
        self.death_animation_progress = 0
        self.wrap_offset = 0
        self.death_msg = None
        self.death_detail = None
        self.last_safe_y = self.grid_y
        self.just_landed = False # Track if player just landed this frame

    def move(self, dx, dy):
        global score, distance, safe_zones_crossed, game_state
        if not self.alive or game_state != 'playing' or self.is_animating:
            return
        
        # Reset just_landed flag before a new move starts
        self.just_landed = False 

        new_grid_x = self.grid_x + dx
        new_grid_y = self.grid_y + dy

        wrapped = False
        wrap_offset = 0
        if 0 <= new_grid_y < GRID_HEIGHT:
            if new_grid_x < 0 or new_grid_x >= GRID_WIDTH:
                wrapped = True
                wrap_offset = -GAME_WIDTH if new_grid_x < 0 else GAME_WIDTH
                new_grid_x = new_grid_x % GRID_WIDTH

        if 0 <= new_grid_x < GRID_WIDTH and 0 <= new_grid_y < GRID_HEIGHT:
            self.old_grid_y = self.grid_y
            self.old_grid_x = self.grid_x
            self.grid_x = new_grid_x
            self.grid_y = new_grid_y

            self.is_animating = True
            self.animation_progress = 0
            self.wrap_offset = wrap_offset if wrapped else 0
            
            # This move is confirmed, set flag for potential score award/collision check
            self.just_landed = True if dy != 0 else False 

            # Scrolling logic: Scroll the world up when the player moves past the threshold (index 10)
            # Upward movement triggers scrolling unless finish line has spawned
            if self.grid_y < self.old_grid_y and self.grid_y < GRID_HEIGHT - 3 and dy < 0 and not finish_spawned:

                if self.grid_y < GRID_HEIGHT - 3:

                    if ROW_TYPES.get(self.old_grid_y) == 'safe':
                        safe_zones_crossed += 1

                    # Scroll the world up by 1 row
                    handle_game_world_scroll(1)

                    # Adjust player's grid y position to stay visually put while the world moves
                    self.old_grid_y += 1
                    self.grid_y += 1

                if self.grid_y < self.last_safe_y:
                    self.last_safe_y = self.grid_y
                    distance += 1
                    score = distance  # base score mirrors distance
                    # Spawn finish line when distance threshold reached
                    self._maybe_spawn_finish_line()

            # Victory when entering finish row
            if finish_spawned and ROW_TYPES.get(self.grid_y) == 'finish':
                self.is_animating = False
                self.animation_progress = 1
                self.x = self.grid_x * GRID_SIZE
                self.y = self.grid_y * GRID_SIZE
                self.wrap_offset = 0
                # Set game state
                self.alive = True
                self.just_landed = False
                game_state = 'victory'

    def _maybe_spawn_finish_line(self):
        global finish_spawned, ROW_TYPES, ROW_OBSTACLE_CONFIGS
        if finish_spawned:
            return
        if distance >= FINISH_DISTANCE:
            # Convert top gameplay row (index 2) to finish line and clear obstacles config
            ROW_TYPES[2] = 'finish'
            ROW_OBSTACLE_CONFIGS[2] = None
            finish_spawned = True

    def update(self):
        global game_state
        if not self.alive:
            return
        
        # The just_landed flag is only active for the single frame immediately following a successful move 
        # (when is_animating transitions from True to False)
        if self.is_animating:
            self.animation_progress += 0.2
            if self.animation_progress >= 1:
                self.animation_progress = 1
                self.is_animating = False
                self.x = self.grid_x * GRID_SIZE
                self.y = self.grid_y * GRID_SIZE
                self.wrap_offset = 0
                self.just_landed = True # Set flag when animation finishes
            else:
                jump_height = GRID_SIZE * 0.5
                start_x = self.old_grid_x * GRID_SIZE
                end_x = self.grid_x * GRID_SIZE
                if getattr(self, 'wrap_offset', 0):
                    end_x += self.wrap_offset
                start_y = self.old_grid_y * GRID_SIZE
                end_y = self.grid_y * GRID_SIZE

                self.x = start_x + (end_x - start_x) * self.animation_progress
                self.y = start_y + (end_y - start_y) * self.animation_progress - \
                                             math.sin(self.animation_progress * math.pi) * jump_height
        else:
            # Player is stationary or moving with a log
            self.y = self.grid_y * GRID_SIZE
            self.x += self.on_log_speed
            
            # IMPORTANT: Reset just_landed flag if player isn't moving
            if self.on_log_speed == 0:
                self.just_landed = False
                
            # Recalculate grid_x based on continuous x movement when on a log
            if self.on_log_speed != 0:
                self.grid_x = round(self.x / GRID_SIZE)

        # Log immersion is removed, player is immortal on logs

    def draw(self, surface):
        if not self.alive:
            return

        draw_x = round(self.x)
        draw_y = round(self.y)
        g = GRID_SIZE / 10

        # Chicken body/head/legs (simplified pixel art)
        pygame.draw.rect(surface, CONST_COLORS['TEXT'], (draw_x + g * 2, draw_y + g * 3, g * 6, g * 5))
        pygame.draw.rect(surface, CONST_COLORS['TEXT'], (draw_x + g * 3, draw_y + g * 8, g * 4, g * 1))
        pygame.draw.rect(surface, CONST_COLORS['TEXT'], (draw_x + g * 3, draw_y + g * 1, g * 4, g * 3))
        # Beak
        pygame.draw.rect(surface, '#FFA500', (draw_x + g * 7, draw_y + g * 2, g * 2, g * 1))
        # Comb/Wattle
        pygame.draw.rect(surface, CONST_COLORS['CAR_RED'], (draw_x + g * 7, draw_y + g * 3, g * 1, g * 1))
        # Eye
        pygame.draw.rect(surface, CONST_COLORS['TEXT_DARK'], (draw_x + g * 5, draw_y + g * 2, g * 1, g * 1))
        # Feet
        pygame.draw.rect(surface, CONST_COLORS['CAR_GREEN'], (draw_x + g * 3, draw_y + g * 9, g * 1, g * 1))
        pygame.draw.rect(surface, CONST_COLORS['CAR_GREEN'], (draw_x + g * 6, draw_y + g * 9, g * 1, g * 1))

class Obstacle:
    def __init__(self, x, y, width, height, color, speed, type, config_id=None, car_type='car_sedan'):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.color = color
        self.speed = speed
        self.type = type
        self.car_type = car_type
        self.rect = pygame.Rect(x, y, width, height)
        self.config_id = config_id

    def update(self):
        self.x += self.speed

        # Wrap the obstacle around the screen
        if self.type in ('car', 'log'):
            if self.speed > 0:
                if self.x > GAME_WIDTH:
                    self.x = self.x - GAME_WIDTH - self.width
            elif self.speed < 0:
                if self.x + self.width < 0:
                    self.x = self.x + GAME_WIDTH + self.width
            # The jumpscare car doesn't wrap for the effect
            if self.config_id == 'jumpscare_car' and (self.x > GAME_WIDTH + GRID_SIZE * 2 or self.x < -GRID_SIZE * 3):
                pass

        self.rect.x = self.x

    def draw(self, surface):
        if self.type == 'car' or self.type == 'car_jumpscare':
            base_y = self.y + self.height * 0.2
            base_h = self.height * 0.6

            if self.car_type == 'car_sedan' or self.car_type == 'car_jumpscare':
                pygame.draw.rect(surface, self.color, (self.x, base_y, self.width, base_h))
                if self.car_type != 'car_jumpscare':
                    pygame.draw.rect(surface, '#ADD8E6', (self.x + self.width * 0.1, self.y, self.width * 0.8, self.height * 0.4))

            elif self.car_type == 'car_suv':
                pygame.draw.rect(surface, self.color, (self.x, self.y, self.width, self.height * 0.9))
                pygame.draw.rect(surface, '#ADD8E6', (self.x + self.width * 0.1, self.y + self.height * 0.1, self.width * 0.8, self.height * 0.4))

            elif self.car_type == 'car_truck':
                pygame.draw.rect(surface, self.color, (self.x, base_y, self.width, base_h))
                pygame.draw.rect(surface, tuple([c * 0.8 for c in self.color[:3]]), (self.x + self.width * 0.65, base_y + base_h * 0.1, self.width * 0.3, base_h * 0.8))
                pygame.draw.rect(surface, '#ADD8E6', (self.x + self.width * 0.1, self.y + self.height * 0.1, self.width * 0.4, self.height * 0.4))

            if self.car_type != 'car_jumpscare':
                pygame.draw.rect(surface, CONST_COLORS['TEXT_DARK'], (self.x + self.width * 0.05, self.y + self.height * 0.6, self.width * 0.2, self.height * 0.3))
                pygame.draw.rect(surface, CONST_COLORS['TEXT_DARK'], (self.x + self.width * 0.75, self.y + self.height * 0.6, self.width * 0.2, self.height * 0.3))

        elif self.type == 'log':
            # Direct draw (no per-frame Surface allocation)
            pygame.draw.rect(surface, self.color, (self.x, self.y, self.width, self.height))
            step = max(1, int(GRID_SIZE / 4))
            for i in range(0, int(self.width), step):
                pygame.draw.line(surface, (0,0,0), (self.x + i, self.y), (self.x + i, self.y + self.height))
            pygame.draw.line(surface, (255,255,255), (self.x, self.y + 2), (self.x + self.width, self.y + 2))
            pygame.draw.line(surface, (255,255,255), (self.x, self.y + self.height - 3), (self.x + self.width, self.y + self.height - 3))


class Star:
    def __init__(self):
        self.x = random.randint(0, WINDOW_WIDTH)
        self.y = random.randint(0, WINDOW_HEIGHT)
        self.size = random.uniform(1, 3)
        self.alpha = random.randint(50, 200)

    def draw(self, surface):
        # Reuse cached star surface; modulate alpha each frame
        star_size = int(self.size)
        s = _get_star_surface(star_size)
        s.set_alpha(int(self.alpha * random.random()))
        surface.blit(s, (self.x, self.y))

class ShootingStar:
    def __init__(self):
        self.x = random.randint(0, WINDOW_WIDTH)
        self.y = random.randint(0, WINDOW_HEIGHT // 2)
        self.len = random.randint(5, 15)
        self.speed = random.uniform(2, 5)
        self.life = 1.0
    def update(self):
        self.x += self.speed
        self.y += self.speed
        self.life -= 0.01
        return self.life > 0
    def draw(self, surface):
        color = (*CONST_COLORS['TEXT'], int(self.life * 255))
        pygame.draw.line(surface, color, (self.x, self.y), (self.x - self.len, self.y - self.len), 2)

class WaterSparkle:
    def __init__(self, y_row):
        self.x = random.uniform(0, GAME_WIDTH)
        self.y = (y_row + random.uniform(0, 1)) * GRID_SIZE
        self.alpha = random.uniform(0.1, 1.0)
        self.y_row = y_row

    def update(self):
        self.alpha -= 0.05
        if self.alpha <= 0:
            self.alpha = random.uniform(0.1, 1.0)
            self.x = random.uniform(0, GAME_WIDTH)

    def draw(self, surface):
        # Copy once, adjust alpha, blit (still cheaper than allocating new Surface & fill)
        s = SPARKLE_BASE.copy()
        s.set_alpha(int(self.alpha * 255))
        surface.blit(s, (self.x, self.y))

class DeathParticle:
    def __init__(self, x, y):
        self.x = x + GRID_SIZE / 2
        self.y = y + GRID_SIZE / 2
        self.vx = random.uniform(-4, 4)
        self.vy = random.uniform(-4, 4)
        self.life = 1.0
        self.color = CONST_COLORS['CAR_RED']

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.1
        self.life -= 0.02
        return self.life > 0

    def draw(self, surface):
        s = pygame.Surface((5, 5), pygame.SRCALPHA)
        color = (*self.color, int(self.life * 255))
        s.fill(color)
        surface.blit(s, (self.x, self.y))

def generate_new_row_type_and_config(y_row):
    global safe_zones_crossed, jumpscare_car_active

    # Safe Zone every 6 rows past the initial ones
    if (y_row - 2) % 6 == 0:
        row_type = 'safe'
        jumpscare_car_active = False
        return row_type, None

    # Randomly choose between road and water
    row_type = random.choice(['road', 'water'])
    config = None # Default no config

    # Jumpscare logic for road rows
    if row_type == 'road' and safe_zones_crossed >= 2:
        # Chance increases with difficulty
        spawn_chance = 0.05 + (0.05 * (['easy', 'medium', 'hard'].index(current_difficulty)))
        if random.random() < spawn_chance:
            jumpscare_car_active = True
            return row_type, OBSTACLE_CONFIGS_MAP['jumpscare'][0]
        else:
            jumpscare_car_active = False
    else:
        jumpscare_car_active = False

    # Normal obstacle configuration based on row type
    if row_type == 'water':
        # Water rows only get moving logs
        log_configs = OBSTACLE_CONFIGS_MAP.get('water', [])
        if log_configs:
            config = random.choice(log_configs)
    elif row_type == 'road':
        # Road rows get a random car
        car_configs = OBSTACLE_CONFIGS_MAP.get('road', [])
        if car_configs:
            config = random.choice(car_configs)

    return row_type, config

def generate_obstacles_for_row(y_row, config):

    if config is None:
        return []

    new_obstacles = []
    settings = DIFFICULTY_SETTINGS[current_difficulty]
    row_type = ROW_TYPES.get(y_row)
    obstacle_type = 'car' if row_type == 'road' else (config.get('type') if row_type == 'water' else 'log')

    speed = config['baseSpeed'] * settings['speedMult']
    min_gap = config['baseMinGap'] * settings['minGapMult']
    max_gap = config['baseMaxGap'] * settings['maxGapMult']

    y = y_row * GRID_SIZE + GRID_SIZE * 0.1
    width_mult = config.get('length_mult', 1.0)

    # Base width of the obstacle (in pixels)
    base_width = int(config['size'] * GRID_SIZE)
    height = GRID_SIZE * 0.8
    car_type = config.get('type', 'car_sedan')

    if config['id'] == 'jumpscare_car':
        # Jumpscare car is special
        speed = config['baseSpeed']
        width = base_width * 2

        # Decide direction and starting position based on speed
        if speed > 0:
            x_start = -width * 2
        else:
            x_start = GAME_WIDTH + width * 2

        new_obstacles.append(Obstacle(x_start, y, width, height, CONST_COLORS['JUMPSCARE_RED'], speed, obstacle_type, config_id='jumpscare_car', car_type='car_jumpscare'))
    else:

        # Define the wrap-around limit to ensure continuous pattern
        x_limit = GAME_WIDTH + GRID_SIZE * 4 # Max 4 grid size for log

        if row_type == 'water' and obstacle_type == 'log':
            # Log Length and Pattern Distribution

            # The maximum gap a player can jump (1.5 grid length max)
            max_allowed_gap = GRID_SIZE * 1.5

            # Starting position ensures some logs are already partially on screen
            x_pos = random.uniform(-GRID_SIZE * 2, 0)

            while x_pos < x_limit:
                # Log length randomization: vary the length based on size/mult config
                # Length should be a multiple of GRID_SIZE for pixel look
                log_length = int(base_width * width_mult * random.uniform(0.8, 1.2))
                log_length = max(GRID_SIZE, (log_length // GRID_SIZE) * GRID_SIZE) # Ensure it's at least 1 grid unit

                color = CONST_COLORS[config['color']]

                new_obstacles.append(Obstacle(x_pos, y, log_length, height, color, speed, obstacle_type, config_id=config['id'], car_type=car_type))

                # Gap calculation: min_gap is constrained by difficulty, max_gap is constrained by fairness.
                min_adjusted_gap = min(min_gap, max_allowed_gap)
                max_adjusted_gap = min(max_gap, max_allowed_gap)

                # Ensure min_adjusted_gap is not greater than max_adjusted_gap
                final_min_gap = min(min_adjusted_gap, max_adjusted_gap)

                # Gap is bounded by difficulty settings and fairness limit
                gap = random.uniform(final_min_gap, max_adjusted_gap)

                x_pos += log_length + gap

        elif row_type == 'road':
            # Standard road traffic (wrapped for continuous appearance)
            x_pos = 0
            while x_pos < x_limit:
                new_width = int(config['size'] * GRID_SIZE)
                color = CONST_COLORS[config['color']]

                new_obstacles.append(Obstacle(x_pos, y, new_width, height, color, speed, obstacle_type, config_id=config['id'], car_type=car_type))

                gap = random.uniform(min_gap, max_gap)
                x_pos += new_width + gap


    return new_obstacles

def handle_game_world_scroll(rows_to_scroll=1):
    global ROW_TYPES, obstacles, water_sparkles, ROW_OBSTACLE_CONFIGS

    for _ in range(rows_to_scroll):
        new_row_types = {}
        # Shift all rows down by 1
        for i in range(1, GRID_HEIGHT):
            new_row_types[i] = ROW_TYPES.get(i - 1)

        # Shift obstacle configs down by 1
        for i in range(GRID_HEIGHT - 1, 1, -1):
            ROW_OBSTACLE_CONFIGS[i] = ROW_OBSTACLE_CONFIGS[i - 1]

        # Generate new top row (index 2) - index 0 and 1 are UI rows
        new_row_type, new_config = generate_new_row_type_and_config(2)
        new_row_types[2] = new_row_type
        ROW_OBSTACLE_CONFIGS[2] = new_config

        new_row_types[0] = ROW_TYPES[0]
        new_row_types[1] = ROW_TYPES[1]

        ROW_TYPES = new_row_types

        # Reset player's last safe position to reflect the world scroll
        player.last_safe_y = player.grid_y


        # Re-generate obstacles for all rows
        obstacles = []
        for y_row in range(2, GRID_HEIGHT):
            config = ROW_OBSTACLE_CONFIGS[y_row]
            if config is not None:
                obstacles.extend(generate_obstacles_for_row(y_row, config))

        # Update sparkle positions and add new ones if the new top row is water
        for sparkle in water_sparkles:
            sparkle.y += GRID_SIZE
            sparkle.y_row += 1

        if new_row_types[2] == 'water':
            for _ in range(10):
                water_sparkles.append(WaterSparkle(2))

        water_sparkles = [s for s in water_sparkles if s.y_row < GRID_HEIGHT]


def create_initial_obstacles():
    global obstacles, ROW_OBSTACLE_CONFIGS
    obstacles = []

    # Generate config for the initial set of rows (index 2 to GRID_HEIGHT-1)
    for y_row in range(2, GRID_HEIGHT):
        row_type = ROW_TYPES.get(y_row)
        if row_type in ('road', 'water'):
            # Generate config, ignoring the random check for jumpscare for initial setup

            if row_type == 'water':
                log_configs = OBSTACLE_CONFIGS_MAP.get('water', [])
                config = random.choice(log_configs) if log_configs else None
            elif row_type == 'road':
                car_configs = OBSTACLE_CONFIGS_MAP.get('road', [])
                config = random.choice(car_configs) if car_configs else None
            else:
                config = None

            ROW_OBSTACLE_CONFIGS[y_row] = config
        else:
            ROW_OBSTACLE_CONFIGS[y_row] = None

    # Create obstacles from the generated configs
    for y_row in range(2, GRID_HEIGHT):
        config = ROW_OBSTACLE_CONFIGS[y_row]
        if config is not None:
            obstacles.extend(generate_obstacles_for_row(y_row, config))

def create_water_sparkles():
    global water_sparkles
    water_sparkles = []
    for y, row_type in ROW_TYPES.items():
        if row_type == 'water' and y >= 2:
            for _ in range(10):
                water_sparkles.append(WaterSparkle(y))

def create_stars():
    global stars
    stars = [Star() for _ in range(100)]

def new_game():
    global score, distance, player, game_state, death_particles, ROW_TYPES, ROW_OBSTACLE_CONFIGS, safe_zones_crossed, jumpscare_car_active, jump_warning_blink_timer, finish_spawned
    score = 0
    distance = 0
    safe_zones_crossed = 0
    jumpscare_car_active = False
    jump_warning_blink_timer = 0

    # Reset initial row types
    ROW_TYPES = {
        0: 'title', 1: 'score', 2: 'safe', 3: 'road', 4: 'road',
        5: 'water', 6: 'water', 7: 'road', 8: 'road', 9: 'water',
        10: 'water', 11: 'road', 12: 'road', 13: 'safe'
    }
    ROW_OBSTACLE_CONFIGS = [None] * GRID_HEIGHT

    player = Player()
    create_initial_obstacles()
    create_water_sparkles()
    death_particles = []
    finish_spawned = False
    game_state = 'playing'

def check_collisions():
    global game_state, death_particles, jumpscare_car_active, score
    
    # Do not check collisions if the player is in the middle of a hop animation
    if not player.alive or player.is_animating:
        return

    row_type = ROW_TYPES.get(player.grid_y)
    player.on_log_speed = 0 # Reset log speed every frame

    if row_type == 'road':
        # Player dies if they collide with a car on the road
        player_rect = pygame.Rect(player.x + 5, player.y + 5, GRID_SIZE - 10, GRID_SIZE - 10)
        for obs in obstacles:
            if obs.type in ('car', 'car_jumpscare') and obs.rect.colliderect(player_rect):
                player.alive = False
                player.death_type = 'car'

                if obs.config_id == 'jumpscare_car':
                    player.death_msg = 'ZOOOOOM! Too fast!'
                    player.death_detail = 'The Hyper-Car was inevitable. You should have jumped!'
                else:
                    player.death_msg = random.choice(['You became a hood ornament!', 'You met a tire-y end!', "You tried to race a car... and lost.", 'You are now part of the roadkill exhibit!'])
                    player.death_detail = random.choice(['Your attempt to befriend the car was unsuccessful.', 'Turns out you weren\'t as fast as you thought.', 'The car insisted on having the right of way.', 'Next time, try using the crosswalk!', 'The car was hungry for chicken.'])

                player.death_x = player.x
                player.death_y = player.y
                player.death_animation_progress = 0
                death_particles = [DeathParticle(player.x, player.y) for _ in range(20)]
                game_state = 'gameOver'
                return

    elif row_type == 'water':
        # Player is only safe if they land on a log
        on_safe_platform = False
        # Use the player's full grid cell for collision detection (GRID_SIZE)
        player_rect = pygame.Rect(player.x, player.y, GRID_SIZE, GRID_SIZE)
        
        for obs in obstacles:
            if obs.type == 'log' and obs.rect.colliderect(player_rect):
                # *** FIX APPLIED: Relaxed the boundary check. We only need to check collision. ***
                # Since the water row is full of logs/water, if the player rectangle overlaps a log rectangle, they are safe.
                
                # Log Hop Scoring: Check if the player just finished a move
                if player.just_landed:
                    # Award 10 points for a safe log hop!
                    score += 10
                    player.just_landed = False # Consume the bonus/landing flag
                    
                on_safe_platform = True
                player.on_log_speed = obs.speed
                break

        if not on_safe_platform:
            # Player drowns if not on a log (or carried off the side, though that check is now removed)
            player.alive = False
            player.death_type = 'water'
            player.death_x = player.x
            player.death_y = player.y
            player.death_animation_progress = 0
            funny_msgs = ['You went for a swim... forever.', 'You forgot your floaties!', 'You practiced your sinking skills.', 'You made an underwater friend (it was not welcoming).']
            funny_details = ['The fish were not impressed with your technique.', 'Swimming lessons might have helped here.', 'Water and feathers don\'t mix well.', 'Should have packed a snorkel!']
            player.death_msg = random.choice(funny_msgs)
            player.death_detail = random.choice(funny_details)
            game_state = 'gameOver'

    # Note: If row_type is 'safe' (land/grass), this function returns without changing game_state or player.alive, meaning the player is safe.

def draw_text(surface, text, font, color, x, y, align="center"):
    try:
        text_surface = font.render(text, False, color)
    except Exception:
        fallback_font = pygame.font.SysFont(None, 20)
        text_surface = fallback_font.render(text, False, color)
    text_rect = text_surface.get_rect()
    if align == "center":
        text_rect.center = (x, y)
    elif align == "left":
        text_rect.midleft = (x, y)
    elif align == "right":
        text_rect.midright = (x, y)
    surface.blit(text_surface, text_rect)

def draw_pixel_button(surface, rect, text, font, bg_color, text_color, shadow_color, active=False):
    shadow_rect = rect.move(4, 4)
    border_rect = rect.move(0, 0)

    if active:
        shadow_rect = rect.move(2, 2)
        pygame.draw.rect(surface, CONST_COLORS['MODAL_BORDER'], shadow_rect)
        pygame.draw.rect(surface, bg_color, rect)
        pygame.draw.rect(surface, CONST_COLORS['MODAL_BORDER'], border_rect, 4)
    else:
        pygame.draw.rect(surface, shadow_color, shadow_rect)
        pygame.draw.rect(surface, bg_color, rect)
        pygame.draw.rect(surface, shadow_color, border_rect, 4)

    draw_text(surface, text, font, text_color, rect.centerx, rect.centery)

def draw_logo(surface, center_x, center_y, size):
    g = size / 10
    draw_x = center_x - size / 2
    draw_y = center_y - size / 2

    pygame.draw.rect(surface, CONST_COLORS['TEXT'], (draw_x + g * 2, draw_y + g * 3, g * 6, g * 5))
    pygame.draw.rect(surface, CONST_COLORS['TEXT'], (draw_x + g * 3, draw_y + g * 8, g * 4, g * 1))
    pygame.draw.rect(surface, CONST_COLORS['TEXT'], (draw_x + g * 3, draw_y + g * 1, g * 4, g * 3))
    pygame.draw.rect(surface, '#FFA500', (draw_x + g * 7, draw_y + g * 2, g * 2, g * 1))
    pygame.draw.rect(surface, CONST_COLORS['CAR_RED'], (draw_x + g * 7, draw_y + g * 3, g * 1, g * 1))
    pygame.draw.rect(surface, CONST_COLORS['TEXT_DARK'], (draw_x + g * 5, draw_y + g * 2, g * 1, g * 1))
    pygame.draw.rect(surface, CONST_COLORS['CAR_GREEN'], (draw_x + g * 3, draw_y + g * 9, g * 1, g * 1))
    pygame.draw.rect(surface, CONST_COLORS['CAR_GREEN'], (draw_x + g * 6, draw_y + g * 9, g * 1, g * 1))

def draw_sinking_chicken(surface, draw_x, draw_y, alpha):
    g = GRID_SIZE / 10
    s = pygame.Surface((GRID_SIZE, GRID_SIZE), pygame.SRCALPHA)
    s.fill((0, 0, 0, 0))

    # Draw chicken body
    pygame.draw.rect(s, CONST_COLORS['TEXT'], (g * 2, g * 3, g * 6, g * 5))
    pygame.draw.rect(s, CONST_COLORS['TEXT'], (g * 3, g * 8, g * 4, g * 1))
    pygame.draw.rect(s, CONST_COLORS['TEXT'], (g * 3, g * 1, g * 4, g * 3))
    pygame.draw.rect(s, '#FFA500', (g * 7, g * 2, g * 2, g * 1))
    pygame.draw.rect(s, CONST_COLORS['CAR_RED'], (g * 7, g * 3, g * 1, g * 1))
    pygame.draw.rect(s, CONST_COLORS['TEXT_DARK'], (g * 5, g * 2, g * 1, g * 1))
    pygame.draw.rect(s, CONST_COLORS['CAR_GREEN'], (g * 3, g * 9, g * 1, g * 1))
    pygame.draw.rect(s, CONST_COLORS['CAR_GREEN'], (g * 6, g * 9, g * 1, g * 1))

    s.set_alpha(int(alpha * 255))
    surface.blit(s, (draw_x, draw_y))

def draw_skull(surface, x, y):
    g = GRID_SIZE / 10
    pygame.draw.rect(surface, CONST_COLORS['TEXT'], (x + g * 2, y + g * 1, g * 6, g * 6))
    pygame.draw.rect(surface, CONST_COLORS['TEXT'], (x + g * 3, y + g * 7, g * 4, g * 2))
    pygame.draw.rect(surface, CONST_COLORS['TEXT_DARK'], (x + g * 3, y + g * 2, g * 2, g * 2))
    pygame.draw.rect(surface, CONST_COLORS['TEXT_DARK'], (x + g * 6, y + g * 2, g * 2, g * 2))
    pygame.draw.rect(surface, CONST_COLORS['TEXT_DARK'], (x + g * 4.5, y + g * 4, g * 1, g * 1))
    pygame.draw.rect(surface, CONST_COLORS['TEXT_DARK'], (x + g * 3, y + g * 7, g * 1, g * 2))
    pygame.draw.rect(surface, CONST_COLORS['TEXT_DARK'], (x + g * 4.5, y + g * 7, g * 1, g * 2))
    pygame.draw.rect(surface, CONST_COLORS['TEXT_DARK'], (x + g * 6, y + g * 7, g * 1, g * 2))

def draw_background_animation(surface):
    surface.fill(CONST_COLORS['BG'])
    for star in stars:
        star.draw(surface)

    # Draw moon
    pygame.draw.circle(surface, CONST_COLORS['MOON'], (WINDOW_WIDTH - 60, 60), 30)
    pygame.draw.rect(surface, CONST_COLORS['BG'], (WINDOW_WIDTH - 70, 35, 40, 40))

    # Draw simple "craters"
    pygame.draw.rect(surface, CONST_COLORS['TEXT_DARK'], (WINDOW_WIDTH - 60, 55, 15, 5))
    pygame.draw.rect(surface, CONST_COLORS['TEXT_DARK'], (WINDOW_WIDTH - 65, 60, 5, 5))
    pygame.draw.rect(surface, CONST_COLORS['TEXT_DARK'], (WINDOW_WIDTH - 50, 60, 5, 5))

    global shooting_stars
    shooting_stars = [s for s in shooting_stars if s.update()]
    for star in shooting_stars:
        star.draw(surface)

def draw_game_background(surface):
    global water_sparkles
    surface.fill(CONST_COLORS['GAME_BG'])
    for y in range(GRID_HEIGHT):
        row_type = ROW_TYPES.get(y)
        color = ROW_COLORS.get(row_type)
        if color:
            pygame.draw.rect(surface, color[:3], (0, y * GRID_SIZE, GAME_WIDTH, GRID_SIZE))

        # Draw road lanes
        if row_type == 'road':
            for x in range(10, GAME_WIDTH, 60):
                pygame.draw.rect(surface, CONST_COLORS['CAR_YELLOW'], (x, y * GRID_SIZE + GRID_SIZE / 2 - 2, 30, 4))
        # Draw finish line stripes
        if row_type == 'finish':
            stripe_h = 6
            for x in range(0, GAME_WIDTH, 24):
                pygame.draw.rect(surface, CONST_COLORS['TEXT_YELLOW'], (x, y * GRID_SIZE + GRID_SIZE//2 - stripe_h//2, 16, stripe_h))
            # Banner text
            font_banner = font_md
            draw_text(surface, "FINISH", font_banner, CONST_COLORS['TEXT_BLUE'], GAME_WIDTH//2, y*GRID_SIZE + GRID_SIZE//2)

    # Update and draw water sparkles
    water_sparkles = [s for s in water_sparkles if s.y_row >= 2 and s.y_row < GRID_HEIGHT]
    for sparkle in water_sparkles:
        sparkle.update()
        sparkle.draw(surface)

def draw_game_ui(surface):
    global jump_warning_blink_timer

    top_rect = pygame.Rect(0, 0, WINDOW_WIDTH, UI_TOP_HEIGHT)
    pygame.draw.rect(surface, CONST_COLORS['BG'], top_rect)

    draw_text(surface, f"Score: {score}", font_md, CONST_COLORS['TEXT'], 20, UI_TOP_HEIGHT // 2, align="left")
    draw_text(surface, f"Distance: {distance}", font_md, CONST_COLORS['TEXT_BLUE'], WINDOW_WIDTH // 2, UI_TOP_HEIGHT // 2, align="center")

    # Draw JUMP warning if jumpscare car is active and blinking (blinking implemented using jump_warning_blink_timer)
    if jumpscare_car_active:
        jump_warning_blink_timer += 1
        if jump_warning_blink_timer % 30 < 15:
            draw_text(surface, "JUMP!", font_lg, CONST_COLORS['JUMP_WARNING'], WINDOW_WIDTH - 150, UI_TOP_HEIGHT // 2, align="right")
    else:
        jump_warning_blink_timer = 0

    bottom_rect = pygame.Rect(0, WINDOW_HEIGHT - UI_BOTTOM_HEIGHT, WINDOW_WIDTH, UI_BOTTOM_HEIGHT)
    pygame.draw.rect(surface, CONST_COLORS['BG'], bottom_rect)

def draw_game_over(window_surface, game_surface, btn_rect_play_again, btn_rect_exit_game_over):
    global death_particles

    # Draw game over effects on the game surface (for car splat or sinking animation)
    overlay = pygame.Surface((GAME_WIDTH, GAME_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 0)) # Start transparent

    if player.death_type == 'car':
        death_particles = [p for p in death_particles if p.update()]
        for p in death_particles:
            p.draw(overlay)
        if not death_particles:
             draw_skull(overlay, player.death_x, player.death_y)

    elif player.death_type in ('water', 'water_offscreen'):
        player.death_animation_progress = min(1.0, player.death_animation_progress + 0.02)
        progress = player.death_animation_progress

        sink_y = player.death_y + progress * (GRID_SIZE / 2)
        sink_alpha = 1 - progress
        draw_sinking_chicken(overlay, player.death_x, sink_y, sink_alpha)

        if progress < 0.5:
            splash_alpha = 1 - progress * 2
            splash = pygame.Surface((GRID_SIZE, GRID_SIZE), pygame.SRCALPHA)
            splash_color = (*CONST_COLORS['SPARKLE'], int(splash_alpha * 255))
            splash.fill(splash_color)
            overlay.blit(splash, (player.death_x, player.death_y))

        if progress >= 0.9:
             draw_skull(overlay, player.death_x, player.death_y + GRID_SIZE // 2)

    # Apply a general blackout overlay to the game surface
    game_surface_blackout = pygame.Surface((GAME_WIDTH, GAME_HEIGHT), pygame.SRCALPHA)
    game_surface_blackout.fill((0, 0, 0, 180))
    game_surface.blit(game_surface_blackout, (0, 0))
    game_surface.blit(overlay, (0, 0)) # Draw death effects over the blackout

    # Draw the UI modal overlay
    window_overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    window_overlay.fill((0, 0, 0, 180))
    window_surface.blit(window_overlay, (0, 0))

    # Modal rect definition (re-used from global)
    modal_rect_center = (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
    modal_rect = pygame.Rect(modal_rect_center[0] - 150, modal_rect_center[1] - 150, 300, 300)

    pygame.draw.rect(window_surface, CONST_COLORS['BG'], modal_rect)
    pygame.draw.rect(window_surface, CONST_COLORS['MODAL_BORDER'], modal_rect, 4)
    draw_text(window_surface, 'GAME OVER', font_xl, CONST_COLORS['TEXT_YELLOW'], modal_rect.centerx, modal_rect.top + 30)

    draw_text(window_surface, f'Final Score: {score}', font_md, CONST_COLORS['TEXT_BLUE'], modal_rect.centerx, modal_rect.top + 80)
    draw_text(window_surface, f'Distance: {distance} rows', font_sm, CONST_COLORS['TEXT_BLUE'], modal_rect.centerx, modal_rect.top + 105)

    msg = player.death_msg or 'You failed to cross!'
    detail = player.death_detail or 'An unknown hazard ended your journey.'

    y_offset = modal_rect.top + 130
    draw_text(window_surface, msg, font_md, CONST_COLORS['TEXT_YELLOW'], modal_rect.centerx, y_offset)

    y_offset += 40
    max_width = modal_rect.width - 40
    words = detail.split()
    lines = []
    current_line = ""
    for word in words:
        test_line = current_line + (" " if current_line else "") + word
        try:
            test_width = font_sm.size(test_line)[0]
        except Exception:
            test_width = len(test_line) * 8
        if test_width <= max_width:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)
            current_line = word
    if current_line:
        lines.append(current_line)
    for line in lines:
        draw_text(window_surface, line, font_sm, CONST_COLORS['TEXT_GRAY'], modal_rect.centerx, y_offset)
        y_offset += 25

    # Button positions within the modal (using passed-in rects)
    draw_pixel_button(window_surface, btn_rect_play_again, "Play Again", font_md, CONST_COLORS['BTN_EASY'], CONST_COLORS['TEXT_DARK'], CONST_COLORS['BTN_SHADOW'])
    draw_pixel_button(window_surface, btn_rect_exit_game_over, "Main Menu", font_md, CONST_COLORS['BTN_HARD'], CONST_COLORS['TEXT'], CONST_COLORS['BTN_SHADOW'])


def draw_victory(window_surface, game_surface, btn_rect_play_again, btn_rect_exit_game_over):
    # Darken play area
    overlay = pygame.Surface((GAME_WIDTH, GAME_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0,0,0,120))
    game_surface.blit(overlay, (0,0))
    # Modal
    window_overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    window_overlay.fill((0,0,0,180))
    window_surface.blit(window_overlay, (0,0))
    modal_rect_center = (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
    modal_rect = pygame.Rect(modal_rect_center[0] - 150, modal_rect_center[1] - 150, 300, 300)
    pygame.draw.rect(window_surface, CONST_COLORS['BG'], modal_rect)
    pygame.draw.rect(window_surface, CONST_COLORS['MODAL_BORDER'], modal_rect, 4)
    draw_text(window_surface, 'YOU WIN!', font_xl, CONST_COLORS['TEXT_YELLOW'], modal_rect.centerx, modal_rect.top + 30)
    draw_text(window_surface, f'Score: {score}', font_md, CONST_COLORS['TEXT_BLUE'], modal_rect.centerx, modal_rect.top + 80)
    draw_text(window_surface, f'Distance: {distance} rows', font_sm, CONST_COLORS['TEXT_BLUE'], modal_rect.centerx, modal_rect.top + 105)
    draw_text(window_surface, 'Congratulations on crossing!', font_md, CONST_COLORS['TEXT_YELLOW'], modal_rect.centerx, modal_rect.top + 145)
    draw_text(window_surface, 'Can you do it faster?', font_sm, CONST_COLORS['TEXT_GRAY'], modal_rect.centerx, modal_rect.top + 175)
    draw_pixel_button(window_surface, btn_rect_play_again, "Play Again", font_md, CONST_COLORS['BTN_EASY'], CONST_COLORS['TEXT_DARK'], CONST_COLORS['BTN_SHADOW'])
    draw_pixel_button(window_surface, btn_rect_exit_game_over, "Main Menu", font_md, CONST_COLORS['BTN_HARD'], CONST_COLORS['TEXT'], CONST_COLORS['BTN_SHADOW'])


# Define button rectangles globally
btn_rect_easy = pygame.Rect(WINDOW_WIDTH // 2 - 160, 400, 100, 35)
btn_rect_medium = pygame.Rect(WINDOW_WIDTH // 2 - 50, 400, 100, 35)
btn_rect_hard = pygame.Rect(WINDOW_WIDTH // 2 + 60, 400, 100, 35)
btn_rect_play = pygame.Rect(WINDOW_WIDTH // 2 - 100, 460, 200, 50)
btn_rect_exit_landing = pygame.Rect(WINDOW_WIDTH // 2 - 100, 520, 200, 40)
# Adjusted position of UI buttons to look better on the top bar
btn_rect_pause = pygame.Rect(WINDOW_WIDTH - 85, (UI_TOP_HEIGHT - 30) // 2 + 5, 30, 30)
btn_rect_settings = pygame.Rect(WINDOW_WIDTH - 45, (UI_TOP_HEIGHT - 30) // 2 + 5, 30, 30)

# Modal Rects
modal_rect_center = (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
modal_rect = pygame.Rect(modal_rect_center[0] - 150, modal_rect_center[1] - 150, 300, 300)
btn_rect_resume = pygame.Rect(WINDOW_WIDTH // 2 - 110, modal_rect.top + 80, 100, 40)
btn_rect_exit_pause = pygame.Rect(WINDOW_WIDTH // 2 + 10, modal_rect.top + 80, 100, 40)

# Menu Difficulty Button Rects (Used in the consolidated pause/menu modal)
btn_menu_easy = pygame.Rect(modal_rect.centerx - 120, modal_rect.top + 180, 70, 30)
btn_menu_medium = pygame.Rect(modal_rect.centerx - 35, modal_rect.top + 180, 70, 30)
btn_menu_hard = pygame.Rect(modal_rect.centerx + 50, modal_rect.top + 180, 70, 30)
btn_rect_exit_menu = pygame.Rect(WINDOW_WIDTH // 2 - 100, modal_rect.bottom - 60, 200, 40)

# Game Over Button Rects
btn_rect_play_again = pygame.Rect(WINDOW_WIDTH // 2 - 110, modal_rect.bottom - 60, 100, 40)
btn_rect_exit_game_over = pygame.Rect(WINDOW_WIDTH // 2 + 10, modal_rect.bottom - 60, 100, 40)

def draw_pause_menu_modal(window_surface):
    global current_difficulty

    # Draw Menu Modal (Consolidated Pause and Settings)
    overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 150))
    window_surface.blit(overlay, (0, 0))
    pygame.draw.rect(window_surface, CONST_COLORS['BG'], modal_rect)
    pygame.draw.rect(window_surface, CONST_COLORS['MODAL_BORDER'], modal_rect, 4)

    draw_text(window_surface, "MENU / PAUSED", font_xl, CONST_COLORS['TEXT_YELLOW'], modal_rect.centerx, modal_rect.top + 30)

    # Pause/Resume Buttons
    draw_pixel_button(window_surface, btn_rect_resume, "Resume", font_md, CONST_COLORS['BTN_MEDIUM'], CONST_COLORS['TEXT_DARK'], CONST_COLORS['BTN_SHADOW'])
    draw_pixel_button(window_surface, btn_rect_exit_pause, "Exit", font_md, CONST_COLORS['BTN_HARD'], CONST_COLORS['TEXT'], CONST_COLORS['BTN_SHADOW'])

    # Difficulty Settings
    draw_text(window_surface, f"Difficulty: {current_difficulty.upper()}", font_md, CONST_COLORS['TEXT_BLUE'], modal_rect.centerx, modal_rect.top + 140)
    draw_pixel_button(window_surface, btn_menu_easy, "EASY", font_sm, CONST_COLORS['BTN_EASY'], CONST_COLORS['TEXT_DARK'], CONST_COLORS['BTN_SHADOW'], current_difficulty == 'easy')
    draw_pixel_button(window_surface, btn_menu_medium, "MED", font_sm, CONST_COLORS['BTN_MEDIUM'], CONST_COLORS['TEXT_DARK'], CONST_COLORS['BTN_SHADOW'], current_difficulty == 'medium')
    draw_pixel_button(window_surface, btn_menu_hard, "HARD", font_sm, CONST_COLORS['BTN_HARD'], CONST_COLORS['TEXT_DARK'], CONST_COLORS['BTN_SHADOW'], current_difficulty == 'hard')

    # Back to Main Menu
    draw_pixel_button(window_surface, btn_rect_exit_menu, "Main Menu", font_md, CONST_COLORS['BTN_HARD'], CONST_COLORS['TEXT'], CONST_COLORS['BTN_SHADOW'])


def main():
    global game_state, current_difficulty, score, player, shooting_stars, stars

    running = True

    create_stars()

    new_game()
    game_state = 'landing'

    while running:
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == CREATE_SHOOTING_STAR:
                shooting_stars.append(ShootingStar())

            if event.type == pygame.KEYDOWN:
                if game_state == 'playing':
                    if event.key == pygame.K_p:
                        game_state = 'paused'

                    elif not player.is_animating:
                        if event.key in (pygame.K_UP, pygame.K_w):
                            player.move(0, -1)
                        elif event.key in (pygame.K_DOWN, pygame.K_s):
                            player.move(0, 1)
                        elif event.key in (pygame.K_LEFT, pygame.K_a):
                            player.move(-1, 0)
                        elif event.key in (pygame.K_RIGHT, pygame.K_d):
                            player.move(1, 0)

                elif game_state == 'paused':
                    if event.key == pygame.K_p:
                        game_state = 'playing'
                    elif event.key == pygame.K_ESCAPE:
                        game_state = 'landing'

                elif game_state == 'gameOver':
                    if event.key in (pygame.K_r, pygame.K_SPACE):
                        new_game()
                    elif event.key == pygame.K_ESCAPE:
                        game_state = 'landing'

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if game_state == 'landing':
                    if btn_rect_easy.collidepoint(mouse_pos):
                        current_difficulty = 'easy'
                    elif btn_rect_medium.collidepoint(mouse_pos):
                        current_difficulty = 'medium'
                    elif btn_rect_hard.collidepoint(mouse_pos):
                        current_difficulty = 'hard'
                    elif btn_rect_play.collidepoint(mouse_pos):
                        new_game()
                    elif btn_rect_exit_landing.collidepoint(mouse_pos):
                        pygame.quit()
                        sys.exit()

                elif game_state == 'paused':
                    if btn_rect_resume.collidepoint(mouse_pos):
                        game_state = 'playing'
                    elif btn_rect_exit_pause.collidepoint(mouse_pos) or btn_rect_exit_menu.collidepoint(mouse_pos):
                        game_state = 'landing' # Exit to main menu

                    # Difficulty button checks in the paused menu
                    elif btn_menu_easy.collidepoint(mouse_pos):
                        current_difficulty = 'easy'
                    elif btn_menu_medium.collidepoint(mouse_pos):
                        current_difficulty = 'medium'
                    elif btn_menu_hard.collidepoint(mouse_pos):
                        current_difficulty = 'hard'

                elif game_state == 'gameOver':
                    if btn_rect_play_again.collidepoint(mouse_pos):
                        new_game()
                    elif btn_rect_exit_game_over.collidepoint(mouse_pos):
                        game_state = 'landing'

                elif game_state == 'playing':
                    # Check pause/settings buttons when actively playing
                    if btn_rect_pause.collidepoint(mouse_pos) or btn_rect_settings.collidepoint(mouse_pos):
                        game_state = 'paused'

        # --- Update Phase ---
        if game_state == 'playing':
            player.update()
            for obs in obstacles:
                obs.update()
            check_collisions()

        # --- Drawing Phase ---
        draw_background_animation(window)

        if game_state == 'landing':
            draw_logo(window, WINDOW_WIDTH // 2, 220, 200)
            draw_text(window, "PIXEL CROSSER", font_lg, CONST_COLORS['TEXT_YELLOW'], WINDOW_WIDTH // 2, 80)
            draw_pixel_button(window, btn_rect_easy, "Easy", font_sm, CONST_COLORS['BTN_EASY'], CONST_COLORS['TEXT_DARK'], CONST_COLORS['BTN_SHADOW'], current_difficulty == 'easy')
            draw_pixel_button(window, btn_rect_medium, "Medium", font_sm, CONST_COLORS['BTN_MEDIUM'], CONST_COLORS['TEXT_DARK'], CONST_COLORS['BTN_SHADOW'], current_difficulty == 'medium')
            draw_pixel_button(window, btn_rect_hard, "Hard", font_sm, CONST_COLORS['BTN_HARD'], CONST_COLORS['TEXT_DARK'], CONST_COLORS['BTN_SHADOW'], current_difficulty == 'hard')
            draw_pixel_button(window, btn_rect_play, "Play Game", font_md, CONST_COLORS['BTN_MEDIUM'], CONST_COLORS['TEXT_DARK'], CONST_COLORS['BTN_SHADOW'])
            draw_pixel_button(window, btn_rect_exit_landing, "Exit", font_md, CONST_COLORS['BTN_HARD'], CONST_COLORS['TEXT'], CONST_COLORS['BTN_SHADOW'])

        else:
            # Draw game state (playing, paused, or game over animation base)
            draw_game_background(game_surface)
            for obs in obstacles:
                obs.draw(game_surface)
            if player.alive:
                player.draw(game_surface)

            # Blit game surface onto the window below the top UI
            window.blit(game_surface, (0, UI_TOP_HEIGHT))
            draw_game_ui(window)

            # Draw persistent UI buttons (Pause and Settings)
            draw_pixel_button(window, btn_rect_settings, "⚙", font_sm, CONST_COLORS['BTN_MEDIUM'], CONST_COLORS['TEXT_DARK'], CONST_COLORS['BTN_SHADOW'])
            draw_pixel_button(window, btn_rect_pause, "⏸", font_sm, CONST_COLORS['BTN_MEDIUM'], CONST_COLORS['TEXT_DARK'], CONST_COLORS['BTN_SHADOW'])

            if game_state == 'gameOver':
                draw_game_over(window, game_surface, btn_rect_play_again, btn_rect_exit_game_over)
            elif game_state == 'victory':
                draw_victory(window, game_surface, btn_rect_play_again, btn_rect_exit_game_over)

            elif game_state == 'paused':
                draw_pause_menu_modal(window)

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    if '--preview' in sys.argv:
        create_stars()
        create_water_sparkles()

        window.fill(CONST_COLORS['BG'])
        draw_background_animation(window)
        draw_logo(window, WINDOW_WIDTH // 2, 220, 200)
        draw_text(window, "PIXEL CROSSER", font_lg, CONST_COLORS['TEXT_YELLOW'], WINDOW_WIDTH // 2, 80)
        draw_pixel_button(window, btn_rect_easy, "Easy", font_sm, CONST_COLORS['BTN_EASY'], CONST_COLORS['TEXT_DARK'], CONST_COLORS['BTN_SHADOW'], current_difficulty == 'easy')
        draw_pixel_button(window, btn_rect_medium, "Medium", font_sm, CONST_COLORS['BTN_MEDIUM'], CONST_COLORS['TEXT_DARK'], CONST_COLORS['BTN_SHADOW'], current_difficulty == 'medium')
        draw_pixel_button(window, btn_rect_hard, "Hard", font_sm, CONST_COLORS['BTN_HARD'], CONST_COLORS['TEXT_DARK'], CONST_COLORS['BTN_SHADOW'], current_difficulty == 'hard')
        draw_pixel_button(window, btn_rect_play, "Play Game", font_md, CONST_COLORS['BTN_MEDIUM'], CONST_COLORS['TEXT_DARK'], CONST_COLORS['BTN_SHADOW'])
        draw_pixel_button(window, btn_rect_exit_landing, "Exit", font_md, CONST_COLORS['BTN_HARD'], CONST_COLORS['TEXT'], CONST_COLORS['BTN_SHADOW'])


        try:
            # Note: This requires write access to the current directory
            pygame.image.save(window, os.path.join(os.getcwd(), 'preview.png'))
            print('Preview saved to preview.png')
        except Exception as e:
            print('Failed to save preview. If running in a limited environment, this may be expected.', e)

        pygame.quit()
        sys.exit()
    else:
        main()