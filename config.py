from __future__ import annotations

WINDOW_WIDTH = 1024
WINDOW_HEIGHT = 720
FPS = 60

BG_COLOR = (16, 22, 30)
GRID_BG = (28, 37, 50)
WALL_COLOR = (70, 88, 110)
PLAYER_COLOR = (255, 205, 80)
GOAL_COLOR = (70, 215, 125)
PATH_COLOR = (94, 173, 255)
TEXT_COLOR = (235, 241, 250)
WARNING_COLOR = (255, 120, 120)

BASE_GRID_COLS = 12
BASE_GRID_ROWS = 9
MAX_GRID_COLS = 26
MAX_GRID_ROWS = 18

BASE_TIME_LIMIT = 45.0
MIN_TIME_LIMIT = 15.0

BASE_WALL_DENSITY = 0.14
MAX_WALL_DENSITY = 0.34

AUTO_MOVE_INTERVAL = 0.10
MANUAL_MOVE_COOLDOWN = 0.10

SCORE_LEVEL_CLEAR = 100
SCORE_TIME_BONUS_MULTIPLIER = 8
SCORE_TIMEOUT_PENALTY = 30


def get_level_settings(level: int) -> dict:
    level = max(1, level)

    cols = min(MAX_GRID_COLS, BASE_GRID_COLS + (level - 1) // 2)
    rows = min(MAX_GRID_ROWS, BASE_GRID_ROWS + (level - 1) // 3)
    wall_density = min(MAX_WALL_DENSITY, BASE_WALL_DENSITY + (level - 1) * 0.013)

    time_limit = max(
        MIN_TIME_LIMIT,
        BASE_TIME_LIMIT - (level - 1) * 1.75,
    )

    return {
        "cols": cols,
        "rows": rows,
        "wall_density": wall_density,
        "time_limit": time_limit,
    }
