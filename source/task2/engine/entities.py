from engine.constants import (
    BASE_INITIAL_HP,
    BULLET_DAMAGE,
    TANK_INITIAL_HP,
    WALL_INITIAL_HP,
)


class Tank:
    def __init__(self, player_id, row, col, direction, hp=TANK_INITIAL_HP):
        self.player_id = player_id
        self.row = row
        self.col = col
        self.direction = direction
        self.hp = hp

    def is_alive(self):
        return self.hp > 0

    def take_damage(self, amount=BULLET_DAMAGE):
        self.hp = self.hp - amount

    def clone(self):
        return Tank(self.player_id, self.row, self.col, self.direction, self.hp)


class Base:
    def __init__(self, player_id, row, col, hp=BASE_INITIAL_HP):
        self.player_id = player_id
        self.row = row
        self.col = col
        self.hp = hp

    def is_alive(self):
        return self.hp > 0

    def take_damage(self, amount=BULLET_DAMAGE):
        self.hp = self.hp - amount

    def clone(self):
        return Base(self.player_id, self.row, self.col, self.hp)


class Wall:
    def __init__(self, row, col, hp=WALL_INITIAL_HP):
        self.row = row
        self.col = col
        self.hp = hp

    def is_alive(self):
        return self.hp > 0

    def take_damage(self, amount=BULLET_DAMAGE):
        self.hp = self.hp - amount

    def clone(self):
        return Wall(self.row, self.col, self.hp)


class Bullet:
    def __init__(self, owner_id, row, col, direction):
        self.owner_id = owner_id
        self.row = row
        self.col = col
        self.direction = direction

    def clone(self):
        return Bullet(self.owner_id, self.row, self.col, self.direction)