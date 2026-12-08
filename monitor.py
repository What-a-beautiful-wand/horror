from pathlib import Path
from textwrap import wrap
from time import monotonic

from textual.app import App
from textual.widgets import Static, Input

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
    CSS = """
    Screen {
        layers: frame controls;
        background: black;
    }

    #terminal-view {
        layer: frame;
        width: 100%;
        height: 100%;
        background: black;
        color: lime;
    }

    #command-line {
        layer: controls;
        display: none;
        height: 1;
        border: none;
        padding: 0;
        background: black;
        color: lime;
    }
    """

    BOOT_TEXT = "MINE OS 4.1 ... DISPATCH LINK OK\nLOGIN: ************\nPASSWORD: *******\nTO START PRESS ENTER"
    TABS = ("TERMINAL", "ROOMS")
    CONTENT_ROW = 4  # Первая строка внутри рамки. Строки считаются с нуля.
    
    def compose(self):
        yield Static(id="terminal-view", markup=False)
        yield Input(placeholder="> Enter command", id="command-line", select_on_focus=False)

    def on_mount(self): # Функция начала
        self.station = Station() # Создаём саму станцию
        camera_dir = Path(__file__).with_name("cameras")
        self.cameras = {}
        for room_id in self.station.rooms:
            # Варианты идут от панорамы до миниатюры, между ними пустая строка.
            art = (camera_dir / f"{room_id}.txt").read_text(encoding="ascii")
            self.cameras[room_id] = [part.splitlines() for part in art.split("\n\n")]
        self.camera_room = next(iter(self.station.rooms))
        self.terminal_view = self.query_one("#terminal-view", Static)
        self.command_line = self.query_one("#command-line", Input)
        self.command_reply = "Type help for commands."
        self.boot_started = monotonic()
        self.last_tick = None  # Смена начнётся по Enter.
        self.active_tab = 0 # Активное окно 0 - рабочий стол
        self.set_interval(0.05, self.tick) # Вызываем tick каждые в интервале
        self.draw_frame()

    def on_key(self, event):
        if self.last_tick is None and event.key == "enter":
            self.last_tick = monotonic()
        elif self.last_tick is not None and event.key == "tab":
            self.active_tab = (self.active_tab + 1) % len(self.TABS)
        else:
            return

        event.prevent_default()
        event.stop()
        self.draw_frame()


    def tick(self):
        now = monotonic() # Текущее время
        if self.last_tick is not None:
            self.station.advance(now - self.last_tick) # dt = now - self.last_tick
            self.last_tick = now
        self.draw_frame()


    def on_input_submitted(self, event: Input.Submitted):
        command = event.value.strip().lower()
        event.input.value = ""

        if not command:
            return
        if command == "quit":
            self.exit()
            return

        words = command.split()
        if command == "help":
            self.command_reply = "Commands: help, status, tasks, cam 01-06, cam off, quit"
        elif command == "status":
            state = "ON" if self.station.generator_on else "OFF"
            self.command_reply = f"GENERATOR: {state}, OXYGEN: {self.station.oxygen_level:.1f}%, TASK COMPLETE: {self.station.completed_tasks}"
        elif command == "tasks":
            tasks = self.station.list_tasks()
            if tasks:
                self.command_reply = "Tasks:\n" + "\n".join(f"{task_id}: {desc} [{'X' if done else ' '}]"
                                                            for task_id, desc, done in tasks)
            else:
                self.command_reply = "No tasks available."
        elif words[0] == "cam":
            if words[1:] == ["off"]:
                self.camera_room = None
                self.command_reply = "Camera feed closed."
            elif len(words) == 2 and words[1].zfill(2) in self.cameras:
                self.camera_room = words[1].zfill(2)
                self.command_reply = f"CAM {self.camera_room} selected. Tab: ROOMS"
            else:
                self.command_reply = "Usage: cam 01-06 | cam off"
        elif words[0] == "generator":
            words = words[1::]
            for word in words:
                if word in "onoff":
                    self.station.toggle_generator()
                    self.command_reply = f"GENERATOR: {"ON" if self.station.generator_on else "OFF"}"
                if word == "time":
                    self.command_reply = f"TIME LEFT: {self.station.time_live():.2f}"
        else:
            self.command_reply = f"Unknown command: {command}"

        self.draw_frame()


    def draw_frame(self):
        frame = Canvas(*self.size)
        fits = frame.w >= 60 and frame.h >= 20
        show_input = self.last_tick is not None and self.TABS[self.active_tab] == "TERMINAL"
        input_row = self.CONTENT_ROW + 1 if fits else int(frame.h > 1)
        if show_input and self.command_line.styles.margin.top != input_row:
            inset = 2 if fits else 0
            self.command_line.styles.margin = (input_row, inset, 0, inset)
        if self.command_line.display != show_input:
            self.command_line.display = show_input
            if show_input:
                self.command_line.focus()

        if self.last_tick is None:
            count = int((monotonic() - self.boot_started) * 25)
            frame.sprite(0, 0, (self.BOOT_TEXT[:count] + "_").splitlines())
        elif not fits and self.TABS[self.active_tab] == "ROOMS":
            self.draw_camera(frame, 0, 0, frame.w, frame.h)
        elif not fits:
            if frame.h > 1:
                self.draw_reply(frame, 0, 0, frame.w, frame.h)
        else:
            self.draw_terminal(frame=frame)

        self.terminal_view.update("\n".join(frame.rows()))

    def draw_terminal(self, frame: Canvas):
        # Сверху 
        seconds = int(self.station.seconds)
        frame.put(0, 0, f"MINE OS   {seconds //60:02}:{seconds % 60:02}")

        tabs = []
        for index, name in enumerate(self.TABS):
            label = f"{name}"
            tabs.append(f"[{label}]" if index == self.active_tab else label)
        frame.put(0, 2, "   ".join(tabs))

        # Это рамка, которая отделяет верхнюю часть от нижней
        frame.box(0, 3, frame.w, frame.h - 3)
        tab = self.TABS[self.active_tab]

        # Сами окна
        if tab == "TERMINAL":
            self.draw_reply(frame, 2, self.CONTENT_ROW, frame.w - 4, frame.h - 1)
        elif tab == "ROOMS":
            self.draw_camera(frame, 2, self.CONTENT_ROW, frame.w - 4,
                            frame.h - self.CONTENT_ROW - 1)
        else: raise ValueError(f"Unknown tab: {tab}")

    def draw_reply(self, frame, x, y, width, bottom):
        if width < 1:
            return
        input_row = y + 1
        for line in self.command_reply.splitlines():
            for part in wrap(line, width) or [""]:
                if y == input_row:
                    y += 1
                if y >= bottom:
                    return
                frame.put(x, y, part)
                y += 1

    def draw_camera(self, frame, x, y, width, height):
        if width < 1 or height < 1:
            return
        if self.camera_room is None:
            frame.put(x, y, "Camera offline."[:width])
            return

        show_title = height > 1
        if show_title:
            height -= 1
        variants = self.cameras[self.camera_room]
        lines = next((art for art in variants
                    if len(art) <= height and max(map(len, art)) <= width), variants[-1])

        art_width = max(map(len, lines))
        art_height = len(lines)
        if show_title:
            name = self.station.rooms[self.camera_room].name
            title = f"{self.camera_room} {name}"
            frame.put(x, y, title[:width])
            y += 1

        if art_width > width or art_height > height:
            scale = min(width / art_width, height / art_height)
            scaled_width = max(1, round(art_width * scale))
            scaled_height = max(1, round(art_height * scale))
            columns = [int((i + 0.5) * art_width / scaled_width) for i in range(scaled_width)]
            scaled = []
            for i in range(scaled_height):
                row = lines[int((i + 0.5) * art_height / scaled_height)].ljust(art_width)
                scaled.append("".join(row[column] for column in columns))
            lines, art_width, art_height = scaled, scaled_width, scaled_height

        frame.sprite(x + (width - art_width) // 2, y + (height - art_height) // 2, lines)
