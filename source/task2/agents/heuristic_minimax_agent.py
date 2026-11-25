import time

from agents.base_agent import BaseAgent
from agents.evaluator import TankEvaluator
from engine.constants import ACTION_FIRE, ACTION_STAY


class HeuristicMinimaxAgent(BaseAgent):
    def __init__(
        self,
        player_id,
        max_depth=3,
        evaluator=None,
        name="Heuristic Minimax",
    ):
        super().__init__(player_id, name)
        self.max_depth = max_depth
        if evaluator is None:
            self.evaluator = TankEvaluator()
        else:
            self.evaluator = evaluator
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
        self.evaluator.prepare(game_state)

        if game_state.turn_count <= self.last_turn_count:
            self.recent_positions = []
        self.last_turn_count = game_state.turn_count

        my_tank = game_state.tanks[self.player_id]
        curr_pos = (my_tank.row, my_tank.col)
        self.recent_positions.append(curr_pos)
        if len(self.recent_positions) > 4:
            self.recent_positions.pop(0)

        legal_actions = game_state.get_legal_actions(self.player_id)
        if len(legal_actions) == 0:
            self.last_execution_time_ms = (time.perf_counter() - start_time) * 1000.0
            return ACTION_STAY

        best_action = legal_actions[0]
        best_value = float("-inf")

        for action in legal_actions:
            next_state = game_state.apply_action(self.player_id, action)
            value = self._minimax(next_state, 1)
            adjusted = value - self._repetition_penalty(game_state, next_state, action)
            if adjusted > best_value:
                best_value = adjusted
                best_action = action

        self.last_execution_time_ms = (time.perf_counter() - start_time) * 1000.0
        return best_action

    def _minimax(self, state, depth):
        self.explored_states = self.explored_states + 1
        if depth > self.max_depth_reached:
            self.max_depth_reached = depth

        if state.is_terminal():
            return float(state.get_utility(self.player_id))

        if depth >= self.max_depth:
            return self.evaluator.evaluate(state, self.player_id)

        current_player = state.current_player
        legal_actions = state.get_legal_actions(current_player)
        if len(legal_actions) == 0:
            return self.evaluator.evaluate(state, self.player_id)

        if current_player == self.player_id:
            best_value = float("-inf")
            for action in legal_actions:
                next_state = state.apply_action(current_player, action)
                value = self._minimax(next_state, depth + 1)
                if value > best_value:
                    best_value = value
            return best_value

        best_value = float("inf")
        for action in legal_actions:
            next_state = state.apply_action(current_player, action)
            value = self._minimax(next_state, depth + 1)
            if value < best_value:
                best_value = value
        return best_value