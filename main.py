from __future__ import annotations

import sys
from typing import Optional

import pygame

from config import (
    AUTO_MOVE_INTERVAL,
    BG_COLOR,
    FPS,
    GRID_BG,
    MANUAL_MOVE_COOLDOWN,
    PATH_COLOR,
    PLAYER_COLOR,
    SCORE_TIMEOUT_PENALTY,
    TEXT_COLOR,
    WARNING_COLOR,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    WALL_COLOR,
    GOAL_COLOR,
    get_level_settings,
)
from game.level_generator import generate_level
from game.pathfinding import astar_path
from game.state import LevelData, RunState


class AStarGame:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("A* Quest")
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()

        self.font = pygame.font.SysFont("consolas", 24)
        self.font_small = pygame.font.SysFont("consolas", 18)
        self.font_big = pygame.font.SysFont("consolas", 38)

        self.state = RunState()
        self.level_data: Optional[LevelData] = None
        self.player_pos = (0, 0)
        self.cached_path: Optional[list[tuple[int, int]]] = None
        self.path_index = 0
        self.level_complete_data: Optional[LevelData] = None
        self.level_complete_path: Optional[list[tuple[int, int]]] = None
        self.level_complete_player = (0, 0)
        self.player_route: list[tuple[int, int]] = []
        self.pending_level = 1
        self.unlocked_max_level = 1
        self.selected_level = 1
        self.level_result_text = ""

        self.status_text = "Press ENTER to start"
        self.game_phase = "menu"
        self.manual_cooldown = 0.0
        self.auto_cooldown = 0.0

        self.grid_origin = (40, 120)
        self.tile_size = 32
        self.next_button_rect = pygame.Rect(WINDOW_WIDTH // 2 - 170, 640, 150, 44)
        self.select_button_rect = pygame.Rect(WINDOW_WIDTH // 2 + 20, 640, 210, 44)

    def setup_level(self) -> None:
        settings = get_level_settings(self.state.level)
        self.level_data = generate_level(
            cols=settings["cols"],
            rows=settings["rows"],
            density=settings["wall_density"],
        )
        self.player_pos = self.level_data.start
        self.player_route = [self.player_pos]
        self.state.timer = settings["time_limit"]
        self.state.steps = 0
        self.state.mode_auto = False
        self.cached_path = None
        self.path_index = 0
        self.status_text = "Reach the goal. [TAB] toggle AUTO A*"

        cols, rows = self.level_data.cols, self.level_data.rows
        max_tile_w = (WINDOW_WIDTH - 80) // cols
        max_tile_h = (WINDOW_HEIGHT - 180) // rows
        self.tile_size = max(18, min(max_tile_w, max_tile_h))

    def start_new_game(self) -> None:
        self.state = RunState()
        self.pending_level = 1
        self.level_complete_data = None
        self.level_complete_path = None
        self.unlocked_max_level = 1
        self.selected_level = 1
        self.setup_level()
        self.game_phase = "running"

    def begin_level_complete_phase(self) -> None:
        if not self.level_data:
            return

        self.level_complete_data = self.level_data
        self.level_complete_player = self.player_pos
        self.level_complete_path = astar_path(
            self.level_data.grid,
            self.level_data.start,
            self.level_data.goal,
        )

        optimal_steps = 0
        if self.level_complete_path:
            optimal_steps = max(0, len(self.level_complete_path) - 1)

        player_steps = self.state.steps
        exact_match = bool(self.level_complete_path) and self.player_route == self.level_complete_path

        if exact_match:
            gained = 1000
            self.level_result_text = "Exact A* path followed"
        elif player_steps == optimal_steps:
            gained = 750
            self.level_result_text = "Different path, but optimal step count"
        else:
            extra_steps = max(0, player_steps - optimal_steps)
            gained = max(100, 750 - extra_steps * 50)
            self.level_result_text = f"{extra_steps} extra steps over optimal"

        self.state.score += gained
        self.pending_level = self.state.level + 1
        self.unlocked_max_level = max(self.unlocked_max_level, self.pending_level)
        self.state.mode_auto = False
        self.cached_path = None
        self.path_index = 0

        self.status_text = f"Level {self.state.level} clear! +{gained} points"
        self.game_phase = "level_complete"

    def advance_to_next_level(self) -> None:
        self.state.level = self.pending_level
        self.selected_level = self.state.level
        self.setup_level()
        self.game_phase = "running"

    def open_level_select(self) -> None:
        self.selected_level = min(self.pending_level, self.unlocked_max_level)
        self.game_phase = "level_select"

    def start_selected_level(self) -> None:
        self.state.level = self.selected_level
        self.pending_level = self.state.level + 1
        self.setup_level()
        self.game_phase = "running"

    def compute_auto_path(self) -> None:
        if not self.level_data:
            return
        self.cached_path = astar_path(self.level_data.grid, self.player_pos, self.level_data.goal)
        self.path_index = 0

    def try_move(self, dx: int, dy: int) -> None:
        if not self.level_data:
            return
        x, y = self.player_pos
        nx, ny = x + dx, y + dy

        if 0 <= nx < self.level_data.cols and 0 <= ny < self.level_data.rows:
            if self.level_data.grid[ny][nx] == 0:
                self.player_pos = (nx, ny)
                self.player_route.append(self.player_pos)
                self.state.steps += 1

    def update_running(self, dt: float) -> None:
        if not self.level_data:
            return

        self.state.timer -= dt
        if self.state.timer <= 0:
            self.state.score = max(0, self.state.score - SCORE_TIMEOUT_PENALTY)
            self.status_text = "Time up! Press ENTER for restart"
            self.game_phase = "game_over"
            return

        self.manual_cooldown = max(0.0, self.manual_cooldown - dt)
        self.auto_cooldown = max(0.0, self.auto_cooldown - dt)

        if self.state.mode_auto and self.auto_cooldown == 0.0:
            if self.cached_path is None:
                self.compute_auto_path()

            if self.cached_path and len(self.cached_path) > 1:
                self.path_index = min(self.path_index + 1, len(self.cached_path) - 1)
                self.player_pos = self.cached_path[self.path_index]
                self.player_route.append(self.player_pos)
                self.state.steps += 1
                self.auto_cooldown = AUTO_MOVE_INTERVAL

            if not self.cached_path:
                self.state.mode_auto = False
                self.status_text = "No path found. Continue in manual mode"

        if self.player_pos == self.level_data.goal:
            self.begin_level_complete_phase()

    def draw_grid(
        self,
        level_data: Optional[LevelData] = None,
        player_pos: Optional[tuple[int, int]] = None,
        overlay_path: Optional[list[tuple[int, int]]] = None,
        overlay_from_index: int = 0,
    ) -> None:
        if level_data is None:
            level_data = self.level_data

        if not level_data:
            return

        if player_pos is None:
            player_pos = self.player_pos

        ox, oy = self.grid_origin
        ts = self.tile_size

        for y in range(level_data.rows):
            for x in range(level_data.cols):
                rect = pygame.Rect(ox + x * ts, oy + y * ts, ts - 1, ts - 1)
                color = GRID_BG if level_data.grid[y][x] == 0 else WALL_COLOR
                pygame.draw.rect(self.screen, color, rect)

        gx, gy = level_data.goal
        goal_rect = pygame.Rect(ox + gx * ts, oy + gy * ts, ts - 1, ts - 1)
        pygame.draw.rect(self.screen, GOAL_COLOR, goal_rect)

        if overlay_path is not None:
            for px, py in overlay_path[overlay_from_index:]:
                hint_rect = pygame.Rect(
                    ox + px * ts + ts // 4,
                    oy + py * ts + ts // 4,
                    ts // 2,
                    ts // 2,
                )
                pygame.draw.rect(self.screen, PATH_COLOR, hint_rect)
        elif self.state.mode_auto and self.cached_path:
            for px, py in self.cached_path[self.path_index:]:
                hint_rect = pygame.Rect(
                    ox + px * ts + ts // 4,
                    oy + py * ts + ts // 4,
                    ts // 2,
                    ts // 2,
                )
                pygame.draw.rect(self.screen, PATH_COLOR, hint_rect)

        px, py = player_pos
        player_rect = pygame.Rect(ox + px * ts + 2, oy + py * ts + 2, ts - 5, ts - 5)
        pygame.draw.rect(self.screen, PLAYER_COLOR, player_rect)

    def draw_level_complete(self) -> None:
        self.draw_grid(
            level_data=self.level_complete_data,
            player_pos=self.level_complete_player,
            overlay_path=self.level_complete_path,
        )
        self.draw_ui()

        heading = self.font_big.render("A* Correct Path", True, TEXT_COLOR)
        self.screen.blit(heading, (WINDOW_WIDTH // 2 - heading.get_width() // 2, 560))

        path_len = 0
        if self.level_complete_path:
            path_len = max(0, len(self.level_complete_path) - 1)

        msg = self.font_small.render(
            f"Optimal path length: {path_len}",
            True,
            TEXT_COLOR,
        )
        self.screen.blit(msg, (WINDOW_WIDTH // 2 - msg.get_width() // 2, 606))

        score_rule_msg = self.font_small.render(
            self.level_result_text,
            True,
            WARNING_COLOR,
        )
        self.screen.blit(score_rule_msg, (WINDOW_WIDTH // 2 - score_rule_msg.get_width() // 2, 628))

        mouse_pos = pygame.mouse.get_pos()
        next_color = PATH_COLOR if self.next_button_rect.collidepoint(mouse_pos) else GRID_BG
        select_color = PATH_COLOR if self.select_button_rect.collidepoint(mouse_pos) else GRID_BG

        pygame.draw.rect(self.screen, next_color, self.next_button_rect, border_radius=8)
        pygame.draw.rect(self.screen, WARNING_COLOR, self.next_button_rect, width=2, border_radius=8)
        pygame.draw.rect(self.screen, select_color, self.select_button_rect, border_radius=8)
        pygame.draw.rect(self.screen, WARNING_COLOR, self.select_button_rect, width=2, border_radius=8)

        next_txt = self.font_small.render("NEXT", True, TEXT_COLOR)
        self.screen.blit(
            next_txt,
            (
                self.next_button_rect.centerx - next_txt.get_width() // 2,
                self.next_button_rect.centery - next_txt.get_height() // 2,
            ),
        )

        select_txt = self.font_small.render("LEVEL MENU", True, TEXT_COLOR)
        self.screen.blit(
            select_txt,
            (
                self.select_button_rect.centerx - select_txt.get_width() // 2,
                self.select_button_rect.centery - select_txt.get_height() // 2,
            ),
        )

        tip = self.font_small.render("Press ENTER for NEXT or N for menu", True, WARNING_COLOR)
        self.screen.blit(tip, (WINDOW_WIDTH // 2 - tip.get_width() // 2, 690))

    def handle_click(self, pos: tuple[int, int]) -> None:
        if self.game_phase == "level_complete":
            if self.next_button_rect.collidepoint(pos):
                self.advance_to_next_level()
            elif self.select_button_rect.collidepoint(pos):
                self.open_level_select()

    def draw_level_select(self) -> None:
        title = self.font_big.render("SELECT NEXT LEVEL", True, TEXT_COLOR)
        hint = self.font_small.render(
            "Use LEFT/RIGHT or A/D to choose, ENTER to start, ESC to cancel",
            True,
            TEXT_COLOR,
        )
        unlocked = self.font_small.render(
            f"Unlocked levels: 1 to {self.unlocked_max_level}",
            True,
            TEXT_COLOR,
        )

        self.screen.blit(title, (WINDOW_WIDTH // 2 - title.get_width() // 2, 200))
        self.screen.blit(hint, (WINDOW_WIDTH // 2 - hint.get_width() // 2, 260))
        self.screen.blit(unlocked, (WINDOW_WIDTH // 2 - unlocked.get_width() // 2, 290))

        card = pygame.Rect(WINDOW_WIDTH // 2 - 130, 340, 260, 140)
        pygame.draw.rect(self.screen, GRID_BG, card, border_radius=10)
        pygame.draw.rect(self.screen, PATH_COLOR, card, width=3, border_radius=10)

        level_txt = self.font_big.render(f"LEVEL {self.selected_level}", True, TEXT_COLOR)
        self.screen.blit(level_txt, (WINDOW_WIDTH // 2 - level_txt.get_width() // 2, 390))

        note = self.font_small.render(
            "Selection keeps your current score progression.",
            True,
            TEXT_COLOR,
        )
        self.screen.blit(note, (WINDOW_WIDTH // 2 - note.get_width() // 2, 530))

    def draw_ui(self) -> None:
        mode_txt = "AUTO A*" if self.state.mode_auto else "MANUAL"
        timer_color = WARNING_COLOR if self.state.timer < 8 else TEXT_COLOR

        hud = [
            f"Level: {self.state.level}",
            f"Score: {self.state.score}",
            f"Timer: {self.state.timer:0.1f}",
            f"Mode: {mode_txt}",
            f"Steps: {self.state.steps}",
        ]

        x = 40
        for piece in hud:
            color = timer_color if piece.startswith("Timer") else TEXT_COLOR
            surf = self.font.render(piece, True, color)
            self.screen.blit(surf, (x, 30))
            x += surf.get_width() + 24

        status = self.font_small.render(self.status_text, True, TEXT_COLOR)
        self.screen.blit(status, (40, 78))

        controls = self.font_small.render(
            "Controls: Arrow/WASD move | TAB toggle AUTO | R restart | ESC quit",
            True,
            TEXT_COLOR,
        )
        self.screen.blit(controls, (40, WINDOW_HEIGHT - 36))

    def draw_menu(self) -> None:
        title = self.font_big.render("A* QUEST", True, TEXT_COLOR)
        subtitle = self.font.render("Pathfinding Challenge", True, TEXT_COLOR)
        line1 = self.font_small.render("Manual mode + Auto A* mode", True, TEXT_COLOR)
        line2 = self.font_small.render("Score more by finishing faster.", True, TEXT_COLOR)
        line3 = self.font_small.render("Press ENTER to begin", True, WARNING_COLOR)

        self.screen.blit(title, (WINDOW_WIDTH // 2 - title.get_width() // 2, 240))
        self.screen.blit(subtitle, (WINDOW_WIDTH // 2 - subtitle.get_width() // 2, 300))
        self.screen.blit(line1, (WINDOW_WIDTH // 2 - line1.get_width() // 2, 360))
        self.screen.blit(line2, (WINDOW_WIDTH // 2 - line2.get_width() // 2, 390))
        self.screen.blit(line3, (WINDOW_WIDTH // 2 - line3.get_width() // 2, 430))

    def draw_game_over(self) -> None:
        over = self.font_big.render("TIME UP", True, WARNING_COLOR)
        score = self.font.render(f"Final Score: {self.state.score}", True, TEXT_COLOR)
        hint = self.font_small.render("Press ENTER to restart", True, TEXT_COLOR)

        self.screen.blit(over, (WINDOW_WIDTH // 2 - over.get_width() // 2, 280))
        self.screen.blit(score, (WINDOW_WIDTH // 2 - score.get_width() // 2, 340))
        self.screen.blit(hint, (WINDOW_WIDTH // 2 - hint.get_width() // 2, 385))

    def handle_key(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            if self.game_phase == "level_select":
                self.game_phase = "level_complete"
                return
            pygame.quit()
            sys.exit(0)

        if key == pygame.K_RETURN:
            if self.game_phase in ("menu", "game_over"):
                self.start_new_game()
            elif self.game_phase == "level_complete":
                self.advance_to_next_level()
            elif self.game_phase == "level_select":
                self.start_selected_level()
            return

        if key == pygame.K_r:
            self.start_new_game()
            return

        if self.game_phase == "level_complete":
            if key == pygame.K_n:
                self.open_level_select()
            return

        if self.game_phase == "level_select":
            if key in (pygame.K_LEFT, pygame.K_a):
                self.selected_level = max(1, self.selected_level - 1)
            elif key in (pygame.K_RIGHT, pygame.K_d):
                self.selected_level = min(self.unlocked_max_level, self.selected_level + 1)
            return

        if self.game_phase != "running":
            return

        if key == pygame.K_n:
            self.open_level_select()
            return

        if key == pygame.K_TAB:
            self.state.mode_auto = not self.state.mode_auto
            if self.state.mode_auto:
                self.compute_auto_path()
                if not self.cached_path:
                    self.state.mode_auto = False
                    self.status_text = "No path for AUTO. Continue manual"
                else:
                    self.status_text = "AUTO A* enabled"
            else:
                self.status_text = "MANUAL mode enabled"
            return

        if self.state.mode_auto or self.manual_cooldown > 0:
            return

        if key in (pygame.K_UP, pygame.K_w):
            self.try_move(0, -1)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.try_move(0, 1)
        elif key in (pygame.K_LEFT, pygame.K_a):
            self.try_move(-1, 0)
        elif key in (pygame.K_RIGHT, pygame.K_d):
            self.try_move(1, 0)
        else:
            return

        self.manual_cooldown = MANUAL_MOVE_COOLDOWN
        self.cached_path = None
        self.path_index = 0

    def run(self) -> None:
        while True:
            dt = self.clock.tick(FPS) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit(0)
                if event.type == pygame.KEYDOWN:
                    self.handle_key(event.key)
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.handle_click(event.pos)

            if self.game_phase == "running":
                self.update_running(dt)
            elif self.game_phase == "level_complete":
                pass

            self.screen.fill(BG_COLOR)

            if self.game_phase == "menu":
                self.draw_menu()
            elif self.game_phase == "game_over":
                self.draw_game_over()
            elif self.game_phase == "level_complete":
                self.draw_level_complete()
            elif self.game_phase == "level_select":
                self.draw_level_select()
            else:
                self.draw_grid()
                self.draw_ui()

            pygame.display.flip()


def main() -> None:
    game = AStarGame()
    game.run()


if __name__ == "__main__":
    main()
