import importlib.util
import inspect
from pathlib import Path

from agents.base_agent import BaseAgent
from engine.constants import ACTION_STAY


TASK2B_AGENT_FILES = (
    ("Minimax", "minimax_agent.py"),
    ("Alpha-Beta", "alphabeta_agent.py"),
    ("Heuristic Minimax", "heuristic_minimax_agent.py"),
    ("Heuristic Alpha-Beta", "heuristic_alphabeta_agent.py"),
)

EXCLUDED_AGENT_FILENAMES = (
    "__init__.py",
    "base_agent.py",
    "evaluator.py",
)


class PluginLoader:
    def __init__(self, project_root=None):
        if project_root is None:
            self.project_root = Path(__file__).resolve().parent.parent
        else:
            self.project_root = Path(project_root).resolve()
        self._load_counter = 0

    def resolve_path(self, file_path):
        raw_path = Path(file_path).expanduser()
        if raw_path.is_absolute():
            return raw_path.resolve()

        candidate_from_cwd = raw_path.resolve()
        if candidate_from_cwd.exists():
            return candidate_from_cwd

        return (self.project_root / raw_path).resolve()

    def load_agent_class_from_file(self, file_path):
        resolved_path = self.resolve_path(file_path)
        if not resolved_path.exists():
            raise FileNotFoundError("Plugin file not found: " + str(resolved_path))
        if not resolved_path.is_file():
            raise ValueError("Path is not a file: " + str(resolved_path))
        if resolved_path.suffix.lower() != ".py":
            raise ValueError("Plugin must be a .py file: " + str(resolved_path.name))

        self._load_counter = self._load_counter + 1
        module_name = "tank_plugin_" + resolved_path.stem + "_" + str(self._load_counter)

        spec = importlib.util.spec_from_file_location(module_name, str(resolved_path))
        if spec is None or spec.loader is None:
            raise ImportError("Could not create module spec for: " + str(resolved_path))

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        found_classes = []
        members = inspect.getmembers(module, inspect.isclass)
        for item in members:
            cls_obj = item[1]
            if cls_obj is BaseAgent:
                continue
            if not issubclass(cls_obj, BaseAgent):
                continue
            if inspect.isabstract(cls_obj):
                continue
            if cls_obj.__module__ != module.__name__:
                continue
            found_classes.append(cls_obj)

        if len(found_classes) == 0:
            raise ValueError("No concrete BaseAgent subclass found in: " + str(resolved_path.name))

        return found_classes[0]

    def create_agent_from_file(self, file_path, player_id):
        agent_class = self.load_agent_class_from_file(file_path)
        agent_instance = agent_class(player_id)
        if not isinstance(agent_instance, BaseAgent):
            raise TypeError("Loaded object does not inherit BaseAgent.")
        return agent_instance

    def discover_task2b_agents(self):
        agents_dir = self.project_root / "agents"
        available = []
        if not agents_dir.exists():
            return available

        for entry in TASK2B_AGENT_FILES:
            label = entry[0]
            filename = entry[1]
            candidate = agents_dir / filename
            if candidate.exists() and candidate.is_file():
                available.append((label, candidate))

        return available

    def discover_selectable_plugin_files(self):
        results = []
        search_dirs = (
            self.project_root / "plugins",
            self.project_root / "agents",
        )

        for folder in search_dirs:
            if not folder.exists() or not folder.is_dir():
                continue

            entries = []
            for item in folder.iterdir():
                if item.is_file() and item.suffix.lower() == ".py":
                    if item.name not in EXCLUDED_AGENT_FILENAMES:
                        entries.append(item)

            entries.sort()
            for item in entries:
                results.append(item)

        return results

    def safe_choose_action(self, agent, game_state, player_id):
        legal_actions = game_state.get_legal_actions(player_id)
        if len(legal_actions) == 0:
            return ACTION_STAY, "No legal actions available."

        safe_state = game_state.clone()
        try:
            action = agent.choose_action(safe_state)
        except Exception as exc:
            return ACTION_STAY, "Agent error -> STAY (" + str(exc) + ")"

        if action not in legal_actions:
            return ACTION_STAY, "Illegal action (" + str(action) + ") -> STAY"

        return action, ""