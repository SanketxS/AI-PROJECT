from __future__ import annotations

import random
from typing import List

from game.pathfinding import astar_path
from game.state import LevelData


Grid = List[List[int]]


def _empty_grid(cols: int, rows: int) -> Grid:
    return [[0 for _ in range(cols)] for _ in range(rows)]


def _scatter_walls(grid: Grid, density: float, start: tuple[int, int], goal: tuple[int, int]) -> None:
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    total_tiles = rows * cols
    wall_count = int(total_tiles * density)

    placed = 0
    while placed < wall_count:
        x = random.randrange(cols)
        y = random.randrange(rows)
        if (x, y) in (start, goal):
            continue
        if grid[y][x] == 0:
            grid[y][x] = 1
            placed += 1


def generate_level(cols: int, rows: int, density: float, max_tries: int = 200) -> LevelData:
    start = (0, 0)
    goal = (cols - 1, rows - 1)

    for _ in range(max_tries):
        grid = _empty_grid(cols, rows)
        _scatter_walls(grid, density, start, goal)
        path = astar_path(grid, start, goal)
        if path:
            return LevelData(
                grid=grid,
                start=start,
                goal=goal,
                cols=cols,
                rows=rows,
            )

    # Fallback guaranteed solvable: empty map
    return LevelData(
        grid=_empty_grid(cols, rows),
        start=start,
        goal=goal,
        cols=cols,
        rows=rows,
    )
