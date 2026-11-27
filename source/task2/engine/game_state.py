from engine.board import Board
from engine.constants import (
    ACTION_FIRE,
    ACTION_STAY,
    ACTION_TO_DIRECTION,
    ALL_ACTIONS,
    BULLET_DAMAGE,
    BULLET_SPEED,
    DEFAULT_COLS,
    DEFAULT_ROWS,
    DIRECTION_DELTAS,
    MAX_TURNS,
    MOVE_ACTIONS,
    PLAYER_MAX,
    PLAYER_MIN,
    UTILITY_DRAW,
    UTILITY_LOSS,
    UTILITY_WIN,
)
from engine.entities import Bullet


class GameState:
    def __init__(
        self,
        rows=DEFAULT_ROWS,
        cols=DEFAULT_COLS,
        tanks=None,
        bases=None,
        walls=None,
        bullets=None,
        current_player=PLAYER_MAX,
        turn_count=0,
        max_turns=MAX_TURNS,
    ):
        if tanks is None and bases is None and walls is None and bullets is None:
            default_board = Board.create_default()
            init_tanks, init_bases, init_walls = default_board.create_initial_components()
            self.rows = default_board.rows
            self.cols = default_board.cols
            self.tanks = init_tanks
            self.bases = init_bases
            self.walls = init_walls
            self.bullets = []
        else:
            self.rows = rows
            self.cols = cols
            if tanks is None:
                self.tanks = {}
            else:
                self.tanks = tanks

            if bases is None:
                self.bases = {}
            else:
                self.bases = bases

            if walls is None:
                self.walls = {}
            else:
                self.walls = walls

            if bullets is None:
                self.bullets = []
            else:
                self.bullets = bullets

        self.current_player = current_player
        self.turn_count = turn_count
        self.max_turns = max_turns

    @classmethod
    def from_board(cls, board, max_turns=MAX_TURNS):
        init_tanks, init_bases, init_walls = board.create_initial_components()
        return cls(
            rows=board.rows,
            cols=board.cols,
            tanks=init_tanks,
            bases=init_bases,
            walls=init_walls,
            bullets=[],
            current_player=PLAYER_MAX,
            turn_count=0,
            max_turns=max_turns,
        )

    def clone(self):
        cloned_tanks = {}
        for player_id in self.tanks:
            cloned_tanks[player_id] = self.tanks[player_id].clone()

        cloned_bases = {}
        for player_id in self.bases:
            cloned_bases[player_id] = self.bases[player_id].clone()

        cloned_walls = {}
        for pos in self.walls:
            if self.walls[pos] > 0:
                cloned_walls[pos] = self.walls[pos]

        cloned_bullets = []
        for bullet in self.bullets:
            cloned_bullets.append(bullet.clone())

        return GameState(
            rows=self.rows,
            cols=self.cols,
            tanks=cloned_tanks,
            bases=cloned_bases,
            walls=cloned_walls,
            bullets=cloned_bullets,
            current_player=self.current_player,
            turn_count=self.turn_count,
            max_turns=self.max_turns,
        )

    def is_in_bounds(self, row, col):
        return 0 <= row < self.rows and 0 <= col < self.cols

    def _is_cell_blocked_for_tank(self, row, col, moving_player_id):
        if not self.is_in_bounds(row, col):
            return True

        pos = (row, col)
        if pos in self.walls and self.walls[pos] > 0:
            return True

        for base_owner in self.bases:
            base = self.bases[base_owner]
            if base.hp > 0 and base.row == row and base.col == col:
                return True

        for tank_owner in self.tanks:
            if tank_owner == moving_player_id:
                continue
            other_tank = self.tanks[tank_owner]
            if other_tank.hp > 0 and other_tank.row == row and other_tank.col == col:
                return True

        return False

    def _find_alive_base_at(self, row, col):
        for base_owner in self.bases:
            base = self.bases[base_owner]
            if base.hp > 0 and base.row == row and base.col == col:
                return base
        return None

    def _find_alive_tank_at(self, row, col):
        for tank_owner in self.tanks:
            tank = self.tanks[tank_owner]
            if tank.hp > 0 and tank.row == row and tank.col == col:
                return tank
        return None

    def _find_enemy_bullet_index(self, current_index, active, current_bullet):
        total = len(self.bullets)
        for j in range(total):
            if j == current_index:
                continue
            if not active[j]:
                continue
            other = self.bullets[j]
            if other.owner_id != current_bullet.owner_id:
                if other.row == current_bullet.row and other.col == current_bullet.col:
                    return j
        return -1

    def _is_player_defeated(self, player_id):
        if player_id not in self.tanks or self.tanks[player_id].hp <= 0:
            return True
        if player_id not in self.bases or self.bases[player_id].hp <= 0:
            return True
        return False

    def get_legal_actions(self, player_id):
        if self.is_terminal():
            return []
        if player_id not in self.tanks or self.tanks[player_id].hp <= 0:
            return []

        tank = self.tanks[player_id]
        legal_actions = []

        for action in MOVE_ACTIONS:
            target_dir = ACTION_TO_DIRECTION[action]
            delta = DIRECTION_DELTAS[target_dir]
            next_row = tank.row + delta[0]
            next_col = tank.col + delta[1]

            blocked = self._is_cell_blocked_for_tank(next_row, next_col, player_id)
            if not blocked:
                legal_actions.append(action)
            elif tank.direction != target_dir:
                legal_actions.append(action)

        legal_actions.append(ACTION_FIRE)
        legal_actions.append(ACTION_STAY)
        return legal_actions

    def _update_bullets(self, player_id):
        total = len(self.bullets)
        active = []
        for _ in range(total):
            active.append(True)

        for i in range(total):
            if not active[i]:
                continue
            bullet = self.bullets[i]
            if bullet.owner_id != player_id:
                continue

            delta = DIRECTION_DELTAS[bullet.direction]
            dr = delta[0]
            dc = delta[1]

            for _ in range(BULLET_SPEED):
                bullet.row = bullet.row + dr
                bullet.col = bullet.col + dc

                if not self.is_in_bounds(bullet.row, bullet.col):
                    active[i] = False
                    break

                pos = (bullet.row, bullet.col)
                if pos in self.walls and self.walls[pos] > 0:
                    self.walls[pos] = self.walls[pos] - BULLET_DAMAGE
                    if self.walls[pos] <= 0:
                        del self.walls[pos]
                    active[i] = False
                    break

                hit_base = self._find_alive_base_at(bullet.row, bullet.col)
                if hit_base is not None:
                    hit_base.take_damage(BULLET_DAMAGE)
                    active[i] = False
                    break

                hit_tank = self._find_alive_tank_at(bullet.row, bullet.col)
                if hit_tank is not None:
                    hit_tank.take_damage(BULLET_DAMAGE)
                    active[i] = False
                    break

                collided_index = self._find_enemy_bullet_index(i, active, bullet)
                if collided_index != -1:
                    active[i] = False
                    active[collided_index] = False
                    break

        surviving_bullets = []
        for i in range(total):
            if active[i]:
                surviving_bullets.append(self.bullets[i])
        self.bullets = surviving_bullets

    def apply_action(self, player_id, action):
        next_state = self.clone()
        if next_state.is_terminal():
            return next_state

        if action not in ALL_ACTIONS:
            raise ValueError("Invalid action: " + str(action))

        tank = next_state.tanks[player_id]

        if action in MOVE_ACTIONS:
            target_dir = ACTION_TO_DIRECTION[action]
            tank.direction = target_dir
            delta = DIRECTION_DELTAS[target_dir]
            next_row = tank.row + delta[0]
            next_col = tank.col + delta[1]

            if not next_state._is_cell_blocked_for_tank(next_row, next_col, player_id):
                tank.row = next_row
                tank.col = next_col

                remaining_bullets = []
                for bullet in next_state.bullets:
                    if bullet.row == next_row and bullet.col == next_col and tank.hp > 0:
                        tank.take_damage(BULLET_DAMAGE)
                    else:
                        remaining_bullets.append(bullet)
                next_state.bullets = remaining_bullets

        elif action == ACTION_FIRE:
            new_bullet = Bullet(player_id, tank.row, tank.col, tank.direction)
            next_state.bullets.append(new_bullet)

        elif action == ACTION_STAY:
            pass

        next_state._update_bullets(player_id)

        next_state.turn_count = next_state.turn_count + 1
        if player_id == PLAYER_MAX:
            next_state.current_player = PLAYER_MIN
        else:
            next_state.current_player = PLAYER_MAX

        return next_state

    def is_terminal(self):
        if self._is_player_defeated(PLAYER_MAX):
            return True
        if self._is_player_defeated(PLAYER_MIN):
            return True
        if self.turn_count >= self.max_turns:
            return True
        return False

    def get_winner(self):
        max_defeated = self._is_player_defeated(PLAYER_MAX)
        min_defeated = self._is_player_defeated(PLAYER_MIN)

        if min_defeated and not max_defeated:
            return PLAYER_MAX
        if max_defeated and not min_defeated:
            return PLAYER_MIN
        return None

    def get_utility(self, player_id):
        if not self.is_terminal():
            return UTILITY_DRAW
        winner = self.get_winner()
        if winner is None:
            return UTILITY_DRAW
        if winner == player_id:
            return UTILITY_WIN
        return UTILITY_LOSS

    def get_state_key(self):
        tank_entries = []
        for player_id in (PLAYER_MAX, PLAYER_MIN):
            if player_id in self.tanks:
                tank = self.tanks[player_id]
                tank_entries.append((player_id, tank.row, tank.col, tank.direction, tank.hp))
            else:
                tank_entries.append((player_id, -1, -1, "", 0))

        base_entries = []
        for player_id in (PLAYER_MAX, PLAYER_MIN):
            if player_id in self.bases:
                base_entries.append(self.bases[player_id].hp)
            else:
                base_entries.append(0)

        wall_entries = []
        for pos in self.walls:
            hp = self.walls[pos]
            if hp > 0:
                wall_entries.append((pos[0], pos[1], hp))
        wall_entries.sort()

        bullet_entries = []
        for bullet in self.bullets:
            bullet_entries.append((bullet.owner_id, bullet.row, bullet.col, bullet.direction))
        bullet_entries.sort()

        return (
            self.current_player,
            tuple(tank_entries),
            tuple(base_entries),
            tuple(wall_entries),
            tuple(bullet_entries),
        )