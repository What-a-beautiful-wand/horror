from time import monotonic

from textual.app import App
from textual.widgets import Static

from station import Station


class Canvas:
    def __init__(self, width, height):
        self.w, self.h = width, height
        self.cells = [[" "] * width for _ in range(height)]

    def put(self, x, y, text):
        if 0 <= y < self.h:
            left, right = max(0, x), min(self.w, x + len(text))
            if left < right:
                self.cells[y][left:right] = text[left - x:right - x]

    def line(self, x1, y1, x2, y2, char):
        steps = max(abs(x2 - x1), abs(y2 - y1), 1)
        for i in range(steps + 1):
            self.put(round(x1 + (x2 - x1) * i / steps),
                     round(y1 + (y2 - y1) * i / steps), char)

    def box(self, x, y, w, h):
        edge = "+" + "-" * (w - 2) + "+"
        self.put(x, y, edge)
        for row in range(y + 1, y + h - 1):
            self.put(x, row, "|")
            self.put(x + w - 1, row, "|")
        self.put(x, y + h - 1, edge)

    def sprite(self, x, y, lines):
        for i, line in enumerate(lines):
            self.put(x, y + i, line)

    def rows(self):
        return ["".join(row) for row in self.cells]


class MineTerminal(App):
    CSS = "Static { width: 100%; height: 100%; background: black; color: lime; }"
    BINDINGS = [("q", "quit", "Quit")]
    BOOT_TEXT = "MINE OS 4.1 ... DISPATCH LINK OK\nLOGIN: ************\nPASSWORD: *******"

    def compose(self):
        yield Static(markup=False)

    def on_mount(self): # Функция начала
        self.station = Station() # Создаём саму станцию
        self.terminal_view = self.query_one(Static)
        self.boot_started = monotonic()
        self.last_tick = None  # Смена начнётся по Enter.
        self.set_interval(0.05, self.tick)
        self.draw_frame()

    def on_key(self, event):
        if self.last_tick is None:
            if event.key == "enter":
                self.last_tick = monotonic()
        elif event.key == "g":
            self.station.toggle_generator()

        self.draw_frame()

    def tick(self):
        now = monotonic()
        if self.last_tick is not None:
            self.station.advance(now - self.last_tick)
            self.last_tick = now
        self.draw_frame()

    def draw_frame(self):
        frame = Canvas(*self.size)

        if self.last_tick is None:
            count = int((monotonic() - self.boot_started) * 25)
            frame.put(0, 0, self.BOOT_TEXT[:count] + "_")
            frame.put(0, 4, "[ENTER] Begin shift")
        else:
            seconds = int(self.station.seconds)
            frame.put(0, 0, f"MINE OS    SHIFT {seconds // 60:02}:{seconds % 60:02}")

            state = "ON" if self.station.generator_on else "OFF"
            frame.put(0, 2, f"GENERATOR: {state}    O2: {self.station.oxygen:02f}%")
            frame.put(0, frame.h - 1, "[G] Generator    [Q] Quit")

        self.terminal_view.update("\n".join(frame.rows()))
