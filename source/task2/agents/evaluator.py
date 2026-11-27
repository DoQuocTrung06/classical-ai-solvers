import heapq

from engine.constants import (
    ACTION_FIRE,
    ACTION_STAY,
    ACTION_TO_DIRECTION,
    BASE_INITIAL_HP,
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
        w_base=240.0,
        w_tank=260.0,
        w_align=65.0,
        w_dist=10.0,
        w_bullet=140.0,
        w_shield=24.0,
        w_engage=5.0,
    ):
        self.w_base = w_base
        self.w_tank = w_tank
        self.w_align = w_align
        self.w_dist = w_dist
        self.w_bullet = w_bullet
        self.w_shield = w_shield
        self.w_engage = w_engage
        self._dist_from_base = None

    def prepare(self, game_state):
        self._dist_from_base = {}
        for pid in (PLAYER_MAX, PLAYER_MIN):
            if pid in game_state.bases:
                base = game_state.bases[pid]
                self._dist_from_base[pid] = self._compute_distance_grid(
                    game_state, base.row, base.col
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
                    step_cost = wall_hp * 3 + 2
                else:
                    step_cost = 1
                new_cost = cost + step_cost
                if new_cost < grid[nr][nc]:
                    grid[nr][nc] = new_cost
                    heapq.heappush(heap, (new_cost, nr, nc))

        return grid

    def _lookup_base_dist(self, base_pid, row, col, fallback_row, fallback_col):
        if self._dist_from_base is not None and base_pid in self._dist_from_base:
            return float(self._dist_from_base[base_pid][row][col])
        return float(abs(row - fallback_row) + abs(col - fallback_col))

    def get_base_distance(self, base_pid, row, col, fallback_row, fallback_col):
        return self._lookup_base_dist(base_pid, row, col, fallback_row, fallback_col)

    def evaluate(self, game_state, player_id):
        if self._dist_from_base is None:
            self.prepare(game_state)

        opponent_id = 1 - player_id
        my_score = self._side_score(game_state, player_id)
        opp_score = self._side_score(game_state, opponent_id)

        my_tank = game_state.tanks[player_id]
        opp_tank = game_state.tanks[opponent_id]
        tank_dist = abs(my_tank.row - opp_tank.row) + abs(my_tank.col - opp_tank.col)
        clamped_dist = tank_dist if tank_dist >= 2 else 2

        closeness = 14.0 - float(clamped_dist)
        if closeness < 0.0:
            closeness = 0.0
        engage_bonus = self.w_engage * closeness

        score = my_score - opp_score + engage_bonus

        if score > 9000.0:
            return 9000.0
        if score < -9000.0:
            return -9000.0
        return score

    def _raid_severity(self, game_state, pid, shield_hp):
        opp_id = 1 - pid
        opp_tank = game_state.tanks[opp_id]
        my_base = game_state.bases[pid]

        opp_to_my_base = abs(opp_tank.row - my_base.row) + abs(opp_tank.col - my_base.col)
        severity = 9.0 - float(opp_to_my_base)
        if opp_to_my_base <= 9 and (my_base.hp < BASE_INITIAL_HP or shield_hp < 15):
            severity = severity + 2.0

        if severity < 0.0:
            return 0.0
        if severity > 8.0:
            return 8.0
        return severity

    def _side_score(self, game_state, pid):
        opp_id = 1 - pid
        my_tank = game_state.tanks[pid]
        opp_tank = game_state.tanks[opp_id]
        my_base = game_state.bases[pid]
        opp_base = game_state.bases[opp_id]

        hp_score = self.w_base * my_base.hp + self.w_tank * my_tank.hp
        if my_tank.hp <= 1:
            hp_score = hp_score - 70.0
        if my_base.hp <= 2:
            hp_score = hp_score - (3 - my_base.hp) * 90.0

        shield_hp = self._shield_hp(game_state, my_base)
        shield_score = self.w_shield * shield_hp

        my_to_opp_base_path = self._lookup_base_dist(
            opp_id, my_tank.row, my_tank.col, opp_base.row, opp_base.col
        )
        advance_score = -self.w_dist * my_to_opp_base_path

        raid_sev = self._raid_severity(game_state, pid, shield_hp)
        defense_score = -18.0 * raid_sev
        if raid_sev > 0.0:
            my_to_my_base = abs(my_tank.row - my_base.row) + abs(my_tank.col - my_base.col)
            opp_to_my_base = abs(opp_tank.row - my_base.row) + abs(opp_tank.col - my_base.col)
            lag = my_to_my_base - opp_to_my_base
            if lag > 0:
                defense_score = defense_score - 6.0 * raid_sev * float(lag)

        align_score = self.w_align * self._alignment_score(
            game_state, my_tank, opp_tank, opp_base, raid_sev
        )
        bullet_score = self.w_bullet * self._incoming_threat_score(game_state, pid)

        return hp_score + shield_score + advance_score + defense_score + align_score + bullet_score

    def _shield_hp(self, game_state, base):
        total = 0
        for dr in range(-2, 3):
            for dc in range(-2, 3):
                if abs(dr) + abs(dc) > 2:
                    continue
                total = total + game_state.walls.get((base.row + dr, base.col + dc), 0)
        return total

    def _alignment_score(self, game_state, shooter, target_tank, target_base, raid_sev):
        tank_line = self._check_line(
            game_state, shooter, target_tank.row, target_tank.col
        )
        base_line = self._check_line(
            game_state, shooter, target_base.row, target_base.col
        )
        tank_weight = 1.45 + 0.1 * raid_sev
        return tank_weight * tank_line + 1.2 * base_line

    def _check_line(self, game_state, shooter, target_row, target_col):
        if shooter.row != target_row and shooter.col != target_col:
            return 0.0

        dist = abs(shooter.row - target_row) + abs(shooter.col - target_col)
        if dist == 0:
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

        if dist <= BULLET_SPEED:
            range_mult = 1.6
        elif dist <= BULLET_SPEED * 2:
            range_mult = 1.25
        else:
            range_mult = 0.9

        facing = shooter.direction == needed_dir
        if walls_between == 0:
            if facing:
                return 1.2 * range_mult
            return 0.65 * range_mult
        if walls_between == 1:
            if facing:
                return 0.5 * range_mult
            return 0.2 * range_mult
        return 0.0

    def _incoming_threat_score(self, game_state, pid):
        if len(game_state.bullets) == 0:
            return 0.0

        opp_id = 1 - pid
        my_tank = game_state.tanks[pid]
        my_base = game_state.bases[pid]

        score = 0.0
        max_steps = BULLET_SPEED * 2
        for bullet in game_state.bullets:
            dr, dc = DIRECTION_DELTAS[bullet.direction]
            r = bullet.row
            c = bullet.col
            moves_next = bullet.owner_id == game_state.current_player

            for step in range(1, max_steps + 1):
                r = r + dr
                c = c + dc
                if not game_state.is_in_bounds(r, c):
                    break

                if game_state.walls.get((r, c), 0) > 0:
                    if step <= BULLET_SPEED and bullet.owner_id == opp_id:
                        dist_my_b = abs(r - my_base.row) + abs(c - my_base.col)
                        if dist_my_b <= 2:
                            score = score - 0.35
                    break

                if r == my_tank.row and c == my_tank.col and bullet.owner_id != pid:
                    if step <= BULLET_SPEED:
                        score = score - (1.85 if moves_next else 1.15)
                    else:
                        score = score - (0.70 if moves_next else 0.50)
                    break

                if r == my_base.row and c == my_base.col:
                    if step <= BULLET_SPEED:
                        score = score - (1.75 if moves_next else 1.25)
                    else:
                        score = score - (0.65 if moves_next else 0.45)
                    break

        return score

    def _danger_cells(self, game_state, opponent_id, max_steps):
        cells = set()
        for bullet in game_state.bullets:
            if bullet.owner_id != opponent_id:
                continue
            dr, dc = DIRECTION_DELTAS[bullet.direction]
            r = bullet.row
            c = bullet.col
            for _ in range(max_steps):
                r = r + dr
                c = c + dc
                if not game_state.is_in_bounds(r, c):
                    break
                if game_state.walls.get((r, c), 0) > 0:
                    break
                cells.add((r, c))
        return cells

    def is_safe_dodge_move(self, game_state, next_state, player_id):
        if len(game_state.bullets) == 0:
            return False
        curr_tank = game_state.tanks[player_id]
        next_tank = next_state.tanks[player_id]
        if (next_tank.row, next_tank.col) == (curr_tank.row, curr_tank.col):
            return False
        danger = self._danger_cells(game_state, 1 - player_id, BULLET_SPEED * 2)
        return (curr_tank.row, curr_tank.col) in danger and (next_tank.row, next_tank.col) not in danger

    def has_useful_shot(self, game_state, player_id):
        opponent_id = 1 - player_id
        tank = game_state.tanks[player_id]
        opp_tank = game_state.tanks[opponent_id]
        opp_base = game_state.bases[opponent_id]
        my_base = game_state.bases[player_id]

        if len(game_state.bullets) > 0 and self._can_intercept_bullet(game_state, tank, opponent_id):
            return True

        dr, dc = DIRECTION_DELTAS[tank.direction]
        r = tank.row
        c = tank.col
        for step in range(1, BULLET_SPEED * 2 + 1):
            r = r + dr
            c = c + dc
            if not game_state.is_in_bounds(r, c):
                return False
            if r == my_base.row and c == my_base.col:
                return False
            if r == opp_tank.row and c == opp_tank.col:
                return True
            if r == opp_base.row and c == opp_base.col:
                return True
            if game_state.walls.get((r, c), 0) > 0:
                if step <= BULLET_SPEED and abs(r - opp_base.row) + abs(c - opp_base.col) <= 2:
                    return True
                return False
        return False

    def _can_intercept_bullet(self, game_state, tank, opponent_id):
        dr, dc = DIRECTION_DELTAS[tank.direction]
        opp_dir = {
            DIR_UP: DIR_DOWN,
            DIR_DOWN: DIR_UP,
            DIR_LEFT: DIR_RIGHT,
            DIR_RIGHT: DIR_LEFT,
        }[tank.direction]

        r = tank.row
        c = tank.col
        for _ in range(BULLET_SPEED):
            r = r + dr
            c = c + dc
            if not game_state.is_in_bounds(r, c):
                break
            if game_state.walls.get((r, c), 0) > 0:
                break
            for bullet in game_state.bullets:
                if (
                    bullet.owner_id == opponent_id
                    and bullet.row == r
                    and bullet.col == c
                    and bullet.direction == opp_dir
                ):
                    return True
        return False

    def order_actions(self, game_state, player_id, actions):
        opponent_id = 1 - player_id
        tank = game_state.tanks[player_id]
        opp_tank = game_state.tanks[opponent_id]
        my_base = game_state.bases[player_id]
        opp_base = game_state.bases[opponent_id]

        has_bullets = len(game_state.bullets) > 0
        if has_bullets:
            immediate_danger = self._danger_cells(game_state, opponent_id, BULLET_SPEED)
            future_danger = self._danger_cells(game_state, opponent_id, BULLET_SPEED * 2)
            in_immediate = (tank.row, tank.col) in immediate_danger
            in_future = (tank.row, tank.col) in future_danger
        else:
            immediate_danger = ()
            future_danger = ()
            in_immediate = False
            in_future = False

        curr_opp_base_dist = self._lookup_base_dist(
            opponent_id, tank.row, tank.col, opp_base.row, opp_base.col
        )
        curr_opp_tank_dist = abs(tank.row - opp_tank.row) + abs(tank.col - opp_tank.col)

        def action_priority(action):
            if action == ACTION_FIRE:
                tank_line = self._check_line(game_state, tank, opp_tank.row, opp_tank.col)
                if tank_line >= 1.0:
                    return 115
                if has_bullets and self._can_intercept_bullet(game_state, tank, opponent_id):
                    return 108
                base_line = self._check_line(game_state, tank, opp_base.row, opp_base.col)
                if base_line >= 1.0:
                    return 104
                dr, dc = DIRECTION_DELTAS[tank.direction]
                front = (tank.row + dr, tank.col + dc)
                if game_state.walls.get(front, 0) > 0:
                    if abs(front[0] - opp_base.row) + abs(front[1] - opp_base.col) <= 2:
                        return 92
                    return 38
                return 20

            if action == ACTION_STAY:
                if in_immediate:
                    return 0
                if in_future:
                    return 2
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
                if in_immediate and (nr, nc) not in immediate_danger:
                    return 110
                if (nr, nc) in immediate_danger:
                    return 1
                if in_future and (nr, nc) not in future_danger:
                    return 95
                if (nr, nc) in future_danger:
                    return 10

                new_opp_base_dist = self._lookup_base_dist(
                    opponent_id, nr, nc, opp_base.row, opp_base.col
                )
                if new_opp_base_dist < curr_opp_base_dist:
                    return 86

                new_opp_tank_dist = abs(nr - opp_tank.row) + abs(nc - opp_tank.col)
                if new_opp_tank_dist < curr_opp_tank_dist:
                    return 80

                if nr == opp_tank.row or nc == opp_tank.col:
                    return 74
                return 34

            if (
                (tank.row == opp_tank.row and ((move_dir == DIR_RIGHT and opp_tank.col > tank.col) or (move_dir == DIR_LEFT and opp_tank.col < tank.col)))
                or (tank.col == opp_tank.col and ((move_dir == DIR_DOWN and opp_tank.row > tank.row) or (move_dir == DIR_UP and opp_tank.row < tank.row)))
                or (tank.row == opp_base.row and ((move_dir == DIR_RIGHT and opp_base.col > tank.col) or (move_dir == DIR_LEFT and opp_base.col < tank.col)))
                or (tank.col == opp_base.col and ((move_dir == DIR_DOWN and opp_base.row > tank.row) or (move_dir == DIR_UP and opp_base.row < tank.row)))
            ):
                return 80
            return 18

        return sorted(actions, key=action_priority, reverse=True)