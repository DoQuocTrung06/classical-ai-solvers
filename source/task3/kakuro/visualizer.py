from pathlib import Path

import pygame

from .board import ACROSS, BLOCK, CLUE, KakuroBoard
from .csp import KakuroCSP
from .solver import KakuroSolver, SolverConfig
from .trace import TraceRecorder

PRESETS = [
    ("Full: AC-3 + MAC + MRV/Degree + LCV", SolverConfig("ac3", "mrv-degree", "lcv")),
    ("Forward Checking + MRV + LCV", SolverConfig("fc", "mrv", "lcv", preprocess=False)),
    ("Forward Checking + MRV", SolverConfig("fc", "mrv", "natural", preprocess=False)),
    ("Plain backtracking (combo domains)", SolverConfig("none", "static", "natural")),
]

SPEEDS = [1, 2, 4, 8, 15, 30, 60, 120]

FONT_NAMES = "segoeui,helveticaneue,helvetica,arial,dejavusans"

BASE_WIDTH = 1240
BASE_HEIGHT = 720

COLORS = {
    "background": (236, 239, 244),
    "card": (255, 255, 255),
    "card_border": (218, 223, 232),
    "text": (28, 32, 42),
    "muted": (108, 116, 132),
    "grid": (70, 75, 88),
    "block": (50, 54, 64),
    "clue": (88, 97, 120),
    "clue_text": (255, 255, 255),
    "white": (255, 255, 255),
    "domain": (52, 60, 80),
    "single": (40, 100, 210),
    "current": (255, 213, 79),
    "current_border": (224, 140, 0),
    "assigned": (219, 240, 221),
    "assigned_text": (24, 92, 52),
    "pruned": (255, 224, 192),
    "focus": (229, 238, 255),
    "run_border": (60, 116, 225),
    "wipeout": (241, 112, 112),
    "backtrack": (247, 189, 206),
    "removed": (214, 43, 43),
    "solved": (196, 234, 198),
    "button": (54, 88, 160),
    "button_hover": (76, 114, 196),
    "button_active": (36, 140, 96),
    "track": (225, 230, 239),
    "progress": (60, 116, 225),
    "tooltip": (30, 34, 44),
}

KINDS = {
    "init": ("INIT", (130, 138, 152)),
    "propagate": ("PROPAGATE", (230, 130, 30)),
    "select": ("SELECT", (205, 150, 0)),
    "assign": ("ASSIGN", (60, 116, 225)),
    "wipeout": ("DEAD END", (214, 60, 60)),
    "backtrack": ("BACKTRACK", (196, 70, 120)),
    "solved": ("SOLVED", (36, 140, 96)),
    "failed": ("FAILED", (214, 60, 60)),
}

LEGEND = [
    ("current", "Variable being tried"),
    ("pruned", "Domain reduced this step"),
    ("focus", "Cells in the active run(s)"),
    ("assigned", "Assigned variable"),
    ("wipeout", "Dead end: empty domain"),
    ("backtrack", "Value undone (backtrack)"),
]


class Button:
    def __init__(self, rect, label, action):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action
        self.active = False

    def draw(self, surface, font, mouse):
        if self.active:
            color = COLORS["button_active"]
        elif self.rect.collidepoint(mouse):
            color = COLORS["button_hover"]
        else:
            color = COLORS["button"]
        pygame.draw.rect(surface, color, self.rect, border_radius=8)
        text = font.render(self.label, True, (255, 255, 255))
        surface.blit(text, text.get_rect(center=self.rect.center))


class KakuroVisualizer:
    def __init__(self, puzzle_paths, preset=0, max_frames=60000):
        pygame.init()
        pygame.display.set_caption("Kakuro CSP Visualizer")
        self.scale = self._fit_scale()
        self.width = self.px(BASE_WIDTH)
        self.height = self.px(BASE_HEIGHT)
        self.screen = pygame.display.set_mode((self.width, self.height))
        self.clock = pygame.time.Clock()

        self.margin = self.px(24)
        self.board_size = self.height - 2 * self.margin
        self.panel = pygame.Rect(self.margin * 2 + self.board_size, self.margin,
                                 self.width - self.board_size - 3 * self.margin, self.board_size)
        self.fonts = {
            "title": self._font(26, bold=True),
            "subtitle": self._font(15),
            "body": self._font(16),
            "body_bold": self._font(16, bold=True),
            "small": self._font(13),
            "small_bold": self._font(13, bold=True),
            "tile": self._font(24, bold=True),
            "button": self._font(15, bold=True),
        }

        self.puzzle_paths = [Path(p) for p in puzzle_paths]
        self.puzzle_index = 0
        self.preset_index = preset
        self.max_frames = max_frames
        self.speed_index = 3
        self.progress_rect = pygame.Rect(0, 0, 0, 0)
        self.buttons = self._make_buttons()
        self.load()

    def px(self, value):
        return int(round(value * self.scale))

    @staticmethod
    def _fit_scale():
        try:
            sizes = pygame.display.get_desktop_sizes()
        except (AttributeError, pygame.error):
            sizes = []
        if not sizes:
            return 1.0
        width, height = sizes[0]
        return max(0.6, min(1.25, (width - 40) / BASE_WIDTH, (height - 110) / BASE_HEIGHT))

    def _font(self, size, bold=False):
        return pygame.font.SysFont(FONT_NAMES, self.px(size), bold=bold)

    def load(self):
        self.board = KakuroBoard.from_file(self.puzzle_paths[self.puzzle_index])
        self.csp = KakuroCSP(self.board)
        self.config = PRESETS[self.preset_index][1]
        self.recorder = TraceRecorder(self.max_frames)
        self.solver = KakuroSolver(self.csp, self.config, listener=self.recorder)
        self.solver.solve()
        self.frames = self.recorder.frames
        self.index = 0
        self.playing = False
        self.accumulator = 0.0

        rows, cols = self.board.rows, self.board.cols
        self.cell = min(self.board_size // rows, self.board_size // cols)
        self.origin = (
            self.margin + (self.board_size - self.cell * cols) // 2,
            self.margin + (self.board_size - self.cell * rows) // 2,
        )
        size = self.cell
        self.fonts["digit"] = pygame.font.SysFont(FONT_NAMES, int(size * 0.58), bold=True)
        self.fonts["mini"] = pygame.font.SysFont(FONT_NAMES, max(11, int(size * 0.22)), bold=True)
        self.fonts["clue"] = pygame.font.SysFont(FONT_NAMES, max(12, int(size * 0.25)), bold=True)

    def _make_buttons(self):
        x0 = self.panel.x + self.px(16)
        width = self.panel.width - self.px(32)
        gap = self.px(8)
        w = (width - 3 * gap) // 4
        h = self.px(36)
        y0 = self.panel.bottom - self.px(16) - 2 * h - gap - self.px(22)
        layout = [
            [("<< Back", self.step_back), ("Step >>", self.step_forward),
             ("Play", self.toggle_play), ("End", self.go_end)],
            [("Slower", self.slower), ("Faster", self.faster),
             ("Mode", self.next_preset), ("Puzzle", self.next_puzzle)],
        ]
        buttons = []
        for row, items in enumerate(layout):
            for col, (label, action) in enumerate(items):
                rect = (x0 + col * (w + gap), y0 + row * (h + gap), w, h)
                buttons.append(Button(rect, label, action))
        self.play_button = buttons[2]
        return buttons

    def step_forward(self):
        self.index = min(self.index + 1, len(self.frames) - 1)

    def step_back(self):
        self.playing = False
        self.index = max(self.index - 1, 0)

    def toggle_play(self):
        if self.index >= len(self.frames) - 1:
            self.index = 0
        self.playing = not self.playing

    def go_end(self):
        self.playing = False
        self.index = len(self.frames) - 1

    def reset(self):
        self.playing = False
        self.index = 0

    def slower(self):
        self.speed_index = max(0, self.speed_index - 1)

    def faster(self):
        self.speed_index = min(len(SPEEDS) - 1, self.speed_index + 1)

    def next_preset(self):
        self.preset_index = (self.preset_index + 1) % len(PRESETS)
        self.load()

    def next_puzzle(self):
        self.puzzle_index = (self.puzzle_index + 1) % len(self.puzzle_paths)
        self.load()

    def seek(self, x):
        bar = self.progress_rect
        if bar.width <= 0:
            return
        ratio = min(1.0, max(0.0, (x - bar.x) / bar.width))
        self.playing = False
        self.index = round(ratio * (len(self.frames) - 1))

    def run(self):
        keys = {
            pygame.K_RIGHT: self.step_forward,
            pygame.K_LEFT: self.step_back,
            pygame.K_SPACE: self.toggle_play,
            pygame.K_UP: self.faster,
            pygame.K_DOWN: self.slower,
            pygame.K_r: self.reset,
            pygame.K_e: self.go_end,
            pygame.K_m: self.next_preset,
            pygame.K_p: self.next_puzzle,
        }
        dragging = False
        running = True
        while running:
            dt = self.clock.tick(60) / 1000
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key in keys:
                        keys[event.key]()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.progress_rect.inflate(0, self.px(12)).collidepoint(event.pos):
                        dragging = True
                        self.seek(event.pos[0])
                    for button in self.buttons:
                        if button.rect.collidepoint(event.pos):
                            button.action()
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    dragging = False
                elif event.type == pygame.MOUSEMOTION and dragging:
                    self.seek(event.pos[0])

            if self.playing:
                self.accumulator += dt * SPEEDS[self.speed_index]
                while self.accumulator >= 1:
                    self.accumulator -= 1
                    self.step_forward()
                if self.index >= len(self.frames) - 1:
                    self.playing = False
                    self.accumulator = 0.0

            self.draw()
            pygame.display.flip()
        pygame.quit()

    def draw(self, mouse=None):
        mouse = mouse if mouse is not None else pygame.mouse.get_pos()
        self.screen.fill(COLORS["background"])
        frame = self.frames[self.index]
        self._draw_board(frame)
        self._draw_panel(frame, mouse)
        self._draw_tooltip(frame, mouse)


    def _cell_rect(self, r, c):
        x0, y0 = self.origin
        return pygame.Rect(x0 + c * self.cell, y0 + r * self.cell, self.cell, self.cell)

    def _active_runs(self, frame):
        if frame.runs:
            return [self.board.runs[i] for i in frame.runs]
        if frame.cell is not None and frame.kind in ("select", "assign", "wipeout"):
            return self.csp.runs_of[frame.cell]
        return []

    def _cell_color(self, pos, frame, focus):
        if frame.kind == "solved":
            return COLORS["solved"]
        if pos == frame.cell:
            if frame.kind == "wipeout":
                return COLORS["wipeout"]
            if frame.kind == "backtrack":
                return COLORS["backtrack"]
            return COLORS["current"]
        if pos not in frame.assignment and not frame.domains.get(pos):
            return COLORS["wipeout"]
        if pos in frame.removed:
            return COLORS["pruned"]
        if pos in frame.assignment:
            return COLORS["assigned"]
        if pos in focus:
            return COLORS["focus"]
        return COLORS["white"]

    def _draw_board(self, frame):
        runs = self._active_runs(frame)
        focus = {cell for run in runs for cell in run.cells}

        for (r, c), kind in self.board.kinds.items():
            rect = self._cell_rect(r, c)
            if kind == BLOCK:
                pygame.draw.rect(self.screen, COLORS["block"], rect)
            elif kind == CLUE:
                self._draw_clue(rect, self.board.clues[(r, c)])
            else:
                pygame.draw.rect(self.screen, self._cell_color((r, c), frame, focus), rect)
                self._draw_white(rect, (r, c), frame)
            pygame.draw.rect(self.screen, COLORS["grid"], rect, 1)

        thick = max(3, self.cell // 18)
        for run in runs if len(runs) <= 3 else []:
            first = self._cell_rect(*run.cells[0])
            last = self._cell_rect(*run.cells[-1])
            pygame.draw.rect(self.screen, COLORS["run_border"], first.union(last), thick,
                             border_radius=4)

        if frame.cell is not None and frame.kind != "solved":
            pygame.draw.rect(self.screen, COLORS["current_border"],
                             self._cell_rect(*frame.cell).inflate(-2, -2), thick + 1,
                             border_radius=4)

        x0, y0 = self.origin
        outline = pygame.Rect(x0, y0, self.cell * self.board.cols, self.cell * self.board.rows)
        pygame.draw.rect(self.screen, COLORS["grid"], outline, 3)

    def _draw_clue(self, rect, clue):
        down, across = clue
        pygame.draw.rect(self.screen, COLORS["clue"], rect)
        pygame.draw.line(self.screen, (170, 178, 198), rect.topleft, rect.bottomright, 2)
        font = self.fonts["clue"]
        pad = max(3, self.cell // 12)
        if across is not None:
            text = font.render(str(across), True, COLORS["clue_text"])
            self.screen.blit(text, text.get_rect(topright=(rect.right - pad, rect.top + pad // 2)))
        if down is not None:
            text = font.render(str(down), True, COLORS["clue_text"])
            self.screen.blit(text, text.get_rect(bottomleft=(rect.left + pad, rect.bottom - pad // 2)))

    def _draw_white(self, rect, pos, frame):
        if pos in frame.assignment:
            if frame.kind == "wipeout" and pos == frame.cell:
                color = COLORS["removed"]
            elif pos == frame.cell:
                color = COLORS["text"]
            else:
                color = COLORS["assigned_text"]
            text = self.fonts["digit"].render(str(frame.assignment[pos]), True, color)
            self.screen.blit(text, text.get_rect(center=rect.center))
            return

        domain = frame.domains.get(pos, frozenset())
        removed = frame.removed.get(pos, set())
        if not domain:
            inset = rect.inflate(-int(self.cell * 0.4), -int(self.cell * 0.4))
            pygame.draw.line(self.screen, COLORS["removed"], inset.topleft, inset.bottomright, 4)
            pygame.draw.line(self.screen, COLORS["removed"], inset.topright, inset.bottomleft, 4)

        third = (self.cell - 4) / 3
        font = self.fonts["mini"]
        base = COLORS["single"] if len(domain) == 1 else COLORS["domain"]
        for digit in range(1, 10):
            if digit not in domain and digit not in removed:
                continue
            row, col = divmod(digit - 1, 3)
            center = (rect.left + 2 + third * (col + 0.5), rect.top + 2 + third * (row + 0.5))
            color = COLORS["removed"] if digit in removed else base
            text = font.render(str(digit), True, color)
            text_rect = text.get_rect(center=center)
            self.screen.blit(text, text_rect)
            if digit in removed:
                pygame.draw.line(self.screen, COLORS["removed"],
                                 (text_rect.left - 2, text_rect.centery),
                                 (text_rect.right + 2, text_rect.centery), 2)


    def _text(self, text, pos, font="body", color=None, anchor="topleft"):
        surface = self.fonts[font].render(text, True, color or COLORS["text"])
        rect = surface.get_rect(**{anchor: pos})
        self.screen.blit(surface, rect)
        return rect

    def _fit(self, text, font, width):
        font = self.fonts[font]
        if font.size(text)[0] <= width:
            return text
        while text and font.size(text + "...")[0] > width:
            text = text[:-1]
        return text + "..."

    def _card(self, rect):
        pygame.draw.rect(self.screen, COLORS["card"], rect, border_radius=10)
        pygame.draw.rect(self.screen, COLORS["card_border"], rect, 1, border_radius=10)

    def _badge(self, kind, pos, font="small_bold"):
        label, color = KINDS.get(kind, (kind.upper(), COLORS["muted"]))
        text = self.fonts[font].render(label, True, (255, 255, 255))
        rect = text.get_rect(topleft=pos).inflate(self.px(14), self.px(6))
        rect.topleft = pos
        pygame.draw.rect(self.screen, color, rect, border_radius=rect.height // 2)
        self.screen.blit(text, text.get_rect(center=rect.center))
        return rect

    def _draw_panel(self, frame, mouse):
        panel = self.panel
        pad = self.px(16)
        x = panel.x + pad
        inner = panel.width - 2 * pad
        gap = self.px(10)

        y = panel.y
        y = self._text("Kakuro CSP Visualizer", (x, y), "title").bottom + self.px(2)
        info = (f"{self.board.name}  |  {self.board.rows}x{self.board.cols}  |  "
                f"{len(self.csp.variables)} variables  |  {len(self.csp.constraints)} runs")
        y = self._text(info, (x, y), "subtitle", COLORS["muted"]).bottom + self.px(2)
        mode = f"Mode {self.preset_index + 1}/{len(PRESETS)}: {PRESETS[self.preset_index][0]}"
        y = self._text(mode, (x, y), "subtitle", COLORS["muted"]).bottom + gap

        card = pygame.Rect(panel.x, y, panel.width, self.px(112))
        self._card(card)
        cy = card.y + self.px(12)
        badge = self._badge(frame.kind, (x, cy))
        state = "Playing" if self.playing else "Paused"
        self._text(f"depth {frame.depth}   |   {state}   |   {SPEEDS[self.speed_index]} steps/s",
                   (badge.right + self.px(10), badge.centery), "small", COLORS["muted"], "midleft")
        cy = badge.bottom + self.px(8)
        self._text(self._fit(frame.message, "body_bold", inner), (x, cy), "body_bold")
        cy += self.px(30)
        self.progress_rect = pygame.Rect(x, cy, inner - self.px(110), self.px(10))
        pygame.draw.rect(self.screen, COLORS["track"], self.progress_rect, border_radius=5)
        done = self.progress_rect.copy()
        done.width = max(done.height, int(done.width * (self.index + 1) / len(self.frames)))
        pygame.draw.rect(self.screen, COLORS["progress"], done, border_radius=5)
        self._text(f"{self.index + 1} / {len(self.frames)}", (card.right - pad, self.progress_rect.centery),
                   "small_bold", COLORS["text"], "midright")
        y = card.bottom + gap

        stats = self.solver.stats
        tiles = [
            ("Assignments", frame.nodes),
            ("Backtracks", frame.backtracks),
            ("Values pruned", frame.pruned),
            ("Total time", f"{stats.time_ms:.1f} ms"),
        ]
        tile_w = (panel.width - 3 * self.px(8)) // 4
        tile_h = self.px(62)
        for i, (label, value) in enumerate(tiles):
            rect = pygame.Rect(panel.x + i * (tile_w + self.px(8)), y, tile_w, tile_h)
            self._card(rect)
            self._text(str(value), (rect.centerx, rect.y + self.px(8)), "tile", COLORS["text"], "midtop")
            self._text(label, (rect.centerx, rect.bottom - self.px(8)), "small", COLORS["muted"],
                       "midbottom")
        y += tile_h + gap

        legend_rows = (len(LEGEND) + 1) // 2
        line = self.px(22)
        buttons_top = self.buttons[0].rect.y
        legend_top = buttons_top - self.px(12) - legend_rows * line
        log = pygame.Rect(panel.x, y, panel.width, legend_top - gap - y)
        self._card(log)
        ly = log.y + self.px(10)
        self._text("Search log", (x, ly), "small_bold", COLORS["muted"])
        ly += self.px(24)
        capacity = max(1, (log.bottom - ly - self.px(6)) // line)
        start = max(0, self.index - capacity + 1)
        for past in self.frames[start:self.index + 1]:
            label, color = KINDS.get(past.kind, (past.kind.upper(), COLORS["muted"]))
            current = past is frame
            dot = pygame.Rect(x, ly + self.px(5), self.px(8), self.px(8))
            pygame.draw.rect(self.screen, color, dot, border_radius=4)
            tag = self._text(label, (x + self.px(14), ly), "small_bold", color)
            message = self._fit(past.message, "small", inner - self.px(110))
            self._text(message, (x + self.px(110), ly), "small_bold" if current else "small",
                       COLORS["text"] if current else COLORS["muted"])
            if current:
                pygame.draw.line(self.screen, COLORS["progress"], (panel.x + 4, ly),
                                 (panel.x + 4, tag.bottom), 3)
            ly += line

        col_w = inner // 2
        for i, (key, label) in enumerate(LEGEND):
            lx = x + (i % 2) * col_w
            ly = legend_top + (i // 2) * line
            swatch = pygame.Rect(lx, ly + self.px(3), self.px(14), self.px(14))
            pygame.draw.rect(self.screen, COLORS[key], swatch, border_radius=3)
            pygame.draw.rect(self.screen, COLORS["grid"], swatch, 1, border_radius=3)
            self._text(label, (lx + self.px(20), ly), "small")

        self.play_button.label = "Pause" if self.playing else "Play"
        self.play_button.active = self.playing
        for button in self.buttons:
            button.draw(self.screen, self.fonts["button"], mouse)
        hint = "Keys: Left/Right step | Space play | Up/Down speed | R restart | E end | M mode | P puzzle"
        self._text(self._fit(hint, "small", panel.width), (panel.centerx, panel.bottom),
                   "small", COLORS["muted"], "midbottom")

    def _draw_tooltip(self, frame, mouse):
        x0, y0 = self.origin
        c = (mouse[0] - x0) // self.cell if self.cell else -1
        r = (mouse[1] - y0) // self.cell if self.cell else -1
        if not self.board.is_white(r, c):
            return
        pos = (r, c)
        lines = [f"Cell ({r}, {c})"]
        if pos in frame.assignment:
            lines.append(f"Value: {frame.assignment[pos]}")
        else:
            domain = sorted(frame.domains.get(pos, ()))
            lines.append(f"Domain: {{{', '.join(map(str, domain))}}}" if domain else "Domain: empty")
        for run in self.csp.runs_of[pos]:
            name = "Across" if run.direction == ACROSS else "Down"
            lines.append(f"{name}: sum {run.total} over {len(run)} cells")

        font = self.fonts["small"]
        width = max(font.size(text)[0] for text in lines) + self.px(20)
        height = len(lines) * self.px(19) + self.px(12)
        box = pygame.Rect(mouse[0] + 16, mouse[1] + 16, width, height)
        box.right = min(box.right, self.width - 4)
        box.bottom = min(box.bottom, self.height - 4)
        pygame.draw.rect(self.screen, COLORS["tooltip"], box, border_radius=8)
        ty = box.y + self.px(6)
        for i, text in enumerate(lines):
            surface = (self.fonts["small_bold"] if i == 0 else font).render(text, True, (255, 255, 255))
            self.screen.blit(surface, (box.x + self.px(10), ty))
            ty += self.px(19)


def launch(puzzle_paths, preset=0):
    KakuroVisualizer(puzzle_paths, preset).run()
