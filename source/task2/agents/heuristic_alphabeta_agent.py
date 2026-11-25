import time

from agents.base_agent import BaseAgent
from agents.evaluator import TankEvaluator
from engine.constants import ACTION_FIRE, ACTION_STAY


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

    def _repetition_penalty(self, game_state, next_state, action):
        if action == ACTION_FIRE:
            return 0.0
        opponent_id = 1 - self.player_id
        if next_state.tanks[opponent_id].hp < game_state.tanks[opponent_id].hp:
            return 0.0
        if next_state.bases[opponent_id].hp < game_state.bases[opponent_id].hp:
            return 0.0

        curr_tank = game_state.tanks[self.player_id]
        next_tank = next_state.tanks[self.player_id]
        next_pos = (next_tank.row, next_tank.col)

        if action == ACTION_STAY:
            return 6.0
        if next_pos == (curr_tank.row, curr_tank.col):
            return 3.0
        if next_pos in self.recent_positions:
            return 12.0
        return 0.0

    def choose_action(self, game_state):
        start_time = time.perf_counter()
        self.reset_stats()
        self.tt.clear()
        self.evaluator.prepare(game_state)

        if game_state.turn_count <= self.last_turn_count:
            self.recent_positions = []
        self.last_turn_count = game_state.turn_count

        my_tank = game_state.tanks[self.player_id]
        curr_pos = (my_tank.row, my_tank.col)
        self.recent_positions.append(curr_pos)
        if len(self.recent_positions) > 4:
            self.recent_positions.pop(0)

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