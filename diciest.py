
#!/usr/bin/env python3
"""D&D Digital Dice Roller - Roll in style with cute animations!"""

import random
import time
import sys
import os
import msvcrt
import ctypes


# ─── Terminal abstraction (replaces curses) ────────────────────────────────────

A_BOLD = 0x10000

_PAIR_COLORS = {
    1:  '\033[36m',   # cyan    – accent
    2:  '\033[35m',   # magenta – title
    3:  '\033[37m',   # white   – normal
    4:  '\033[36m',   # cyan    – selected
    5:  '\033[31m',   # red     – low / min
    6:  '\033[33m',   # yellow  – mid
    7:  '\033[32m',   # green   – high
    8:  '\033[33m',   # yellow  – max
    9:  '\033[34m',   # blue    – border
    10: '\033[36m',   # cyan    – art
}

KEY_LEFT      = 0x1000
KEY_RIGHT     = 0x1001
KEY_UP        = 0x1002
KEY_DOWN      = 0x1003
KEY_ENTER     = 0x1004
KEY_BACKSPACE = 0x1005


class ScreenError(Exception):
    pass


def color_pair(n):
    return n


def _attr_to_ansi(attr):
    if attr is None:
        return '\033[0m'
    bold = bool(attr & A_BOLD)
    pair = attr & 0xFFFF
    color = _PAIR_COLORS.get(pair, '\033[37m')
    return ('\033[1m' if bold else '') + color


class Screen:
    def __init__(self):
        self._enable_ansi()
        self._current_attr = color_pair(3)
        self.curs_set(0)

    def _enable_ansi(self):
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_ulong()
        kernel32.GetConsoleMode(handle, ctypes.byref(mode))
        kernel32.SetConsoleMode(handle, mode.value | 0x0004)

    def getmaxyx(self):
        sz = os.get_terminal_size()
        return sz.lines, sz.columns

    def addstr(self, row, col, text, attr=None):
        h, w = self.getmaxyx()
        if row < 0 or row >= h or col >= w:
            return
        text = text[: w - col]
        if not text:
            return
        ansi = _attr_to_ansi(attr)
        sys.stdout.write(f'\033[{row + 1};{col + 1}H{ansi}{text}\033[0m')

    def clear(self):
        sys.stdout.write('\033[2J\033[H')

    def refresh(self):
        sys.stdout.flush()

    def curs_set(self, visibility):
        sys.stdout.write('\033[?25l' if visibility == 0 else '\033[?25h')
        sys.stdout.flush()

    def attron(self, attr):
        self._current_attr = attr

    def attroff(self, _):
        self._current_attr = color_pair(3)

    def border(self):
        h, w = self.getmaxyx()
        attr = self._current_attr
        self.addstr(0, 0, '┌' + '─' * (w - 2) + '┐', attr)
        for r in range(1, h - 1):
            self.addstr(r, 0, '│', attr)
            self.addstr(r, w - 1, '│', attr)
        self.addstr(h - 1, 0, '└' + '─' * (w - 2) + '┘', attr)

    def keypad(self, _):
        pass

    def getch(self):
        ch = msvcrt.getch()
        if ch in (b'\xe0', b'\x00'):
            ch2 = msvcrt.getch()
            code = ord(ch2)
            return {
                0x4B: KEY_LEFT,  0x4D: KEY_RIGHT,
                0x48: KEY_UP,    0x50: KEY_DOWN,
                0x1C: KEY_ENTER,
            }.get(code, -1)
        code = ord(ch)
        if code in (10, 13): return KEY_ENTER
        if code == 27:       return 27
        if code in (8, 127): return KEY_BACKSPACE
        return code

    def echo(self):   pass
    def noecho(self): pass


def _wrapper(func):
    screen = Screen()
    try:
        func(screen)
    finally:
        screen.curs_set(1)
        sys.stdout.write('\033[0m\n')
        sys.stdout.flush()


# ─── Die ASCII art ─────────────────────────────────────────────────────────────

def _num(n, width=3):
    return f"{n:^{width}}"


def d4_art(n):
    s = _num(n)
    return [
        "    /\\    ",
        "   /  \\   ",
        f"  / {s} \\  ",
        " /________\\ ",
    ]


D6_DOTS = {
    1: ["       ", "   ●   ", "       "],
    2: [" ●     ", "       ", "     ● "],
    3: [" ●     ", "   ●   ", "     ● "],
    4: [" ●   ● ", "       ", " ●   ● "],
    5: [" ●   ● ", "   ●   ", " ●   ● "],
    6: [" ●   ● ", " ●   ● ", " ●   ● "],
}

def d6_art(n, dots=False):
    if dots and 1 <= n <= 6:
        r1, r2, r3 = D6_DOTS[n]
        return [
            "┌─────────┐",
            f"│ {r1} │",
            f"│ {r2} │",
            f"│ {r3} │",
            "└─────────┘",
        ]
    s = _num(n)
    return [
        "┌─────────┐",
        "│         │",
        f"│   {s}   │",
        "│         │",
        "└─────────┘",
    ]


def d8_art(n):
    s = _num(n)
    return [
        "    /\\    ",
        "   /  \\   ",
        f"  / {s} \\  ",
        "  \\     /  ",
        "   \\   /   ",
        "    \\ /    ",
        "     V     ",
    ]


def d10_art(n):
    s = _num(n)
    return [
        "    /\\    ",
        "   /  \\   ",
        f"  / {s} \\  ",
        " /       \\ ",
        " \\       / ",
        "  \\     /  ",
        "   \\   /   ",
        "    \\ /    ",
        "     V     ",
    ]


def d12_art(n):
    s = _num(n)
    return [
        "   _____   ",
        "  /     \\  ",
        f" /  {s}  \\ ",
        "|         |",
        "|         |",
        " \\_______/ ",
    ]


def d20_art(n):
    s = _num(n)
    return [
        "     /\\     ",
        "    /  \\    ",
        f"   / {s} \\   ",
        "  /       \\  ",
        " /         \\ ",
        "|           |",
        " \\         / ",
        "  \\_______/  ",
    ]


def d100_art(n):
    s = _num(n, 3)
    return [
        " ╔═════════╗ ",
        " ║         ║ ",
        f" ║   {s}   ║ ",
        " ║         ║ ",
        " ╚═════════╝ ",
    ]


def custom_art(n, sides):
    s = _num(n, max(3, len(str(sides))))
    label = f"d{sides}"
    top = "╭" + "─" * (len(s) + 6) + "╮"
    mid = "│" + " " * (len(s) + 6) + "│"
    val = f"│   {s}   │"
    bot = "╰" + "─" * (len(s) + 6) + "╯"
    tag = label.center(len(top))
    return [top, mid, val, mid, bot, tag]


STANDARD_DICE = [
    ("d4",   4,   d4_art),
    ("d6",   6,   d6_art),
    ("d8",   8,   d8_art),
    ("d10",  10,  d10_art),
    ("d12",  12,  d12_art),
    ("d20",  20,  d20_art),
    ("d100", 100, d100_art),
]


# ─── Animation helpers ─────────────────────────────────────────────────────────

SPARKLES = ["✦", "✧", "⭐", "★", "✨", "✶", "✷", "✸"]

def roll_anim(stdscr, art_fn, sides, result, start_row, start_col, color_art, color_num):
    h, w = stdscr.getmaxyx()

    delays = (
        [0.04] * 12 +
        [0.07] * 5  +
        [0.12] * 3  +
        [0.20] * 2
    )

    for i, delay in enumerate(delays):
        n = random.randint(1, sides)
        is_last = (i == len(delays) - 1)
        if is_last:
            n = result

        art = art_fn(n) if art_fn is not d6_art else d6_art(n, dots=False)
        art_w = max(len(line) for line in art)
        row = start_row
        col = start_col

        if i < 12:
            row += random.randint(-1, 1)
            col += random.randint(-1, 1)
            row = max(1, min(row, h - len(art) - 2))
            col = max(0, min(col, w - art_w - 2))

        for r, line in enumerate(art):
            try:
                stdscr.addstr(row + r, col, line, color_art)
            except ScreenError:
                pass

        stdscr.refresh()
        time.sleep(delay)

        for r, line in enumerate(art):
            try:
                stdscr.addstr(row + r, col, " " * len(line))
            except ScreenError:
                pass

    art = art_fn(result) if art_fn is not d6_art else d6_art(result, dots=True)
    art_w = max(len(line) for line in art)

    for flash in range(3):
        attr = color_num | A_BOLD if flash % 2 == 0 else color_art
        for r, line in enumerate(art):
            try:
                stdscr.addstr(start_row + r, start_col, line, attr)
            except ScreenError:
                pass
        stdscr.refresh()
        time.sleep(0.10)

    for r, line in enumerate(art):
        try:
            stdscr.addstr(start_row + r, start_col, line, color_num | A_BOLD)
        except ScreenError:
            pass

    art_h = len(art)
    positions = [
        (start_row - 1,          start_col + art_w // 2),
        (start_row + art_h,      start_col + art_w // 2),
        (start_row + art_h // 2, start_col - 2),
        (start_row + art_h // 2, start_col + art_w + 1),
        (start_row - 1,          start_col),
        (start_row - 1,          start_col + art_w - 1),
        (start_row + art_h,      start_col),
        (start_row + art_h,      start_col + art_w - 1),
    ]
    for pos_r, pos_c in positions:
        sp = random.choice(SPARKLES)
        try:
            stdscr.addstr(pos_r, pos_c, sp, color_num | A_BOLD)
        except ScreenError:
            pass

    stdscr.refresh()


# ─── Result colour ─────────────────────────────────────────────────────────────

def result_color(n, sides, pairs):
    ratio = n / sides
    if n == sides:
        return pairs["max"]
    if n == 1:
        return pairs["min"]
    if ratio >= 0.75:
        return pairs["high"]
    if ratio >= 0.40:
        return pairs["mid"]
    return pairs["low"]


# ─── Screen sections ───────────────────────────────────────────────────────────

TITLE_ART = [
    " ██████╗ ██╗  ██████╗ ███████╗",
    " ██╔══██╗ ██║ ██╔════╝ ██╔════╝",
    " ██║  ██║ ██║ ██║      █████╗  ",
    " ██╔══██╝ ██║ ██║      ██╔══╝  ",
    " ██████╔╝ ██║ ╚██████╗ ███████╗",
    " ╚═════╝ ╚═╝  ╚═════╝ ╚══════╝",
    "        R O L L E R  ·  D & D  🎲        ",
]


def draw_title(stdscr, row, pairs):
    _, w = stdscr.getmaxyx()
    for i, line in enumerate(TITLE_ART):
        col = max(0, (w - len(line)) // 2)
        try:
            color = pairs["title"] if i < 6 else pairs["accent"]
            stdscr.addstr(row + i, col, line, color | A_BOLD)
        except ScreenError:
            pass


def draw_border(stdscr, pairs):
    try:
        stdscr.attron(pairs["border"])
        stdscr.border()
        stdscr.attroff(pairs["border"])
    except ScreenError:
        pass


def draw_footer(stdscr, pairs, msg="↑↓ Navigate   Enter Select   Q Quit"):
    h, w = stdscr.getmaxyx()
    col = max(0, (w - len(msg)) // 2)
    try:
        stdscr.addstr(h - 2, col, msg, pairs["accent"])
    except ScreenError:
        pass


# ─── Input helpers ─────────────────────────────────────────────────────────────

def get_int(stdscr, prompt, row, col, pairs, min_val=1, max_val=9999):
    stdscr.echo()
    stdscr.curs_set(1)
    stdscr.addstr(row, col, prompt, pairs["accent"])
    stdscr.refresh()
    buf = ""
    while True:
        ch = stdscr.getch()
        if ch == KEY_ENTER:
            break
        if ch == 27:
            stdscr.noecho()
            stdscr.curs_set(0)
            return None
        if ch == KEY_BACKSPACE:
            buf = buf[:-1]
        elif ord('0') <= ch <= ord('9') and len(buf) < 5:
            buf += chr(ch)
        stdscr.addstr(row, col, prompt + buf + "     ", pairs["accent"])
        stdscr.refresh()
    stdscr.noecho()
    stdscr.curs_set(0)
    if not buf:
        return None
    val = int(buf)
    return val if min_val <= val <= max_val else None


# ─── Screens ───────────────────────────────────────────────────────────────────

def show_menu(stdscr, pairs):
    options = [(label, sides, fn) for label, sides, fn in STANDARD_DICE]
    options.append(("Custom", None, None))

    sel = 0
    while True:
        stdscr.clear()
        draw_border(stdscr, pairs)
        draw_title(stdscr, 2, pairs)

        _, w = stdscr.getmaxyx()
        subtitle = "── Choose your die ──"
        stdscr.addstr(10, (w - len(subtitle)) // 2, subtitle, pairs["accent"])

        labels = [o[0] for o in options]
        spacing = 6
        total = sum(len(l) + spacing for l in labels) - spacing
        start_col = max(1, (w - total) // 2)
        btn_row = 12

        col = start_col
        for i, label in enumerate(labels):
            is_sel = (i == sel)
            attr = pairs["selected"] | A_BOLD if is_sel else pairs["normal"]
            text = f"[ {label} ]" if is_sel else f"  {label}  "
            try:
                stdscr.addstr(btn_row, col, text, attr)
            except ScreenError:
                pass
            if is_sel:
                try:
                    stdscr.addstr(btn_row + 1, col, "─" * len(text), pairs["selected"])
                except ScreenError:
                    pass
            col += len(text) + 2

        if sel < len(STANDARD_DICE):
            _, sides, fn = options[sel]
            preview = fn(sides) if fn is not d6_art else d6_art(sides, dots=True)
            art_w = max(len(line) for line in preview)
            pc = max(1, (w - art_w) // 2)
            pr = 15
            for r, line in enumerate(preview):
                try:
                    stdscr.addstr(pr + r, pc, line, pairs["art"])
                except ScreenError:
                    pass
            tip = f"Max roll: {sides}"
            try:
                stdscr.addstr(pr + len(preview) + 1, (w - len(tip)) // 2, tip, pairs["mid"])
            except ScreenError:
                pass
        else:
            tip = "Roll any number of sides you dream of!"
            try:
                stdscr.addstr(16, (w - len(tip)) // 2, tip, pairs["mid"])
            except ScreenError:
                pass

        draw_footer(stdscr, pairs)
        stdscr.refresh()

        key = stdscr.getch()
        if key in (KEY_LEFT, ord('h'), ord('a')):
            sel = (sel - 1) % len(options)
        elif key in (KEY_RIGHT, ord('l'), ord('d')):
            sel = (sel + 1) % len(options)
        elif key == KEY_ENTER:
            return options[sel]
        elif key in (ord('q'), ord('Q'), 27):
            return None


def show_roll_config(stdscr, pairs, label):
    stdscr.clear()
    draw_border(stdscr, pairs)
    h, w = stdscr.getmaxyx()

    msg = f"How many {label} to roll?"
    stdscr.addstr(h // 2 - 2, (w - len(msg)) // 2, msg, pairs["accent"] | A_BOLD)
    hint = "(default 1, max 20)"
    stdscr.addstr(h // 2 - 1, (w - len(hint)) // 2, hint, pairs["normal"])

    count = get_int(stdscr, "  Count: ", h // 2 + 1, (w - 20) // 2, pairs, 1, 20)
    return count if count is not None else 1


def show_custom_config(stdscr, pairs):
    stdscr.clear()
    draw_border(stdscr, pairs)
    h, w = stdscr.getmaxyx()

    msg = "Custom Die - How many sides?"
    stdscr.addstr(h // 2 - 3, (w - len(msg)) // 2, msg, pairs["title"] | A_BOLD)
    hint = "(2 – 9999)"
    stdscr.addstr(h // 2 - 2, (w - len(hint)) // 2, hint, pairs["normal"])

    sides = get_int(stdscr, "  Sides: ", h // 2, (w - 20) // 2, pairs, 2, 9999)
    return sides


def show_roll_screen(stdscr, pairs, label, sides, art_fn, count):
    results = [random.randint(1, sides) for _ in range(count)]

    stdscr.clear()
    draw_border(stdscr, pairs)
    h, w = stdscr.getmaxyx()

    header = f"Rolling {count}{label}..."
    stdscr.addstr(2, (w - len(header)) // 2, header, pairs["accent"] | A_BOLD)
    stdscr.refresh()
    time.sleep(0.3)

    sample_art = art_fn(1) if art_fn is not d6_art else d6_art(1)
    art_h = len(sample_art)
    art_w = max(len(line) for line in sample_art)

    gap = 3
    total_w = count * art_w + (count - 1) * gap
    if total_w < w - 4 and count <= 6:
        start_col = max(1, (w - total_w) // 2)
        start_row = max(4, (h - art_h - 6) // 2)
        positions = [(start_row, start_col + i * (art_w + gap)) for i in range(count)]
    else:
        cols_count = min(count, 2)
        start_col = max(1, (w - cols_count * (art_w + gap)) // 2)
        start_row = 4
        positions = []
        for i in range(count):
            r = start_row + (i // cols_count) * (art_h + 2)
            c = start_col + (i % cols_count) * (art_w + gap)
            positions.append((r, c))

    for i, result in enumerate(results):
        col = result_color(result, sides, pairs)
        roll_anim(stdscr, art_fn, sides, result, positions[i][0], positions[i][1], pairs["art"], col)
        time.sleep(0.15)

    total = sum(results)
    summary_row = max(r for r, _ in positions) + art_h + 2

    if count == 1:
        summary = f"Result: {results[0]}"
    else:
        parts = " + ".join(str(r) for r in results)
        summary = f"{parts}  =  {total}"

    col = result_color(total if count > 1 else results[0], sides * count if count > 1 else sides, pairs)
    try:
        stdscr.addstr(summary_row, (w - len(summary)) // 2, summary, col | A_BOLD)
    except ScreenError:
        pass

    if count > 1:
        avg = total / count
        avg_str = f"Average: {avg:.1f}  |  Total: {total}"
        try:
            stdscr.addstr(summary_row + 1, (w - len(avg_str)) // 2, avg_str, pairs["mid"])
        except ScreenError:
            pass

    footer = "R Roll again   M Menu   Q Quit"
    draw_footer(stdscr, pairs, footer)
    stdscr.refresh()

    while True:
        key = stdscr.getch()
        if key in (ord('r'), ord('R')):
            return "again"
        if key in (ord('m'), ord('M'), 27):
            return "menu"
        if key in (ord('q'), ord('Q')):
            return "quit"


# ─── Main ──────────────────────────────────────────────────────────────────────

def main(stdscr):
    stdscr.curs_set(0)

    pairs = {
        "accent":   color_pair(1),
        "title":    color_pair(2),
        "normal":   color_pair(3),
        "selected": color_pair(4),
        "min":      color_pair(5),
        "low":      color_pair(5),
        "mid":      color_pair(6),
        "high":     color_pair(7),
        "max":      color_pair(8),
        "border":   color_pair(9),
        "art":      color_pair(10),
    }

    stdscr.keypad(True)

    while True:
        choice = show_menu(stdscr, pairs)
        if choice is None:
            break

        label, sides, art_fn = choice

        if label == "Custom":
            sides = show_custom_config(stdscr, pairs)
            if sides is None:
                continue
            label = f"d{sides}"
            art_fn = lambda n, s=sides: custom_art(n, s)

        count = show_roll_config(stdscr, pairs, label)

        action = "again"
        while action == "again":
            action = show_roll_screen(stdscr, pairs, label, sides, art_fn, count)

        if action == "quit":
            break

    stdscr.clear()
    h, w = stdscr.getmaxyx()
    bye = [
        "  May your rolls be nat 20s!  ",
        "        🎲  Farewell!  🎲      ",
    ]
    for i, line in enumerate(bye):
        try:
            stdscr.addstr(h // 2 + i - 1, (w - len(line)) // 2, line,
                          pairs["title"] | A_BOLD)
        except ScreenError:
            pass
    stdscr.refresh()
    time.sleep(1.5)


def run():
    try:
        _wrapper(main)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[?25h")
        sys.stdout.flush()


if __name__ == "__main__":
    run()
