from __future__ import annotations

from heapq import heappop, heappush
from typing import Dict, Iterable, List, Optional, Tuple

GridPos = Tuple[int, int]


def _heuristic(a: GridPos, b: GridPos) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _neighbors(grid: List[List[int]], node: GridPos) -> Iterable[GridPos]:
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    x, y = node

    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = x + dx, y + dy
        if 0 <= nx < cols and 0 <= ny < rows and grid[ny][nx] == 0:
            yield (nx, ny)


def astar_path(
    grid: List[List[int]],
    start: GridPos,
    goal: GridPos,
) -> Optional[List[GridPos]]:
    if start == goal:
        return [start]

    frontier: List[Tuple[int, GridPos]] = []
    heappush(frontier, (0, start))

    came_from: Dict[GridPos, GridPos] = {}
    g_score: Dict[GridPos, int] = {start: 0}

    while frontier:
        _, current = heappop(frontier)

        if current == goal:
            path = [current]
            while current in came_from:
                current = came_from[current]
                path.append(current)
            path.reverse()
            return path

        current_g = g_score[current]
        for nxt in _neighbors(grid, current):
            candidate = current_g + 1
            if nxt not in g_score or candidate < g_score[nxt]:
                g_score[nxt] = candidate
                priority = candidate + _heuristic(nxt, goal)
                heappush(frontier, (priority, nxt))
                came_from[nxt] = current

    return None
