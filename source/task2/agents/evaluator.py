import heapq

from engine.constants import (
    ACTION_FIRE,
    ACTION_STAY,
    ACTION_TO_DIRECTION,
    BULLET_SPEED,
    DIRECTION_DELTAS,
    DIR_DOWN,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_UP,
    PLAYER_MAX,
    PLAYER_MIN,
)


class TankEvaluator:
    def __init__(
        self,
        w_base=250.0,
        w_tank=180.0,
        w_align=45.0,
        w_dist=15.0,
        w_bullet=90.0,
        w_shield=20.0,
    ):
        self.w_base = w_base
        self.w_tank = w_tank
        self.w_align = w_align
        self.w_dist = w_dist
        self.w_bullet = w_bullet
        self.w_shield = w_shield
        self._dist_from_base = None
        self._dist_from_tank = None

    def prepare(self, game_state):
        self._dist_from_base = {}
        self._dist_from_tank = {}

        for pid in (PLAYER_MAX, PLAYER_MIN):
            if pid in game_state.bases:
                base = game_state.bases[pid]
                self._dist_from_base[pid] = self._compute_distance_grid(
                    game_state, base.row, base.col
                )
            if pid in game_state.tanks:
                tank = game_state.tanks[pid]
                self._dist_from_tank[pid] = self._compute_distance_grid(
                    game_state, tank.row, tank.col
                )

    def _compute_distance_grid(self, game_state, target_row, target_col):
        rows = game_state.rows
        cols = game_state.cols
        inf = 10000
        grid = [[inf for _ in range(cols)] for _ in range(rows)]
        grid[target_row][target_col] = 0
        heap = [(0, target_row, target_col)]

        while len(heap) > 0:
            cost, r, c = heapq.heappop(heap)
            if cost > grid[r][c]:
                continue
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr = r + dr
                nc = c + dc
                if not game_state.is_in_bounds(nr, nc):
                    continue
                wall_hp = game_state.walls.get((nr, nc), 0)
                if wall_hp > 0:
                    step_cost = wall_hp * 4 + 4
                else:
                    step_cost = 1
                new_cost = cost + step_cost
                if new_cost < grid[nr][nc]:
                    grid[nr][nc] = new_cost
                    heapq.heappush(heap, (new_cost, nr, nc))

        return grid

    def _lookup_path_dist(self, grid_dict, target_pid, row, col, fallback_row, fallback_col):
        if grid_dict is not None and target_pid in grid_dict:
            return float(grid_dict[target_pid][row][col])
        return float(abs(row - fallback_row) + abs(col - fallback_col))

    def evaluate(self, game_state, player_id):
        if self._dist_from_base is None:
            self.prepare(game_state)

        opponent_id = 1 - player_id
        my_tank = game_state.tanks[player_id]
        opp_tank = game_state.tanks[opponent_id]
        my_base = game_state.bases[player_id]
        opp_base = game_state.bases[opponent_id]

        base_diff = my_base.hp - opp_base.hp
        tank_diff = my_tank.hp - opp_tank.hp
        shield_diff = self._shield_hp(game_state, my_base) - self._shield_hp(
            game_state, opp_base
        )

        my_align = self._alignment_score(game_state, my_tank, opp_tank, opp_base)
        opp_align = self._alignment_score(game_state, opp_tank, my_tank, my_base)
        align_diff = my_align - opp_align

        dist_score = self._distance_score(
            player_id, opponent_id, my_tank, opp_tank, my_base, opp_base
        )
        bullet_score = self._bullet_threat_score(game_state, player_id, opponent_id)

        score = (
            self.w_base * base_diff
            + self.w_tank * tank_diff
            + self.w_shield * shield_diff
            + self.w_align * align_diff
            + self.w_dist * dist_score
            + self.w_bullet * bullet_score
        )
        if score > 9000.0:
            return 9000.0
        if score < -9000.0:
            return -9000.0
        return score

    def _shield_hp(self, game_state, base):
        total = 0
        for dr in range(-2, 3):
            for dc in range(-2, 3):
                if abs(dr) + abs(dc) > 2:
                    continue
                total = total + game_state.walls.get((base.row + dr, base.col + dc), 0)
        return total

    def _alignment_score(self, game_state, shooter, target_tank, target_base):
        tank_line = self._check_line(
            game_state, shooter, target_tank.row, target_tank.col
        )
        base_line = self._check_line(
            game_state, shooter, target_base.row, target_base.col
        )
        return tank_line + 1.2 * base_line

    def _check_line(self, game_state, shooter, target_row, target_col):
        if shooter.row != target_row and shooter.col != target_col:
            return 0.0

        walls_between = 0
        if shooter.row == target_row:
            if target_col > shooter.col:
                needed_dir = DIR_RIGHT
                step = 1
            else:
                needed_dir = DIR_LEFT
                step = -1
            for c in range(shooter.col + step, target_col, step):
                if game_state.walls.get((shooter.row, c), 0) > 0:
                    walls_between = walls_between + 1
        else:
            if target_row > shooter.row:
                needed_dir = DIR_DOWN
                step = 1
            else:
                needed_dir = DIR_UP
                step = -1
            for r in range(shooter.row + step, target_row, step):
                if game_state.walls.get((r, shooter.col), 0) > 0:
                    walls_between = walls_between + 1

        facing = shooter.direction == needed_dir
        if walls_between == 0:
            if facing:
                return 1.2
            return 0.55
        if walls_between == 1:
            if facing:
                return 0.55
            return 0.2
        return 0.0

    def _distance_score(
        self, player_id, opponent_id, my_tank, opp_tank, my_base, opp_base
    ):
        my_to_opp_base = self._lookup_path_dist(
            self._dist_from_base, opponent_id, my_tank.row, my_tank.col, opp_base.row, opp_base.col
        )
        opp_to_my_base = self._lookup_path_dist(
            self._dist_from_base, player_id, opp_tank.row, opp_tank.col, my_base.row, my_base.col
        )

        my_to_opp_tank = self._lookup_path_dist(
            self._dist_from_tank, opponent_id, my_tank.row, my_tank.col, opp_tank.row, opp_tank.col
        )
        opp_to_my_tank = self._lookup_path_dist(
            self._dist_from_tank, player_id, opp_tank.row, opp_tank.col, my_tank.row, my_tank.col
        )

        my_progress = 0.7 * my_to_opp_base + 0.3 * my_to_opp_tank
        opp_progress = 0.7 * opp_to_my_base + 0.3 * opp_to_my_tank
        return opp_progress - my_progress

    def _bullet_threat_score(self, game_state, player_id, opponent_id):
        my_tank = game_state.tanks[player_id]
        opp_tank = game_state.tanks[opponent_id]
        my_base = game_state.bases[player_id]
        opp_base = game_state.bases[opponent_id]

        score = 0.0
        max_steps = BULLET_SPEED * 2
        for bullet in game_state.bullets:
            dr, dc = DIRECTION_DELTAS[bullet.direction]
            r = bullet.row
            c = bullet.col
            for step in range(1, max_steps + 1):
                r = r + dr
                c = c + dc
                if not game_state.is_in_bounds(r, c):
                    break
                if game_state.walls.get((r, c), 0) > 0:
                    if step <= BULLET_SPEED:
                        dist_opp_b = abs(r - opp_base.row) + abs(c - opp_base.col)
                        dist_my_b = abs(r - my_base.row) + abs(c - my_base.col)
                        if dist_opp_b <= 2:
                            score = score + 0.25
                        elif dist_my_b <= 2:
                            score = score - 0.25
                    break

                factor = 1.0 if step <= BULLET_SPEED else 0.45
                if r == my_tank.row and c == my_tank.col:
                    score = score - 1.2 * factor
                    break
                if r == my_base.row and c == my_base.col:
                    score = score - 1.5 * factor
                    break
                if r == opp_tank.row and c == opp_tank.col:
                    score = score + 1.2 * factor
                    break
                if r == opp_base.row and c == opp_base.col:
                    score = score + 1.5 * factor
                    break
        return score

    def _danger_cells(self, game_state, opponent_id):
        cells = set()
        for bullet in game_state.bullets:
            if bullet.owner_id != opponent_id:
                continue
            dr, dc = DIRECTION_DELTAS[bullet.direction]
            r = bullet.row
            c = bullet.col
            for _ in range(BULLET_SPEED):
                r = r + dr
                c = c + dc
                if not game_state.is_in_bounds(r, c):
                    break
                if game_state.walls.get((r, c), 0) > 0:
                    break
                cells.add((r, c))
        return cells

    def order_actions(self, game_state, player_id, actions):
        opponent_id = 1 - player_id
        tank = game_state.tanks[player_id]
        opp_tank = game_state.tanks[opponent_id]
        my_base = game_state.bases[player_id]
        opp_base = game_state.bases[opponent_id]
        danger = self._danger_cells(game_state, opponent_id)
        in_danger = (tank.row, tank.col) in danger

        current_dist = self._lookup_path_dist(
            self._dist_from_base, opponent_id, tank.row, tank.col, opp_base.row, opp_base.col
        )

        def action_priority(action):
            if action == ACTION_FIRE:
                align = self._alignment_score(game_state, tank, opp_tank, opp_base)
                if align >= 1.0:
                    return 100
                dr, dc = DIRECTION_DELTAS[tank.direction]
                front = (tank.row + dr, tank.col + dc)
                if game_state.walls.get(front, 0) > 0:
                    if abs(front[0] - opp_base.row) + abs(front[1] - opp_base.col) <= 2:
                        return 95
                    return 45
                return 30

            if action == ACTION_STAY:
                if in_danger:
                    return 0
                return 5

            move_dir = ACTION_TO_DIRECTION[action]
            dr, dc = DIRECTION_DELTAS[move_dir]
            nr = tank.row + dr
            nc = tank.col + dc
            blocked = (
                not game_state.is_in_bounds(nr, nc)
                or game_state.walls.get((nr, nc), 0) > 0
                or (nr == opp_tank.row and nc == opp_tank.col)
                or (nr == opp_base.row and nc == opp_base.col)
                or (nr == my_base.row and nc == my_base.col)
            )

            if not blocked:
                if in_danger and (nr, nc) not in danger:
                    return 90
                if (nr, nc) in danger:
                    return 2
                new_dist = self._lookup_path_dist(
                    self._dist_from_base, opponent_id, nr, nc, opp_base.row, opp_base.col
                )
                if new_dist < current_dist:
                    return 75
                return 35

            return 20

        return sorted(actions, key=action_priority, reverse=True)