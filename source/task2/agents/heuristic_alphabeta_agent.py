import time

from agents.base_agent import BaseAgent
from agents.evaluator import TankEvaluator
from engine.constants import ACTION_FIRE, ACTION_STAY, PLAYER_MAX, PLAYER_MIN


class SearchTimeout(Exception):
    pass


class HeuristicAlphaBetaAgent(BaseAgent):
    def __init__(
        self,
        player_id,
        max_depth=6,
        time_limit_ms=250.0,
        use_iterative_deepening=True,
        evaluator=None,
        name="Heuristic Alpha-Beta",
    ):
        super().__init__(player_id, name)
        self.max_depth = max_depth
        self.time_limit_ms = time_limit_ms
        self.use_iterative_deepening = use_iterative_deepening
        if evaluator is None:
            self.evaluator = TankEvaluator()
        else:
            self.evaluator = evaluator
        self.tt = {}
        self.deadline = None
        self.recent_positions = []
        self.last_turn_count = -1
        self.last_pos = None
        self.same_pos_streak = 0
        self.no_damage_streak = 0
        self.last_hp_signature = None

    def _update_stall_tracking(self, game_state):
        if game_state.turn_count <= self.last_turn_count:
            self.recent_positions = []
            self.last_pos = None
            self.same_pos_streak = 0
            self.no_damage_streak = 0
            self.last_hp_signature = None
        self.last_turn_count = game_state.turn_count

        my_tank = game_state.tanks[self.player_id]
        curr_pos = (my_tank.row, my_tank.col)
        if curr_pos == self.last_pos:
            self.same_pos_streak = self.same_pos_streak + 1
        else:
            self.same_pos_streak = 0
        self.last_pos = curr_pos

        hp_sig = (
            game_state.tanks[PLAYER_MAX].hp,
            game_state.tanks[PLAYER_MIN].hp,
            game_state.bases[PLAYER_MAX].hp,
            game_state.bases[PLAYER_MIN].hp,
            sum(game_state.walls.values()),
        )
        if hp_sig == self.last_hp_signature:
            self.no_damage_streak = self.no_damage_streak + 1
        else:
            self.no_damage_streak = 0
        self.last_hp_signature = hp_sig

        self.recent_positions.append(curr_pos)
        if len(self.recent_positions) > 14:
            self.recent_positions.pop(0)

    def _repetition_penalty(self, game_state, next_state, action):
        opponent_id = 1 - self.player_id
        dealt_damage = (
            next_state.tanks[opponent_id].hp < game_state.tanks[opponent_id].hp
            or next_state.bases[opponent_id].hp < game_state.bases[opponent_id].hp
            or sum(next_state.walls.values()) < sum(game_state.walls.values())
        )
        if dealt_damage:
            return 0.0

        if self.evaluator.is_safe_dodge_move(game_state, next_state, self.player_id):
            return 0.0

        curr_tank = game_state.tanks[self.player_id]
        next_tank = next_state.tanks[self.player_id]
        next_pos = (next_tank.row, next_tank.col)

        if action == ACTION_FIRE:
            if not self.evaluator.has_useful_shot(game_state, self.player_id):
                return 25.0 + min(120.0, 25.0 * self.same_pos_streak)
            if self.same_pos_streak >= 2 or self.no_damage_streak >= 4:
                return min(150.0, 25.0 * max(self.same_pos_streak, self.no_damage_streak - 3))
            return 0.0

        if action == ACTION_STAY:
            return 20.0 + min(120.0, 25.0 * self.same_pos_streak)

        if next_pos == (curr_tank.row, curr_tank.col):
            return min(90.0, 18.0 * self.same_pos_streak)

        visits = self.recent_positions.count(next_pos)
        if visits > 0:
            base_pen = 18.0 * visits
            stall_pen = min(160.0, 14.0 * max(0, self.no_damage_streak - 2))
            return min(240.0, base_pen + stall_pen)

        if self.no_damage_streak >= 5:
            opp_base = game_state.bases[opponent_id]
            opp_tank = game_state.tanks[opponent_id]
            old_b = self.evaluator.get_base_distance(
                opponent_id, curr_tank.row, curr_tank.col, opp_base.row, opp_base.col
            )
            new_b = self.evaluator.get_base_distance(
                opponent_id, next_tank.row, next_tank.col, opp_base.row, opp_base.col
            )
            old_t = abs(curr_tank.row - opp_tank.row) + abs(curr_tank.col - opp_tank.col)
            new_t = abs(next_tank.row - opp_tank.row) + abs(next_tank.col - opp_tank.col)
            if new_b < old_b or new_t < old_t:
                return -25.0

        return 0.0

    def choose_action(self, game_state):
        start_time = time.perf_counter()
        self.reset_stats()
        self.tt.clear()
        self.evaluator.prepare(game_state)
        self._update_stall_tracking(game_state)

        if self.time_limit_ms is not None:
            self.deadline = start_time + (self.time_limit_ms / 1000.0)
        else:
            self.deadline = None

        legal_actions = game_state.get_legal_actions(self.player_id)
        if len(legal_actions) == 0:
            self.last_execution_time_ms = (time.perf_counter() - start_time) * 1000.0
            return ACTION_STAY

        best_action = legal_actions[0]

        if not self.use_iterative_deepening:
            try:
                best_action, _ = self._search_root(
                    game_state, self.max_depth, best_action
                )
            except SearchTimeout:
                pass
            self.last_execution_time_ms = (time.perf_counter() - start_time) * 1000.0
            return best_action

        for depth_limit in range(1, self.max_depth + 1):
            try:
                action, _ = self._search_root(game_state, depth_limit, best_action)
                best_action = action
                self.max_depth_reached = depth_limit
            except SearchTimeout:
                break

        self.last_execution_time_ms = (time.perf_counter() - start_time) * 1000.0
        return best_action

    def _check_timeout(self):
        if self.deadline is not None and time.perf_counter() >= self.deadline:
            raise SearchTimeout()

    def _search_root(self, game_state, depth_limit, pv_move):
        legal_actions = game_state.get_legal_actions(self.player_id)
        ordered = self.evaluator.order_actions(game_state, self.player_id, legal_actions)
        if pv_move in ordered:
            ordered.remove(pv_move)
            ordered.insert(0, pv_move)

        best_action = ordered[0]
        best_value = float("-inf")
        alpha = float("-inf")
        beta = float("inf")

        for action in ordered:
            self._check_timeout()
            next_state = game_state.apply_action(self.player_id, action)
            value = self._alphabeta(next_state, 1, depth_limit, alpha, beta)
            adjusted = value - self._repetition_penalty(game_state, next_state, action)
            if adjusted > best_value:
                best_value = adjusted
                best_action = action
            if adjusted > alpha:
                alpha = adjusted

        return best_action, best_value

    def _alphabeta(self, state, depth, depth_limit, alpha, beta):
        self._check_timeout()
        self.explored_states = self.explored_states + 1
        if not self.use_iterative_deepening and depth > self.max_depth_reached:
            self.max_depth_reached = depth

        if state.is_terminal():
            return float(state.get_utility(self.player_id))

        remaining = depth_limit - depth
        if remaining <= 0:
            return self.evaluator.evaluate(state, self.player_id)

        orig_alpha = alpha
        orig_beta = beta
        current_player = state.current_player
        is_maximizing = current_player == self.player_id
        state_key = state.get_state_key()

        tt_move = None
        if state_key in self.tt:
            tt_depth, tt_flag, tt_value, tt_move = self.tt[state_key]
            if tt_depth >= remaining:
                if tt_flag == "EXACT":
                    return tt_value
                if tt_flag == "LOWER" and tt_value > alpha:
                    alpha = tt_value
                elif tt_flag == "UPPER" and tt_value < beta:
                    beta = tt_value
                if alpha >= beta:
                    return tt_value

        legal_actions = state.get_legal_actions(current_player)
        if len(legal_actions) == 0:
            return self.evaluator.evaluate(state, self.player_id)

        ordered = self.evaluator.order_actions(state, current_player, legal_actions)
        if tt_move in ordered:
            ordered.remove(tt_move)
            ordered.insert(0, tt_move)

        best_move = ordered[0]

        if is_maximizing:
            best_value = float("-inf")
            for action in ordered:
                next_state = state.apply_action(current_player, action)
                value = self._alphabeta(next_state, depth + 1, depth_limit, alpha, beta)
                if value > best_value:
                    best_value = value
                    best_move = action
                if best_value > alpha:
                    alpha = best_value
                if alpha >= beta:
                    break
        else:
            best_value = float("inf")
            for action in ordered:
                next_state = state.apply_action(current_player, action)
                value = self._alphabeta(next_state, depth + 1, depth_limit, alpha, beta)
                if value < best_value:
                    best_value = value
                    best_move = action
                if best_value < beta:
                    beta = best_value
                if alpha >= beta:
                    break

        if best_value <= orig_alpha:
            flag = "UPPER"
        elif best_value >= orig_beta:
            flag = "LOWER"
        else:
            flag = "EXACT"

        self.tt[state_key] = (remaining, flag, best_value, best_move)
        return best_value