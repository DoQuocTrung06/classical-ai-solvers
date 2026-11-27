import time

from agents.base_agent import BaseAgent
from engine.constants import ACTION_STAY


class AlphaBetaAgent(BaseAgent):
    def __init__(self, player_id, max_depth=3, name="Alpha-Beta"):
        super().__init__(player_id, name)
        self.max_depth = max_depth

    def choose_action(self, game_state):
        start_time = time.perf_counter()
        self.reset_stats()

        legal_actions = game_state.get_legal_actions(self.player_id)
        if len(legal_actions) == 0:
            self.last_execution_time_ms = (time.perf_counter() - start_time) * 1000.0
            return ACTION_STAY

        best_action = legal_actions[0]
        best_value = float("-inf")
        alpha = float("-inf")
        beta = float("inf")

        for action in legal_actions:
            next_state = game_state.apply_action(self.player_id, action)
            value = self._alphabeta(next_state, 1, alpha, beta)
            if value > best_value:
                best_value = value
                best_action = action
            if value > alpha:
                alpha = value

        self.last_execution_time_ms = (time.perf_counter() - start_time) * 1000.0
        return best_action

    def _alphabeta(self, state, depth, alpha, beta):
        self.explored_states = self.explored_states + 1
        if depth > self.max_depth_reached:
            self.max_depth_reached = depth

        if state.is_terminal():
            return float(state.get_utility(self.player_id))

        if depth >= self.max_depth:
            return 0.0

        current_player = state.current_player
        legal_actions = state.get_legal_actions(current_player)
        if len(legal_actions) == 0:
            return 0.0

        if current_player == self.player_id:
            best_value = float("-inf")
            for action in legal_actions:
                next_state = state.apply_action(current_player, action)
                value = self._alphabeta(next_state, depth + 1, alpha, beta)
                if value > best_value:
                    best_value = value
                if best_value > alpha:
                    alpha = best_value
                if alpha >= beta:
                    break
            return best_value

        best_value = float("inf")
        for action in legal_actions:
            next_state = state.apply_action(current_player, action)
            value = self._alphabeta(next_state, depth + 1, alpha, beta)
            if value < best_value:
                best_value = value
            if best_value < beta:
                beta = best_value
            if alpha >= beta:
                break
        return best_value