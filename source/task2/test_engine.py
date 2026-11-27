from agents.sample_agent import RandomAgent
from engine.board import Board
from engine.constants import (
    ACTION_FIRE,
    ACTION_MOVE_RIGHT,
    ACTION_STAY,
    BASE_INITIAL_HP,
    DIR_DOWN,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_UP,
    MAX_TURNS,
    PLAYER_MAX,
    PLAYER_MIN,
    TANK_INITIAL_HP,
    WALL_INITIAL_HP,
)
from engine.entities import Base, Bullet, Tank
from engine.game_state import GameState


def test_default_map_and_symmetry():
    state = GameState()
    assert state.rows == 13
    assert state.cols == 13
    assert state.bases[PLAYER_MAX].row == 12
    assert state.bases[PLAYER_MAX].col == 6
    assert state.bases[PLAYER_MIN].row == 0
    assert state.bases[PLAYER_MIN].col == 6
    assert state.tanks[PLAYER_MAX].row == 11
    assert state.tanks[PLAYER_MAX].col == 4
    assert state.tanks[PLAYER_MAX].direction == DIR_UP
    assert state.tanks[PLAYER_MIN].row == 1
    assert state.tanks[PLAYER_MIN].col == 8
    assert state.tanks[PLAYER_MIN].direction == DIR_DOWN

    for pos in state.walls:
        sym_pos = (state.rows - 1 - pos[0], state.cols - 1 - pos[1])
        assert sym_pos in state.walls
        assert state.walls[sym_pos] == state.walls[pos]

    for preset_name in Board.get_preset_names():
        board = Board.from_preset(preset_name)
        preset_state = GameState.from_board(board)
        for pos in preset_state.walls:
            sym_pos = (preset_state.rows - 1 - pos[0], preset_state.cols - 1 - pos[1])
            assert sym_pos in preset_state.walls


def test_rotate_against_wall():
    state = GameState()
    legal_before = state.get_legal_actions(PLAYER_MAX)
    assert ACTION_MOVE_RIGHT in legal_before

    after_rotate = state.apply_action(PLAYER_MAX, ACTION_MOVE_RIGHT)
    tank_max = after_rotate.tanks[PLAYER_MAX]
    assert tank_max.row == 11
    assert tank_max.col == 4
    assert tank_max.direction == DIR_RIGHT

    after_min_stay = after_rotate.apply_action(PLAYER_MIN, ACTION_STAY)
    legal_after = after_min_stay.get_legal_actions(PLAYER_MAX)
    assert ACTION_MOVE_RIGHT not in legal_after


def test_bullet_three_cells_step_by_step():
    tanks = {
        PLAYER_MAX: Tank(PLAYER_MAX, 6, 2, DIR_RIGHT, TANK_INITIAL_HP),
        PLAYER_MIN: Tank(PLAYER_MIN, 6, 9, DIR_LEFT, TANK_INITIAL_HP),
    }
    bases = {
        PLAYER_MAX: Base(PLAYER_MAX, 12, 6, BASE_INITIAL_HP),
        PLAYER_MIN: Base(PLAYER_MIN, 0, 6, BASE_INITIAL_HP),
    }
    walls = {
        (6, 4): WALL_INITIAL_HP,
    }
    bullets = [
        Bullet(PLAYER_MIN, 2, 2, DIR_DOWN),
    ]
    state = GameState(tanks=tanks, bases=bases, walls=walls, bullets=bullets)

    s1 = state.apply_action(PLAYER_MAX, ACTION_FIRE)
    assert s1.walls[(6, 4)] == WALL_INITIAL_HP - 1
    assert len(s1.bullets) == 1
    assert s1.bullets[0].owner_id == PLAYER_MIN
    assert s1.bullets[0].row == 2
    assert s1.bullets[0].col == 2

    s2 = s1.apply_action(PLAYER_MIN, ACTION_STAY)
    assert len(s2.bullets) == 1
    assert s2.bullets[0].row == 5
    assert s2.bullets[0].col == 2

    open_state = GameState(
        tanks={
            PLAYER_MAX: Tank(PLAYER_MAX, 6, 2, DIR_RIGHT, TANK_INITIAL_HP),
            PLAYER_MIN: Tank(PLAYER_MIN, 6, 10, DIR_LEFT, TANK_INITIAL_HP),
        },
        bases={
            PLAYER_MAX: Base(PLAYER_MAX, 12, 6, BASE_INITIAL_HP),
            PLAYER_MIN: Base(PLAYER_MIN, 0, 6, BASE_INITIAL_HP),
        },
        walls={},
        bullets=[],
    )
    open_after_fire = open_state.apply_action(PLAYER_MAX, ACTION_FIRE)
    assert len(open_after_fire.bullets) == 1
    assert open_after_fire.bullets[0].row == 6
    assert open_after_fire.bullets[0].col == 5

    open_after_min = open_after_fire.apply_action(PLAYER_MIN, ACTION_STAY)
    assert open_after_min.bullets[0].row == 6
    assert open_after_min.bullets[0].col == 5


def test_bullet_cancellation():
    state = GameState(
        tanks={
            PLAYER_MAX: Tank(PLAYER_MAX, 11, 4, DIR_UP, TANK_INITIAL_HP),
            PLAYER_MIN: Tank(PLAYER_MIN, 1, 8, DIR_DOWN, TANK_INITIAL_HP),
        },
        bases={
            PLAYER_MAX: Base(PLAYER_MAX, 12, 6, BASE_INITIAL_HP),
            PLAYER_MIN: Base(PLAYER_MIN, 0, 6, BASE_INITIAL_HP),
        },
        walls={},
        bullets=[
            Bullet(PLAYER_MAX, 5, 2, DIR_RIGHT),
            Bullet(PLAYER_MIN, 5, 4, DIR_LEFT),
        ],
    )
    next_state = state.apply_action(PLAYER_MAX, ACTION_STAY)
    assert len(next_state.bullets) == 0

    friendly_state = GameState(
        tanks={
            PLAYER_MAX: Tank(PLAYER_MAX, 11, 4, DIR_UP, TANK_INITIAL_HP),
            PLAYER_MIN: Tank(PLAYER_MIN, 1, 8, DIR_DOWN, TANK_INITIAL_HP),
        },
        bases={
            PLAYER_MAX: Base(PLAYER_MAX, 12, 6, BASE_INITIAL_HP),
            PLAYER_MIN: Base(PLAYER_MIN, 0, 6, BASE_INITIAL_HP),
        },
        walls={},
        bullets=[
            Bullet(PLAYER_MAX, 5, 2, DIR_RIGHT),
            Bullet(PLAYER_MAX, 5, 4, DIR_RIGHT),
        ],
    )
    friendly_next = friendly_state.apply_action(PLAYER_MAX, ACTION_STAY)
    assert len(friendly_next.bullets) == 2


def test_max_turns_200():
    draw_near_end = GameState(
        tanks={
            PLAYER_MAX: Tank(PLAYER_MAX, 11, 4, DIR_UP, TANK_INITIAL_HP),
            PLAYER_MIN: Tank(PLAYER_MIN, 1, 8, DIR_DOWN, TANK_INITIAL_HP),
        },
        bases={
            PLAYER_MAX: Base(PLAYER_MAX, 12, 6, BASE_INITIAL_HP),
            PLAYER_MIN: Base(PLAYER_MIN, 0, 6, BASE_INITIAL_HP),
        },
        walls={},
        bullets=[],
        current_player=PLAYER_MIN,
        turn_count=MAX_TURNS - 1,
    )
    draw_state = draw_near_end.apply_action(PLAYER_MIN, ACTION_STAY)
    assert draw_state.turn_count == MAX_TURNS
    assert draw_state.is_terminal()
    assert draw_state.get_winner() is None
    assert draw_state.get_legal_actions(PLAYER_MAX) == []

    blocked_after_terminal = draw_state.apply_action(PLAYER_MAX, ACTION_FIRE)
    assert blocked_after_terminal.turn_count == MAX_TURNS
    assert len(blocked_after_terminal.bullets) == 0

    kill_near_end = GameState(
        tanks={
            PLAYER_MAX: Tank(PLAYER_MAX, 5, 5, DIR_UP, 1),
            PLAYER_MIN: Tank(PLAYER_MIN, 5, 3, DIR_RIGHT, TANK_INITIAL_HP),
        },
        bases={
            PLAYER_MAX: Base(PLAYER_MAX, 12, 6, BASE_INITIAL_HP),
            PLAYER_MIN: Base(PLAYER_MIN, 0, 6, BASE_INITIAL_HP),
        },
        walls={},
        bullets=[],
        current_player=PLAYER_MIN,
        turn_count=MAX_TURNS - 1,
    )
    kill_state = kill_near_end.apply_action(PLAYER_MIN, ACTION_FIRE)
    assert kill_state.turn_count == MAX_TURNS
    assert kill_state.is_terminal()
    assert kill_state.get_winner() == PLAYER_MIN


def test_clone_independence_and_state_key():
    original = GameState()
    original.bullets.append(Bullet(PLAYER_MAX, 6, 6, DIR_UP))
    key_original = original.get_state_key()

    cloned = original.clone()
    cloned.turn_count = 99
    assert cloned.get_state_key() == key_original

    cloned.tanks[PLAYER_MAX].hp = 1
    cloned.tanks[PLAYER_MAX].row = 3
    cloned.bases[PLAYER_MIN].hp = 2
    cloned.walls[(11, 5)] = 1
    cloned.bullets[0].row = 1
    cloned.bullets.append(Bullet(PLAYER_MIN, 4, 4, DIR_LEFT))

    assert original.tanks[PLAYER_MAX].hp == TANK_INITIAL_HP
    assert original.tanks[PLAYER_MAX].row == 11
    assert original.bases[PLAYER_MIN].hp == BASE_INITIAL_HP
    assert original.walls[(11, 5)] == WALL_INITIAL_HP
    assert len(original.bullets) == 1
    assert original.bullets[0].row == 6
    assert cloned.get_state_key() != key_original


def test_random_agent_simulation():
    state = GameState()
    agents = {
        PLAYER_MAX: RandomAgent(PLAYER_MAX, seed=42),
        PLAYER_MIN: RandomAgent(PLAYER_MIN, seed=99),
    }

    steps = 0
    while not state.is_terminal() and steps < 25:
        player_id = state.current_player
        action = agents[player_id].choose_action(state.clone())
        assert action in state.get_legal_actions(player_id)
        state = state.apply_action(player_id, action)
        steps = steps + 1

    assert state.turn_count == steps


def main():
    test_default_map_and_symmetry()
    test_rotate_against_wall()
    test_bullet_three_cells_step_by_step()
    test_bullet_cancellation()
    test_max_turns_200()
    test_clone_independence_and_state_key()
    test_random_agent_simulation()
    print("All Phase 1 engine tests passed.")


if __name__ == "__main__":
    main()