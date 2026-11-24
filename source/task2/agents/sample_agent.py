import random
import time

from agents.base_agent import BaseAgent
from engine.constants import ACTION_STAY


class RandomAgent(BaseAgent):
    def __init__(self, player_id, name="RandomAgent", seed=None):
        super().__init__(player_id, name)
        self.rng = random.Random(seed)

    def choose_action(self, game_state):
        start_time = time.perf_counter()
        legal_actions = game_state.get_legal_actions(self.player_id)

        if len(legal_actions) == 0:
            chosen = ACTION_STAY
        else:
            chosen = self.rng.choice(legal_actions)

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        self.explored_states = len(legal_actions)
        self.max_depth_reached = 1
        self.last_execution_time_ms = elapsed_ms
        return chosen