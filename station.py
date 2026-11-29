from dataclasses import dataclass, field


@dataclass
class Room:
    name: str
    noise: bool


def make_rooms():
    return {
        "01": Room("GALLERY", False),
        "02": Room("WORKSHOP", False),
        "03": Room("LANDING", False),
        "04": Room("CAGE", False),
        "05": Room("DISPATCH", False),
        "06": Room("LOWER DRIFT", False),
    }


# Двусторонние переходы на уровне поста, когда клеть стоит у площадки.
# 02 WORKSHOP
#  |
# 01 GALLERY --- 06 LOWER DRIFT
#  |
# 03 LANDING --A-- 04 CAGE --B-- 05 DISPATCH
# У кабины две противоположные двери: A в шахту, B в диспетчерскую.
PASSAGES = {
    ("02", "01"): "",
    ("01", "06"): "",
    ("01", "03"): "",
    ("03", "04"): "A",
    ("04", "05"): "B",
}


@dataclass
class Monster:
    room_id: str = "01"
    taeget_room_id: str = "01"


@dataclass
class Task:
    description: str
    is_done: bool = False

    def done(self):
        if self.is_done:
            raise ValueError("Ты чёт не то делаешь")
        self.is_done = True


def make_tasks():
    return {
        "01": Task("Сверить табель"),
        "02":Task("Проверить клеть"),
        "03": Task("Закрыть смену")
    }


@dataclass
class Station:

    #Инициализируем станцию, по сути нам важно количество кислорода, включен ли генератор
    #И сколько времени сейчас
    rooms: dict = field(default_factory=make_rooms)
    monster: Monster = field(default_factory=Monster)
    seconds: float = 0.0
    escape: bool = False
    oxygen: float = 100.0
    generator_on: bool = False
    tasks: dict = field(default_factory=make_tasks)


    def toggle_generator(self):
        self.generator_on = not self.generator_on
        self.rooms["05"].noise = self.generator_on

    def advance(self, dt):
        self.seconds += dt

        if self.generator_on:
            while self.oxygen <= 100.0:
                self.oxygen = self.oxygen + 0.5 * dt

        else:
            self.oxygen = self.oxygen - 0.5 * dt