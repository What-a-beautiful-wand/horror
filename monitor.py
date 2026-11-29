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
    BOOT_TEXT = "MINE OS 4.1 ... DISPATCH LINK OK\nLOGIN: ************\nPASSWORD: *******\n"
    TABS = ("DESK", "POWER", "ROOMS")
    
    def compose(self):
        yield Static(markup=False)

    def on_mount(self): # Функция начала
        self.station = Station() # Создаём саму станцию
        self.terminal_view = self.query_one(Static)
        self.boot_started = monotonic()
        self.last_tick = None  # Смена начнётся по Enter.
        self.active_tab = 0 # Активное окно 0 - рабочий стол
        self.set_interval(0.05, self.tick) # Вызываем tick каждые в интервале
        self.draw_frame()

    def on_key(self, event):
        key = event.key

        if self.last_tick is None:
            if key == "enter":
                self.last_tick = monotonic()
        elif key in ("1", "2", "3"):
            self.active_tab = int(key) - 1
        elif key == "tab":
            self.active_tab = (self.active_tab + 1) % len(self.TABS)
        elif key == "escape":
            self.active_tab = 0
        elif key == "g":
            self.station.toggle_generator()

        self.draw_frame()

    def tick(self):
        now = monotonic() # Текущее время
        if self.last_tick is not None:
            self.station.advance(now - self.last_tick) # dt = now - self.last_tick
            self.last_tick = now
        self.draw_frame()

    def draw_frame(self):
        frame = Canvas(*self.size)

        if self.last_tick is None:
            count = int((monotonic() - self.boot_started) * 25)
            frame.put(0, 0, self.BOOT_TEXT[:count] + "_")
            frame.put(0, frame.h-4, "[ENTER] Begin shift")
        else:
            self.draw_terminal(frame=frame)

        self.terminal_view.update("\n".join(frame.rows()))

    def draw_terminal(self, frame: Canvas):
        if frame.w < 60 or frame.h < 20:
            print("Terminal lox")
            return

        # Сверху 
        seconds = int(self.station.seconds)
        frame.put(0, 0, f"MINE OS   {seconds //60:02}:{seconds % 60:02}    "
                        f"Oxygen: {self.station.oxygen:.1f}%")

        tabs = []
        for index, name in enumerate(self.TABS):
            label = f"{index + 1} {name}"
            tabs.append(f"[{label}]" if index == self.active_tab else label)
        frame.put(0, 2, "   ".join(tabs))

        frame.box(0, 3, frame.w, frame.h - 3)
        tab = self.TABS[self.active_tab]

        if tab == "DESK":
            lines = ["DISPATCH WORKSTATION", "",
                    "[2] Power console", "[3] Room directory"]
        elif tab == "POWER":
            state = "ON" if self.station.generator_on else "OFF"
            lines = [f"GENERATOR: {state}", "[G] Toggle generator"]
        else:
            lines = [f"{key}  {room.name}"
                    for key, room in self.station.rooms.items()]

        frame.sprite(2, 4, lines)