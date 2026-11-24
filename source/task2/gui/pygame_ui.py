from pathlib import Path
import pygame

from agents.sample_agent import RandomAgent
from engine.board import Board
from engine.constants import (
    ACTION_FIRE,
    ACTION_MOVE_DOWN,
    ACTION_MOVE_LEFT,
    ACTION_MOVE_RIGHT,
    ACTION_MOVE_UP,
    ACTION_STAY,
    BASE_INITIAL_HP,
    DIR_DOWN,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_UP,
    PLAYER_MAX,
    PLAYER_MIN,
    TANK_INITIAL_HP,
)
from engine.game_state import GameState
from gui.plugin_loader import PluginLoader


WINDOW_WIDTH = 1140
WINDOW_HEIGHT = 720
DISPLAY_FPS = 60

BOARD_ORIGIN_X = 44
BOARD_ORIGIN_Y = 56
CELL_SIZE = 44

SPEED_PRESETS_MS = (
    800,
    400,
    200,
    80,
    20,
)

COLOR_BG = (22, 26, 33)
COLOR_PANEL = (32, 38, 48)
COLOR_PANEL_BORDER = (62, 72, 88)
COLOR_TILE_A = (40, 46, 56)
COLOR_TILE_B = (35, 41, 50)
COLOR_GRID_LINE = (50, 58, 70)

COLOR_TEXT = (236, 240, 245)
COLOR_TEXT_DIM = (165, 175, 190)
COLOR_WARNING = (245, 195, 80)
COLOR_ERROR = (240, 105, 105)
COLOR_SUCCESS = (105, 215, 145)

COLOR_P0 = (70, 165, 245)
COLOR_P0_DARK = (38, 95, 155)
COLOR_P0_BULLET = (145, 225, 255)

COLOR_P1 = (235, 95, 95)
COLOR_P1_DARK = (145, 48, 48)
COLOR_P1_BULLET = (255, 185, 110)

COLOR_WALL_3 = (155, 115, 78)
COLOR_WALL_2 = (128, 92, 62)
COLOR_WALL_1 = (96, 68, 48)

COLOR_BTN = (52, 62, 78)
COLOR_BTN_HOVER = (70, 84, 105)
COLOR_BTN_ACTIVE = (55, 130, 195)
COLOR_BTN_PRIMARY = (48, 150, 98)
COLOR_BTN_PRIMARY_HOVER = (62, 175, 116)
COLOR_MODAL_BACKDROP = (12, 15, 20)


class UIButton:
    def __init__(self, rect, label, payload=None, primary=False):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.payload = payload
        self.primary = primary
        self.active = False

    def contains(self, pos):
        return self.rect.collidepoint(pos)

    def draw(self, surface, font, mouse_pos):
        hovered = self.rect.collidepoint(mouse_pos)
        if self.active:
            bg_color = COLOR_BTN_ACTIVE
        elif self.primary:
            if hovered:
                bg_color = COLOR_BTN_PRIMARY_HOVER
            else:
                bg_color = COLOR_BTN_PRIMARY
        else:
            if hovered:
                bg_color = COLOR_BTN_HOVER
            else:
                bg_color = COLOR_BTN

        pygame.draw.rect(surface, bg_color, self.rect, border_radius=6)
        pygame.draw.rect(surface, COLOR_PANEL_BORDER, self.rect, 1, border_radius=6)

        text_surface = font.render(self.label, True, COLOR_TEXT)
        text_rect = text_surface.get_rect(center=self.rect.center)
        surface.blit(text_surface, text_rect)


class AgentSlotConfig:
    def __init__(self, mode, label, file_path=None):
        self.mode = mode
        self.label = label
        self.file_path = file_path


class TankBattleUI:
    def __init__(
        self,
        initial_map="Classic",
        p0_spec="human",
        p1_spec="random",
        step_delay_ms=400,
        autostart=False,
    ):
        pygame.init()
        pygame.display.set_caption("Tank Battle - Adversarial Search (Task 2A)")
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()

        self.font_title = pygame.font.Font(None, 42)
        self.font_heading = pygame.font.Font(None, 28)
        self.font_body = pygame.font.Font(None, 23)
        self.font_small = pygame.font.Font(None, 19)

        self.plugin_loader = PluginLoader()
        self.task2b_agents = self.plugin_loader.discover_task2b_agents()

        self.preset_names = Board.get_preset_names()
        self.custom_map_path = None
        self.selected_map = "Classic"
        self._apply_initial_map(initial_map)

        self.speed_index = self._find_nearest_speed_index(step_delay_ms)
        self.step_delay_ms = SPEED_PRESETS_MS[self.speed_index]

        self.slot_configs = {
            PLAYER_MAX: self._parse_initial_agent_spec(p0_spec, "Human"),
            PLAYER_MIN: self._parse_initial_agent_spec(p1_spec, "RandomAgent"),
        }

        self.current_screen = "MENU"
        self.running = True
        self.paused = False
        self.step_timer_ms = 0

        self.state = None
        self.agents = {
            PLAYER_MAX: None,
            PLAYER_MIN: None,
        }
        self.last_actions = {
            PLAYER_MAX: "-",
            PLAYER_MIN: "-",
        }
        self.agent_stats = {
            PLAYER_MAX: self._empty_stats(),
            PLAYER_MIN: self._empty_stats(),
        }

        self.menu_error = ""
        self.notice_message = ""

        self.modal_open = False
        self.modal_target_player = PLAYER_MAX
        self.modal_input_text = ""
        self.modal_error = ""
        self.modal_file_candidates = []
        self.modal_file_buttons = []
        self.modal_load_btn = None
        self.modal_cancel_btn = None

        self.menu_map_buttons = []
        self.menu_agent_buttons = {
            PLAYER_MAX: [],
            PLAYER_MIN: [],
        }
        self.menu_speed_buttons = []
        self.menu_start_btn = None
        self.menu_quit_btn = None

        self.game_play_pause_btn = None
        self.game_step_btn = None
        self.game_speed_down_btn = None
        self.game_speed_up_btn = None
        self.game_restart_btn = None
        self.game_menu_btn = None

        self._build_menu_widgets()
        self._build_game_widgets()

        if autostart:
            self._start_match()

    def _empty_stats(self):
        return {
            "explored_states": 0,
            "max_depth_reached": 0,
            "last_execution_time_ms": 0.0,
        }

    def _find_nearest_speed_index(self, delay_ms):
        best_index = 1
        best_diff = abs(SPEED_PRESETS_MS[1] - delay_ms)
        total = len(SPEED_PRESETS_MS)
        for i in range(total):
            diff = abs(SPEED_PRESETS_MS[i] - delay_ms)
            if diff < best_diff:
                best_diff = diff
                best_index = i
        return best_index

    def _apply_initial_map(self, initial_map):
        if initial_map in self.preset_names:
            self.selected_map = initial_map
            return

        candidate = Path(initial_map).expanduser()
        if candidate.exists() and candidate.is_file():
            self.custom_map_path = candidate.resolve()
            self.selected_map = "Custom"
        else:
            self.selected_map = self.preset_names[0]

    def _parse_initial_agent_spec(self, spec_text, fallback_mode):
        if spec_text is None:
            if fallback_mode == "Human":
                return AgentSlotConfig("human", "Human (Keyboard)")
            return AgentSlotConfig("random", "RandomAgent")

        lowered = spec_text.strip().lower()
        if lowered == "human":
            return AgentSlotConfig("human", "Human (Keyboard)")
        if lowered == "random":
            return AgentSlotConfig("random", "RandomAgent")

        for entry in self.task2b_agents:
            label = entry[0]
            file_path = entry[1]
            if lowered == label.lower() or lowered == file_path.stem.lower():
                return AgentSlotConfig("plugin", label, file_path)

        resolved = self.plugin_loader.resolve_path(spec_text)
        return AgentSlotConfig("plugin", "Plugin: " + resolved.name, resolved)

    def _build_menu_widgets(self):
        self.menu_map_buttons = []
        map_x = 60
        map_y = 128
        for map_name in self.preset_names:
            btn = UIButton((map_x, map_y, 165, 40), map_name, payload=map_name)
            self.menu_map_buttons.append(btn)
            map_x = map_x + 180

        self.menu_speed_buttons = []
        speed_labels = (
            "Slow (800ms)",
            "Normal (400ms)",
            "Fast (200ms)",
            "Rapid (80ms)",
            "Turbo (20ms)",
        )
        sx = 60
        sy = 548
        for i in range(len(speed_labels)):
            btn = UIButton((sx, sy, 150, 38), speed_labels[i], payload=i)
            self.menu_speed_buttons.append(btn)
            sx = sx + 162

        self.menu_agent_buttons = {
            PLAYER_MAX: [],
            PLAYER_MIN: [],
        }

        panel_positions = (
            (PLAYER_MAX, 60),
            (PLAYER_MIN, 590),
        )
        for pair in panel_positions:
            pid = pair[0]
            base_x = pair[1]
            options = [
                ("human", "Human (Keyboard)", None),
                ("random", "RandomAgent", None),
            ]
            for entry in self.task2b_agents:
                options.append(("plugin", entry[0], entry[1]))
            options.append(("browse", "Load Plugin (.py)...", None))

            col_width = 225
            row_height = 42
            gap_x = 16
            gap_y = 12
            start_y = 264

            for idx in range(len(options)):
                opt = options[idx]
                col = idx % 2
                row = idx // 2
                bx = base_x + 18 + col * (col_width + gap_x)
                by = start_y + row * (row_height + gap_y)
                btn = UIButton((bx, by, col_width, row_height), opt[1], payload=opt)
                self.menu_agent_buttons[pid].append(btn)

        self.menu_start_btn = UIButton((370, 622, 220, 48), "START MATCH", primary=True)
        self.menu_quit_btn = UIButton((610, 622, 160, 48), "QUIT")

    def _build_game_widgets(self):
        bar_y = 650
        self.game_play_pause_btn = UIButton((44, bar_y, 118, 40), "Pause", primary=True)
        self.game_step_btn = UIButton((172, bar_y, 92, 40), "Step")
        self.game_speed_down_btn = UIButton((274, bar_y, 92, 40), "Slower")
        self.game_speed_up_btn = UIButton((376, bar_y, 92, 40), "Faster")
        self.game_restart_btn = UIButton((478, bar_y, 96, 40), "Restart")
        self.game_menu_btn = UIButton((584, bar_y, 82, 40), "Menu")

    def _open_plugin_modal(self, player_id):
        self.modal_open = True
        self.modal_target_player = player_id
        self.modal_error = ""
        current_cfg = self.slot_configs[player_id]
        if current_cfg.mode == "plugin" and current_cfg.file_path is not None:
            self.modal_input_text = str(current_cfg.file_path)
        else:
            self.modal_input_text = ""

        self.modal_file_candidates = self.plugin_loader.discover_selectable_plugin_files()
        self.modal_file_buttons = []

        modal_x = 190
        list_y = 286
        max_items = 6
        count = len(self.modal_file_candidates)
        if count > max_items:
            count = max_items

        for i in range(count):
            file_path = self.modal_file_candidates[i]
            rel_label = self._format_short_path(file_path)
            btn = UIButton((modal_x + 30, list_y + i * 40, 700, 34), rel_label, payload=file_path)
            self.modal_file_buttons.append(btn)

        self.modal_load_btn = UIButton((modal_x + 480, 550, 120, 40), "Load", primary=True)
        self.modal_cancel_btn = UIButton((modal_x + 610, 550, 120, 40), "Cancel")

    def _format_short_path(self, file_path):
        try:
            rel = file_path.relative_to(self.plugin_loader.project_root)
            return str(rel)
        except ValueError:
            return str(file_path)

    def _confirm_plugin_path(self, raw_path_text):
        cleaned = raw_path_text.strip()
        if len(cleaned) == 0:
            self.modal_error = "Please enter or select a .py file path."
            return

        try:
            resolved = self.plugin_loader.resolve_path(cleaned)
            test_agent = self.plugin_loader.create_agent_from_file(resolved, self.modal_target_player)
            agent_label = "Plugin: " + str(getattr(test_agent, "name", resolved.stem))
            self.slot_configs[self.modal_target_player] = AgentSlotConfig("plugin", agent_label, resolved)
            self.modal_open = False
            self.modal_error = ""
            self.menu_error = ""
        except Exception as exc:
            self.modal_error = str(exc)

    def _create_board(self):
        if self.selected_map == "Custom" and self.custom_map_path is not None:
            return Board.from_file(self.custom_map_path)
        return Board.from_preset(self.selected_map)

    def _create_agent_from_config(self, config, player_id):
        if config.mode == "human":
            return None
        if config.mode == "random":
            return RandomAgent(player_id)
        if config.mode == "plugin":
            return self.plugin_loader.create_agent_from_file(config.file_path, player_id)
        raise ValueError("Unsupported agent mode: " + str(config.mode))

    def _start_match(self):
        try:
            board = self._create_board()
            agent_p0 = self._create_agent_from_config(self.slot_configs[PLAYER_MAX], PLAYER_MAX)
            agent_p1 = self._create_agent_from_config(self.slot_configs[PLAYER_MIN], PLAYER_MIN)
        except Exception as exc:
            self.menu_error = "Failed to start match: " + str(exc)
            self.current_screen = "MENU"
            return

        self.state = GameState.from_board(board)
        self.agents[PLAYER_MAX] = agent_p0
        self.agents[PLAYER_MIN] = agent_p1
        self.last_actions[PLAYER_MAX] = "-"
        self.last_actions[PLAYER_MIN] = "-"
        self.agent_stats[PLAYER_MAX] = self._empty_stats()
        self.agent_stats[PLAYER_MIN] = self._empty_stats()
        self.paused = False
        self.step_timer_ms = 0
        self.notice_message = ""
        self.menu_error = ""
        self.current_screen = "GAME"

    def _is_human_player(self, player_id):
        return self.agents[player_id] is None

    def _read_agent_stats(self, agent):
        explored = getattr(agent, "explored_states", 0)
        depth = getattr(agent, "max_depth_reached", 0)
        exec_ms = getattr(agent, "last_execution_time_ms", 0.0)
        return {
            "explored_states": int(explored),
            "max_depth_reached": int(depth),
            "last_execution_time_ms": float(exec_ms),
        }

    def _execute_ai_turn(self):
        if self.state is None or self.state.is_terminal():
            return

        pid = self.state.current_player
        agent = self.agents[pid]
        if agent is None:
            return

        action, warning = self.plugin_loader.safe_choose_action(agent, self.state, pid)
        self.last_actions[pid] = action
        self.agent_stats[pid] = self._read_agent_stats(agent)
        self.notice_message = warning
        self.state = self.state.apply_action(pid, action)

    def _execute_human_action(self, action):
        if self.state is None or self.state.is_terminal():
            return

        pid = self.state.current_player
        if not self._is_human_player(pid):
            return

        legal_actions = self.state.get_legal_actions(pid)
        if action not in legal_actions:
            self.notice_message = "Move blocked (already facing obstacle)."
            return

        self.last_actions[pid] = action
        self.agent_stats[pid] = self._empty_stats()
        self.notice_message = ""
        self.state = self.state.apply_action(pid, action)
        self.step_timer_ms = 0

    def _map_key_to_action(self, key):
        if key == pygame.K_UP or key == pygame.K_w:
            return ACTION_MOVE_UP
        if key == pygame.K_DOWN or key == pygame.K_s:
            return ACTION_MOVE_DOWN
        if key == pygame.K_LEFT or key == pygame.K_a:
            return ACTION_MOVE_LEFT
        if key == pygame.K_RIGHT or key == pygame.K_d:
            return ACTION_MOVE_RIGHT
        if key == pygame.K_SPACE or key == pygame.K_f:
            return ACTION_FIRE
        if key == pygame.K_e or key == pygame.K_RETURN:
            return ACTION_STAY
        return None

    def _handle_modal_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.modal_open = False
                return
            if event.key == pygame.K_RETURN:
                self._confirm_plugin_path(self.modal_input_text)
                return
            if event.key == pygame.K_BACKSPACE:
                if len(self.modal_input_text) > 0:
                    self.modal_input_text = self.modal_input_text[:-1]
                return
            if len(event.unicode) > 0 and event.unicode.isprintable():
                self.modal_input_text = self.modal_input_text + event.unicode
                return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if self.modal_cancel_btn.contains(pos):
                self.modal_open = False
                return
            if self.modal_load_btn.contains(pos):
                self._confirm_plugin_path(self.modal_input_text)
                return
            for btn in self.modal_file_buttons:
                if btn.contains(pos):
                    self.modal_input_text = str(btn.payload)
                    self._confirm_plugin_path(self.modal_input_text)
                    return

    def _handle_menu_event(self, event):
        if self.modal_open:
            self._handle_modal_event(event)
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos

            for btn in self.menu_map_buttons:
                if btn.contains(pos):
                    self.selected_map = btn.payload
                    self.menu_error = ""
                    return

            for btn in self.menu_speed_buttons:
                if btn.contains(pos):
                    self.speed_index = btn.payload
                    self.step_delay_ms = SPEED_PRESETS_MS[self.speed_index]
                    return

            for pid in (PLAYER_MAX, PLAYER_MIN):
                for btn in self.menu_agent_buttons[pid]:
                    if btn.contains(pos):
                        opt = btn.payload
                        mode = opt[0]
                        label = opt[1]
                        file_path = opt[2]
                        if mode == "browse":
                            self._open_plugin_modal(pid)
                        else:
                            self.slot_configs[pid] = AgentSlotConfig(mode, label, file_path)
                            self.menu_error = ""
                        return

            if self.menu_start_btn.contains(pos):
                self._start_match()
                return

            if self.menu_quit_btn.contains(pos):
                self.running = False
                return

    def _handle_game_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if self.game_play_pause_btn.contains(pos):
                self.paused = not self.paused
                self.step_timer_ms = 0
                return
            if self.game_step_btn.contains(pos):
                self.paused = True
                if not self.state.is_terminal():
                    if not self._is_human_player(self.state.current_player):
                        self._execute_ai_turn()
                return
            if self.game_speed_down_btn.contains(pos):
                if self.speed_index > 0:
                    self.speed_index = self.speed_index - 1
                    self.step_delay_ms = SPEED_PRESETS_MS[self.speed_index]
                return
            if self.game_speed_up_btn.contains(pos):
                if self.speed_index < len(SPEED_PRESETS_MS) - 1:
                    self.speed_index = self.speed_index + 1
                    self.step_delay_ms = SPEED_PRESETS_MS[self.speed_index]
                return
            if self.game_restart_btn.contains(pos):
                self._start_match()
                return
            if self.game_menu_btn.contains(pos):
                self.current_screen = "MENU"
                return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.current_screen = "MENU"
                return
            if event.key == pygame.K_p:
                self.paused = not self.paused
                self.step_timer_ms = 0
                return
            if event.key == pygame.K_n:
                self.paused = True
                if not self.state.is_terminal():
                    if not self._is_human_player(self.state.current_player):
                        self._execute_ai_turn()
                return
            if event.key == pygame.K_r:
                self._start_match()
                return

            if not self.paused and not self.state.is_terminal():
                if self._is_human_player(self.state.current_player):
                    action = self._map_key_to_action(event.key)
                    if action is not None:
                        self._execute_human_action(action)

    def _update_game(self, dt_ms):
        if self.state is None or self.state.is_terminal():
            return

        if self.paused:
            return

        current_pid = self.state.current_player
        if self._is_human_player(current_pid):
            return

        self.step_timer_ms = self.step_timer_ms + dt_ms
        if self.step_timer_ms >= self.step_delay_ms:
            self.step_timer_ms = 0
            self._execute_ai_turn()

    def _draw_menu(self, mouse_pos):
        self.screen.fill(COLOR_BG)

        title = self.font_title.render("TANK BATTLE - ADVERSARIAL SEARCH", True, COLOR_TEXT)
        self.screen.blit(title, (60, 34))
        subtitle = self.font_body.render("Task 2A: Game Engine, PyGame GUI & External AI Plugin Loader", True, COLOR_TEXT_DIM)
        self.screen.blit(subtitle, (60, 74))

        map_heading = self.font_heading.render("1. Select Map (13x13)", True, COLOR_TEXT)
        self.screen.blit(map_heading, (60, 100))
        for btn in self.menu_map_buttons:
            btn.active = (btn.payload == self.selected_map)
            btn.draw(self.screen, self.font_body, mouse_pos)

        agent_heading = self.font_heading.render("2. Select Agents (P0 MAX vs P1 MIN)", True, COLOR_TEXT)
        self.screen.blit(agent_heading, (60, 188))

        panels = (
            (PLAYER_MAX, 60, "Player 0 (MAX - Blue)", COLOR_P0),
            (PLAYER_MIN, 590, "Player 1 (MIN - Red)", COLOR_P1),
        )
        for info in panels:
            pid = info[0]
            px = info[1]
            heading_text = info[2]
            accent_color = info[3]

            panel_rect = pygame.Rect(px, 218, 498, 286)
            pygame.draw.rect(self.screen, COLOR_PANEL, panel_rect, border_radius=8)
            pygame.draw.rect(self.screen, accent_color, panel_rect, 2, border_radius=8)

            header_surface = self.font_heading.render(heading_text, True, accent_color)
            self.screen.blit(header_surface, (px + 18, 230))

            cfg = self.slot_configs[pid]
            selected_line = "Selected: " + cfg.label
            selected_surface = self.font_small.render(selected_line, True, COLOR_TEXT_DIM)
            self.screen.blit(selected_surface, (px + 18, 476))

            for btn in self.menu_agent_buttons[pid]:
                opt = btn.payload
                is_active = False
                if opt[0] == "human" and cfg.mode == "human":
                    is_active = True
                elif opt[0] == "random" and cfg.mode == "random":
                    is_active = True
                elif opt[0] == "plugin" and cfg.mode == "plugin" and cfg.file_path == opt[2]:
                    is_active = True
                elif opt[0] == "browse" and cfg.mode == "plugin":
                    matches_task2b = False
                    for entry in self.task2b_agents:
                        if entry[1] == cfg.file_path:
                            matches_task2b = True
                    if not matches_task2b:
                        is_active = True

                btn.active = is_active
                btn.draw(self.screen, self.font_small, mouse_pos)

        speed_heading = self.font_heading.render("3. Turn Step Speed", True, COLOR_TEXT)
        self.screen.blit(speed_heading, (60, 518))
        for btn in self.menu_speed_buttons:
            btn.active = (btn.payload == self.speed_index)
            btn.draw(self.screen, self.font_small, mouse_pos)

        self.menu_start_btn.draw(self.screen, self.font_heading, mouse_pos)
        self.menu_quit_btn.draw(self.screen, self.font_heading, mouse_pos)

        if len(self.menu_error) > 0:
            err_surface = self.font_small.render(self.menu_error, True, COLOR_ERROR)
            self.screen.blit(err_surface, (60, 684))

        if self.modal_open:
            self._draw_plugin_modal(mouse_pos)

    def _draw_plugin_modal(self, mouse_pos):
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        overlay.set_alpha(190)
        overlay.fill(COLOR_MODAL_BACKDROP)
        self.screen.blit(overlay, (0, 0))

        modal_rect = pygame.Rect(190, 120, 760, 490)
        pygame.draw.rect(self.screen, COLOR_PANEL, modal_rect, border_radius=10)
        pygame.draw.rect(self.screen, COLOR_BTN_ACTIVE, modal_rect, 2, border_radius=10)

        target_name = "Player 0 (MAX)"
        if self.modal_target_player == PLAYER_MIN:
            target_name = "Player 1 (MIN)"
        title = self.font_heading.render("Load External AI Plugin (.py) for " + target_name, True, COLOR_TEXT)
        self.screen.blit(title, (220, 142))

        prompt = self.font_small.render("Type path to .py file (relative to source/task2 or full path) and press Enter:", True, COLOR_TEXT_DIM)
        self.screen.blit(prompt, (220, 178))

        input_rect = pygame.Rect(220, 204, 700, 38)
        pygame.draw.rect(self.screen, COLOR_BG, input_rect, border_radius=5)
        pygame.draw.rect(self.screen, COLOR_P0, input_rect, 1, border_radius=5)

        shown_text = self.modal_input_text
        if len(shown_text) > 68:
            shown_text = "..." + shown_text[-65:]
        text_surface = self.font_body.render(shown_text + "|", True, COLOR_TEXT)
        self.screen.blit(text_surface, (230, 214))

        quick_label = self.font_small.render("Or click a detected .py file in plugins/ or agents/:", True, COLOR_TEXT_DIM)
        self.screen.blit(quick_label, (220, 258))

        if len(self.modal_file_buttons) == 0:
            empty_label = self.font_small.render("No .py plugin files found in plugins/ or agents/.", True, COLOR_TEXT_DIM)
            self.screen.blit(empty_label, (220, 296))
        else:
            for btn in self.modal_file_buttons:
                btn.draw(self.screen, self.font_small, mouse_pos)

        if len(self.modal_error) > 0:
            err = self.font_small.render(self.modal_error, True, COLOR_ERROR)
            self.screen.blit(err, (220, 526))

        self.modal_load_btn.draw(self.screen, self.font_body, mouse_pos)
        self.modal_cancel_btn.draw(self.screen, self.font_body, mouse_pos)

    def _cell_rect(self, row, col):
        x = BOARD_ORIGIN_X + col * CELL_SIZE
        y = BOARD_ORIGIN_Y + row * CELL_SIZE
        return pygame.Rect(x, y, CELL_SIZE, CELL_SIZE)

    def _draw_board(self):
        board_w = self.state.cols * CELL_SIZE
        board_h = self.state.rows * CELL_SIZE
        frame_rect = pygame.Rect(BOARD_ORIGIN_X - 2, BOARD_ORIGIN_Y - 2, board_w + 4, board_h + 4)
        pygame.draw.rect(self.screen, COLOR_PANEL_BORDER, frame_rect, 2)

        for c in range(self.state.cols):
            lbl = self.font_small.render(str(c), True, COLOR_TEXT_DIM)
            cx = BOARD_ORIGIN_X + c * CELL_SIZE + CELL_SIZE // 2
            self.screen.blit(lbl, lbl.get_rect(center=(cx, BOARD_ORIGIN_Y - 14)))

        for r in range(self.state.rows):
            lbl = self.font_small.render(str(r), True, COLOR_TEXT_DIM)
            cy = BOARD_ORIGIN_Y + r * CELL_SIZE + CELL_SIZE // 2
            self.screen.blit(lbl, lbl.get_rect(center=(BOARD_ORIGIN_X - 18, cy)))

        for r in range(self.state.rows):
            for c in range(self.state.cols):
                rect = self._cell_rect(r, c)
                if (r + c) % 2 == 0:
                    tile_color = COLOR_TILE_A
                else:
                    tile_color = COLOR_TILE_B
                pygame.draw.rect(self.screen, tile_color, rect)
                pygame.draw.rect(self.screen, COLOR_GRID_LINE, rect, 1)

        for pos in self.state.walls:
            hp = self.state.walls[pos]
            if hp <= 0:
                continue
            rect = self._cell_rect(pos[0], pos[1])
            inner = rect.inflate(-4, -4)
            if hp >= 3:
                wall_color = COLOR_WALL_3
            elif hp == 2:
                wall_color = COLOR_WALL_2
            else:
                wall_color = COLOR_WALL_1
            pygame.draw.rect(self.screen, wall_color, inner, border_radius=4)
            pygame.draw.rect(self.screen, (55, 38, 25), inner, 1, border_radius=4)
            hp_txt = self.font_small.render(str(hp), True, COLOR_TEXT)
            self.screen.blit(hp_txt, hp_txt.get_rect(center=inner.center))

        for pid in (PLAYER_MAX, PLAYER_MIN):
            if pid not in self.state.bases:
                continue
            base = self.state.bases[pid]
            rect = self._cell_rect(base.row, base.col)
            inner = rect.inflate(-4, -4)
            if pid == PLAYER_MAX:
                fill_color = COLOR_P0_DARK
                border_color = COLOR_P0
            else:
                fill_color = COLOR_P1_DARK
                border_color = COLOR_P1

            if base.hp > 0:
                pygame.draw.rect(self.screen, fill_color, inner, border_radius=6)
                pygame.draw.rect(self.screen, border_color, inner, 2, border_radius=6)
                txt = self.font_small.render("B" + str(base.hp), True, COLOR_TEXT)
                self.screen.blit(txt, txt.get_rect(center=inner.center))
            else:
                pygame.draw.rect(self.screen, (45, 45, 50), inner, border_radius=6)
                pygame.draw.line(self.screen, COLOR_ERROR, inner.topleft, inner.bottomright, 2)
                pygame.draw.line(self.screen, COLOR_ERROR, inner.topright, inner.bottomleft, 2)

        for pid in (PLAYER_MAX, PLAYER_MIN):
            if pid not in self.state.tanks:
                continue
            tank = self.state.tanks[pid]
            rect = self._cell_rect(tank.row, tank.col)
            if tank.hp <= 0:
                inner = rect.inflate(-10, -10)
                pygame.draw.line(self.screen, COLOR_ERROR, inner.topleft, inner.bottomright, 2)
                pygame.draw.line(self.screen, COLOR_ERROR, inner.topright, inner.bottomleft, 2)
                continue

            if pid == PLAYER_MAX:
                body_color = COLOR_P0
                dark_color = COLOR_P0_DARK
            else:
                body_color = COLOR_P1
                dark_color = COLOR_P1_DARK

            body = rect.inflate(-10, -10)
            pygame.draw.rect(self.screen, body_color, body, border_radius=6)
            pygame.draw.rect(self.screen, dark_color, body, 2, border_radius=6)

            cx = rect.centerx
            cy = rect.centery
            barrel_len = 16
            if tank.direction == DIR_UP:
                end_pos = (cx, cy - barrel_len)
            elif tank.direction == DIR_DOWN:
                end_pos = (cx, cy + barrel_len)
            elif tank.direction == DIR_LEFT:
                end_pos = (cx - barrel_len, cy)
            else:
                end_pos = (cx + barrel_len, cy)

            pygame.draw.line(self.screen, COLOR_TEXT, (cx, cy), end_pos, 5)
            pygame.draw.circle(self.screen, dark_color, (cx, cy), 8)
            hp_txt = self.font_small.render(str(tank.hp), True, COLOR_TEXT)
            self.screen.blit(hp_txt, hp_txt.get_rect(center=(cx, cy)))

        for bullet in self.state.bullets:
            rect = self._cell_rect(bullet.row, bullet.col)
            cx = rect.centerx
            cy = rect.centery
            if bullet.owner_id == PLAYER_MAX:
                bullet_color = COLOR_P0_BULLET
            else:
                bullet_color = COLOR_P1_BULLET

            if bullet.direction == DIR_UP or bullet.direction == DIR_DOWN:
                b_rect = pygame.Rect(cx - 4, cy - 8, 8, 16)
            else:
                b_rect = pygame.Rect(cx - 8, cy - 4, 16, 8)
            pygame.draw.rect(self.screen, bullet_color, b_rect, border_radius=3)

    def _draw_hp_bar(self, x, y, width, height, current_hp, max_hp, fill_color):
        bg_rect = pygame.Rect(x, y, width, height)
        pygame.draw.rect(self.screen, COLOR_BG, bg_rect, border_radius=4)
        ratio = 0.0
        if max_hp > 0 and current_hp > 0:
            ratio = float(current_hp) / float(max_hp)
            if ratio > 1.0:
                ratio = 1.0
        fill_w = int(width * ratio)
        if fill_w > 0:
            fill_rect = pygame.Rect(x, y, fill_w, height)
            pygame.draw.rect(self.screen, fill_color, fill_rect, border_radius=4)
        pygame.draw.rect(self.screen, COLOR_PANEL_BORDER, bg_rect, 1, border_radius=4)

    def _draw_player_card(self, player_id, y_top):
        card_x = 682
        card_w = 434
        card_h = 204
        card_rect = pygame.Rect(card_x, y_top, card_w, card_h)
        pygame.draw.rect(self.screen, COLOR_PANEL, card_rect, border_radius=8)

        is_turn = (not self.state.is_terminal()) and (self.state.current_player == player_id)
        if player_id == PLAYER_MAX:
            accent = COLOR_P0
            role_title = "P0 (MAX)"
        else:
            accent = COLOR_P1
            role_title = "P1 (MIN)"

        border_width = 1
        border_color = COLOR_PANEL_BORDER
        if is_turn:
            border_width = 2
            border_color = accent
        pygame.draw.rect(self.screen, border_color, card_rect, border_width, border_radius=8)

        agent = self.agents[player_id]
        if agent is None:
            agent_name = "Human (Keyboard)"
        else:
            agent_name = str(getattr(agent, "name", agent.__class__.__name__))

        header = self.font_heading.render(role_title + " - " + agent_name, True, accent)
        self.screen.blit(header, (card_x + 14, y_top + 10))

        tank_hp = 0
        if player_id in self.state.tanks:
            tank_hp = self.state.tanks[player_id].hp
            if tank_hp < 0:
                tank_hp = 0
        base_hp = 0
        if player_id in self.state.bases:
            base_hp = self.state.bases[player_id].hp
            if base_hp < 0:
                base_hp = 0

        tank_lbl = self.font_small.render("Tank HP: " + str(tank_hp) + "/" + str(TANK_INITIAL_HP), True, COLOR_TEXT)
        self.screen.blit(tank_lbl, (card_x + 14, y_top + 44))
        self._draw_hp_bar(card_x + 132, y_top + 46, 284, 14, tank_hp, TANK_INITIAL_HP, accent)

        base_lbl = self.font_small.render("Base HP: " + str(base_hp) + "/" + str(BASE_INITIAL_HP), True, COLOR_TEXT)
        self.screen.blit(base_lbl, (card_x + 14, y_top + 70))
        self._draw_hp_bar(card_x + 132, y_top + 72, 284, 14, base_hp, BASE_INITIAL_HP, COLOR_SUCCESS)

        last_act = self.last_actions[player_id]
        stats = self.agent_stats[player_id]

        line_act = self.font_small.render("Last Action: " + str(last_act), True, COLOR_TEXT)
        line_exp = self.font_small.render("Explored States: " + str(stats["explored_states"]), True, COLOR_TEXT_DIM)
        line_dep = self.font_small.render("Max Depth Reached: " + str(stats["max_depth_reached"]), True, COLOR_TEXT_DIM)
        time_str = "{:.2f} ms".format(stats["last_execution_time_ms"])
        line_time = self.font_small.render("Last Execution Time: " + time_str, True, COLOR_TEXT_DIM)

        self.screen.blit(line_act, (card_x + 14, y_top + 102))
        self.screen.blit(line_exp, (card_x + 14, y_top + 128))
        self.screen.blit(line_dep, (card_x + 14, y_top + 150))
        self.screen.blit(line_time, (card_x + 14, y_top + 172))

    def _draw_sidebar(self):
        status_rect = pygame.Rect(682, 56, 434, 136)
        pygame.draw.rect(self.screen, COLOR_PANEL, status_rect, border_radius=8)
        pygame.draw.rect(self.screen, COLOR_PANEL_BORDER, status_rect, 1, border_radius=8)

        if self.state.is_terminal():
            winner = self.state.get_winner()
            if winner == PLAYER_MAX:
                status_text = "GAME OVER - WINNER: P0 (MAX)"
                status_color = COLOR_P0
            elif winner == PLAYER_MIN:
                status_text = "GAME OVER - WINNER: P1 (MIN)"
                status_color = COLOR_P1
            else:
                status_text = "GAME OVER - DRAW"
                status_color = COLOR_WARNING
        elif self.paused:
            status_text = "PAUSED"
            status_color = COLOR_WARNING
        elif self._is_human_player(self.state.current_player):
            if self.state.current_player == PLAYER_MAX:
                status_text = "WAITING FOR HUMAN (P0 MAX)"
                status_color = COLOR_P0
            else:
                status_text = "WAITING FOR HUMAN (P1 MIN)"
                status_color = COLOR_P1
        else:
            status_text = "RUNNING"
            status_color = COLOR_SUCCESS

        s_surface = self.font_heading.render(status_text, True, status_color)
        self.screen.blit(s_surface, (696, 68))

        turn_line = "Turn: " + str(self.state.turn_count) + " / " + str(self.state.max_turns)
        if self.state.current_player == PLAYER_MAX:
            turn_line = turn_line + "   |   Next: P0 (MAX)"
        else:
            turn_line = turn_line + "   |   Next: P1 (MIN)"
        t_surface = self.font_body.render(turn_line, True, COLOR_TEXT)
        self.screen.blit(t_surface, (696, 104))

        meta_line = "Map: " + str(self.selected_map) + "   |   Delay: " + str(self.step_delay_ms) + " ms"
        m_surface = self.font_small.render(meta_line, True, COLOR_TEXT_DIM)
        self.screen.blit(m_surface, (696, 134))

        bullet_line = "Active Bullets: " + str(len(self.state.bullets)) + "   |   Walls Left: " + str(len(self.state.walls))
        b_surface = self.font_small.render(bullet_line, True, COLOR_TEXT_DIM)
        self.screen.blit(b_surface, (696, 160))

        self._draw_player_card(PLAYER_MAX, 206)
        self._draw_player_card(PLAYER_MIN, 424)

        if len(self.notice_message) > 0:
            notice = self.font_small.render(self.notice_message, True, COLOR_WARNING)
            self.screen.blit(notice, (682, 646))

        keys_hint = self.font_small.render("Keys: WASD/Arrows Move | Space/F Fire | E/Enter Stay | P Pause | N Step", True, COLOR_TEXT_DIM)
        self.screen.blit(keys_hint, (682, 674))

    def _draw_game(self, mouse_pos):
        self.screen.fill(COLOR_BG)

        header = self.font_heading.render("TANK BATTLE ARENA", True, COLOR_TEXT)
        self.screen.blit(header, (44, 14))

        self._draw_board()
        self._draw_sidebar()

        if self.paused:
            self.game_play_pause_btn.label = "Play"
        else:
            self.game_play_pause_btn.label = "Pause"

        self.game_play_pause_btn.draw(self.screen, self.font_body, mouse_pos)
        self.game_step_btn.draw(self.screen, self.font_body, mouse_pos)
        self.game_speed_down_btn.draw(self.screen, self.font_body, mouse_pos)
        self.game_speed_up_btn.draw(self.screen, self.font_body, mouse_pos)
        self.game_restart_btn.draw(self.screen, self.font_body, mouse_pos)
        self.game_menu_btn.draw(self.screen, self.font_body, mouse_pos)

    def run(self):
        while self.running:
            dt_ms = self.clock.tick(DISPLAY_FPS)
            mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    break
                if self.current_screen == "MENU":
                    self._handle_menu_event(event)
                else:
                    self._handle_game_event(event)

            if self.current_screen == "GAME":
                self._update_game(dt_ms)
                self._draw_game(mouse_pos)
            else:
                self._draw_menu(mouse_pos)

            pygame.display.flip()

        pygame.quit()