from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

GridPos = Tuple[int, int]


@dataclass
class LevelData:
    grid: List[List[int]]
    start: GridPos
    goal: GridPos
    cols: int
    rows: int


@dataclass
class RunState:
    level: int = 1
    score: int = 0
    timer: float = 0.0
    mode_auto: bool = False
    steps: int = 0
