from abc import ABC, abstractmethod


class BaseAgent(ABC):
    def __init__(self, player_id, name="BaseAgent"):
        self.player_id = player_id
        self.name = name
        self.explored_states = 0
        self.max_depth_reached = 0
        self.last_execution_time_ms = 0.0

    def reset_stats(self):
        self.explored_states = 0
        self.max_depth_reached = 0
        self.last_execution_time_ms = 0.0

    @abstractmethod
    def choose_action(self, game_state):
        pass