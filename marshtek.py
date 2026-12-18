#!/usr/bin/env python3
"""Marstek Venus E: консоль-дашборд. Демо-дані, без залежностей.

  python3 marstek_console.py             запуск, вихід Ctrl+C
  python3 marstek_console.py --no-color  без кольорів
  python3 marstek_console.py --once      один кадр (для перевірки)
  python3 marstek_console.py --once --size=80x24
Працює у вікні від 64 x 24.
  + / -         підігнати форму кільця, якщо воно овальне
  --aspect=2.0  те саме при запуску (висота / ширина клітинки терміналу)
"""
import math
import random
import re
import shutil
import sys
import time

CAP = 5.12
COLOR = "--no-color" not in sys.argv
ASPECT = float(next((a.split("=")[1] for a in sys.argv if a.startswith("--aspect=")), 1.95))
ANSI = re.compile(r"\x1b\[[0-9;]*m")
MIN_COLS, MIN_ROWS = 64, 24
MAX_W = 78
_t = time.localtime()
NOW = _t.tm_hour + _t.tm_min / 60


# ---------- оформлення ----------
def rgb(c, t):
    if not COLOR:
        return t
    return f"\x1b[38;2;{c[0]};{c[1]};{c[2]}m{t}\x1b[39m"


GREEN, RED, YELLOW, GRAY, WHITE = (140, 214, 130), (246, 132, 126), (240, 214, 120), (140, 142, 152), (232, 232, 236)
CYAN = (120, 204, 224)
TRACK, BORDER = (62, 64, 74), (84, 88, 102)


def bold(t):
    return f"\x1b[1m{t}\x1b[22m"


def green(t): return rgb(GREEN, t)
def gray(t): return rgb(GRAY, t)


def vlen(s):
    return len(ANSI.sub("", s))


def pad(s, w):
    return s + " " * max(0, w - vlen(s))


def fmt1(v):
    return f"{v:.1f}".replace(".", ",")


def hm(t):
    h, m = int(t), round(t % 1 * 60)
    if m == 60:
        h, m = h + 1, 0
    return f"{h} год {m} хв" if h else f"{m} хв"


def clock(h):
    h %= 24
    return f"{int(h):02d}:{round(h % 1 * 60) % 60:02d}"


def dimc(c):
    return tuple(int(x * .45) for x in c)


def cbar(frac, n, color):
    k = int(round(max(0, min(1, frac)) * n))
    return rgb(color, "▰" * k) + rgb(TRACK, "▱" * (n - k))


def box(title, lines, w, color=BORDER):
    """Рамка із заокругленими кутами; ширина w, поля по 1 пробілу."""
    inner = w - 2
    c = lambda t: rgb(color, t)
    top = c("╭─ ") + bold(gray(title)) + c(" " + "─" * max(0, inner - 3 - vlen(title)) + "╮")
    body = [c("│") + " " + pad(l, w - 4) + " " + c("│") for l in lines]
    return [top] + body + [c("╰" + "─" * inner + "╯")]


# ---------- демо-модель ----------
def solar(h):
    return 0 if h < 6.5 or h > 18.5 else 3.3 * math.sin(math.pi * (h - 6.5) / 12) ** 2


def load(h):
    return (.32 + .55 * math.exp(-(h - 8) ** 2 / 2) + .4 * math.exp(-(h - 13) ** 2 / 3)
            + 1.0 * math.exp(-(h - 19.5) ** 2 / 3))


# стани: charge — сонце заряджає, batt — дім від батареї, grid — з мережі, full — повна
SC = {"charge": GREEN, "full": CYAN, "batt": YELLOW, "grid": RED}
GLYPH = {"charge": "▓", "full": "█", "batt": "▒", "grid": "░"}      # для --no-color
LEGEND = [("charge", "заряджається"), ("batt", "від батареї"), ("grid", "з мережі"), ("full", "повна")]

soc_ = 34.0
GEN = CON = IMP_ = 0.0
STEPS = []          # стан кожні 30 хв за всю добу (0..47)
SOC_NOW = soc_
for i in range(48):
    h = i / 2
    net = solar(h) - load(h)
    if net < 0 and soc_ <= 8.01:
        st = "grid"
    elif net < 0:
        st = "batt"
    elif soc_ >= 99.5:
        st = "full"
    else:
        st = "charge"
    STEPS.append(st)
    if h < NOW:
        if st == "grid":
            IMP_ += -net * .5
        GEN += solar(h) * .5
        CON += load(h) * .5
        SOC_NOW = soc_
    soc_ = max(8, min(100, soc_ + net * .5 / CAP * 100 * .95))
    if h < NOW:
        SOC_NOW = soc_
CUR_S, CUR_L = solar(NOW) * 1000, load(NOW) * 1000
IMP = IMP_


class Live:
    sv = SOC_NOW
    last = (CUR_S, CUR_L, 0, 0)

    def tick(self):
        s = max(0, CUR_S + random.uniform(-80, 80))
        h = max(150, CUR_L + random.uniform(-60, 60))
        net = s - h
        b, g = round(net), 0
        if self.sv >= 99.5 and net > 0:
            b = 0
        if net < 0 and self.sv <= 8:
            b, g = 0, round(h - s)
        self.sv = max(8, min(100, self.sv + b / 1000 * (3 / 3600) / CAP * 100))
        self.last = (s, h, b, g)


# ---------- кільцева діаграма з блоків ----------
def rc(rows):
    """Скільки колонок потрібно, щоб кільце заввишки rows рядків було круглим."""
    return max(4, round(rows * ASPECT))


QUAD = [" ", "▘", "▝", "▀", "▖", "▌", "▞", "▛", "▗", "▚", "▐", "▜", "▄", "▙", "▟", "█"]


def _dist(u, v):
    u, v = u or (0, 0, 0), v or (0, 0, 0)
    return sum(abs(p - q) for p, q in zip(u, v))


def quad_char(q):
    """q = [лівий верх, правий верх, лівий низ, правий низ]; None — порожньо, інакше колір."""
    if not COLOR:
        return QUAD[sum(1 << i for i, v in enumerate(q) if v is not None)]
    vals = sorted(set(q), key=lambda v: -q.count(v))
    if len(vals) == 1:
        return " " if vals[0] is None else rgb(vals[0], "█")
    fg, bg = vals[0], vals[1]
    if fg is None:
        fg, bg = bg, fg
    mask = 0
    for i, v in enumerate(q):
        if v == fg or (v != bg and _dist(v, fg) <= _dist(v, bg)):
            mask |= 1 << i
    ch = QUAD[mask]
    if bg is None:
        return rgb(fg, ch)
    return f"\x1b[38;2;{fg[0]};{fg[1]};{fg[2]};48;2;{bg[0]};{bg[1]};{bg[2]}m{ch}\x1b[39;49m"


def ring(cols, rows, thick, segs):
    """Кільце з блоків: 2x2 «пікселі» в клітинці. segs: [(від, до, колір)] за годинниковою від верху."""
    A = ASPECT
    cx, cy = cols / 2, rows * A / 2
    R = min(cx, cy) - .1
    r0 = R - thick
    W, H = cols * 2, rows * 2
    px = [[None] * W for _ in range(H)]
    for py in range(H):
        for pxx in range(W):
            hit = 0
            for i in (.25, .75):
                for j in (.25, .75):
                    if r0 <= math.hypot((pxx + i) / 2 - cx, (py + j) / 2 * A - cy) <= R:
                        hit += 1
            if hit < 2:
                continue
            x, y = (pxx + .5) / 2, (py + .5) / 2 * A
            f = (math.atan2(x - cx, -(y - cy)) / (2 * math.pi)) % 1
            col = TRACK
            for s0, s1, c in segs:
                if s0 <= f < s1:
                    col = c
                    break
            if col == TRACK and not COLOR and (pxx + py) % 2:
                continue
            px[py][pxx] = col
    return [[quad_char([px[2 * r][2 * c], px[2 * r][2 * c + 1], px[2 * r + 1][2 * c], px[2 * r + 1][2 * c + 1]])
             for c in range(cols)] for r in range(rows)]


def put(cells, r, text, style=None):
    c0 = (len(cells[r]) - len(text)) // 2
    for i, ch in enumerate(text):
        cells[r][c0 + i] = style(ch) if style else ch


# ---------- панелі ----------
def panel_status(lv, W):
    s, h, b, g = lv.last
    sv = lv.sv
    kwh = sv / 100 * CAP
    if g > 0:
        head, ct = "ДІМ БЕРЕ СТРУМ З МЕРЕЖІ", RED
        cap_l, cap_v = "Батарея майже порожня", ""
    elif b > 20:
        t = (CAP - kwh) / (b / 1000)
        head, ct = "СОНЦЕ ЗАРЯДЖАЄ БАТАРЕЮ", GREEN
        cap_l, cap_v = "Буде повна через", f"{hm(t)}  (о {clock(NOW + t)})"
    elif b < -20:
        t = max(0, kwh - .4) / (-b / 1000)
        head, ct = "ДІМ ВІД БАТАРЕЇ", YELLOW
        cap_l, cap_v = "Вистачить на", f"{hm(t)}  (до {clock(NOW + t)})"
    elif sv >= 99:
        head, ct = "БАТАРЕЯ ПОВНА", GREEN
        cap_l, cap_v = "Дім живиться від сонця", ""
    else:
        head, ct = "ДІМ ВІД СОНЦЯ", GREEN
        cap_l, cap_v = "Батарея тримає заряд", ""

    sc = GREEN if sv > 25 else (YELLOW if sv > 12 else RED)
    rows = 8
    big = ring(rc(rows), rows, 1.8, [(0, max(0.001, sv / 100) * .9999, sc)])
    put(big, 3, f"{round(sv)} %", bold)
    put(big, 4, "заряд", gray)

    def tot(color, name, val):
        return rgb(color, "●") + " " + name.ljust(11) + bold(fmt1(val)) + gray(" кВт·год")

    txt = [rgb(ct, "●") + " " + rgb(ct, bold(head)),
           gray(cap_l),
           bold(cap_v) if cap_v else "",
           gray(f"{fmt1(kwh)} з 5,12 кВт·год"),
           gray("СЬОГОДНІ"),
           tot(YELLOW, "Генерація", GEN),
           tot(WHITE, "Споживання", CON),
           tot(RED, "З мережі", IMP)]
    lines = ["".join(big[r]) + "   " + txt[r] for r in range(rows)]
    return box("Стан", lines, W, dimc(ct) if COLOR else BORDER)


def panel_cards(lv, W):
    s, h, b, g = lv.last
    bsign = "+" if b > 20 else ("-" if b < -20 else "")
    bsub = "заряджає" if b > 20 else ("віддає" if b < -20 else "очікує")
    cards = [
        ("Сонце", f"{round(s)}", "Вт", s / 3500, YELLOW, f"{round(min(1, s / 3500) * 100)} % піку"),
        ("Дім", f"{round(h)}", "Вт", h / 3500, WHITE, "споживання"),
        ("Батарея", f"{bsign}{abs(round(b))}", "Вт", abs(b) / 2500, GREEN if b > 20 else YELLOW, bsub),
        ("Мережа", f"{round(g)}", "Вт", g / 3500, RED, "імпорт" if g > 0 else "не задіяна"),
    ]
    gap = 1
    base, extra = divmod(W - gap * 3, 4)
    widths = [base + (1 if i < extra else 0) for i in range(4)]
    boxes = []
    for (name, val, unit, fr, c, sub), w in zip(cards, widths):
        lines = [rgb(c, bold(val)) + gray(" " + unit), cbar(fr, w - 4, c), gray(sub)]
        boxes.append(box(name, lines, w))
    return [" ".join(bx[r] for bx in boxes) for r in range(len(boxes[0]))]


def panel_day(W):
    CW = W - 4
    SP = "▁▂▃▄▅▆▇█"
    now_c = min(CW - 1, int(NOW / 24 * CW))
    spark, strip = [], []
    for c in range(CW):
        h = (c + .5) / CW * 24
        past = h < NOW
        v = solar(h) / 3.3
        spark.append(rgb(YELLOW if past else dimc(YELLOW), SP[int(round(v * 7))]) if v > .03 else " ")
        st = STEPS[min(47, int(h * 2))]
        if c == now_c:
            strip.append(bold(rgb(WHITE, "█" if COLOR else "┃")))
        else:
            strip.append(rgb(SC[st] if past else dimc(SC[st]), "█" if COLOR else GLYPH[st]))
    axis = [" "] * CW
    for hh in (0, 6, 12, 18, 24):
        lab = f"{hh:02d}"
        pos = max(0, min(CW - 2, round(hh / 24 * CW) - 1))
        axis[pos:pos + 2] = list(lab)
    legend = "  ".join(rgb(SC[k], "█" if COLOR else GLYPH[k]) + " " + gray(n) for k, n in LEGEND)
    return box("Доба", ["".join(spark), "".join(strip), gray("".join(axis)), legend], W)


def build(lv, W):
    right = gray(clock(NOW))
    left = green("●") + " " + bold("Marstek Venus E") + gray("  ·  демо-дані")
    head = pad(left, W - vlen(right)) + right
    foot = gray("+ / −  форма кільця     Ctrl+C  вихід")
    return [head] + panel_status(lv, W) + panel_cards(lv, W) + panel_day(W) + [foot]


def frame(lv, cols, rows):
    if cols < MIN_COLS:
        return None
    lines = build(lv, min(cols - 4, MAX_W))
    if len(lines) > rows:
        return None
    return ["  " + x + "\x1b[K" for x in lines]


def poll_key():
    try:
        import msvcrt
        return msvcrt.getwch() if msvcrt.kbhit() else None
    except ImportError:
        import select
        return sys.stdin.read(1) if select.select([sys.stdin], [], [], 0)[0] else None


def too_small(cols, rows):
    return "\n".join(["Вікно замале.", f"Зараз {cols} x {rows}, потрібно хоча б {MIN_COLS} x {MIN_ROWS}.",
                      "Збільште вікно або зменште шрифт (Ctrl + мінус)."])


def main():
    global ASPECT
    lv = Live()
    forced = next((a.split("=")[1] for a in sys.argv if a.startswith("--size=")), None)
    if "--once" in sys.argv:
        size = tuple(int(x) for x in forced.split("x")) if forced else tuple(shutil.get_terminal_size((80, 40)))
        fr = frame(lv, *size)
        print("\n".join(fr) if fr else too_small(*size))
        return
    old_tty = None
    try:
        import termios, tty
        old_tty = termios.tcgetattr(sys.stdin)
        tty.setcbreak(sys.stdin)
    except Exception:
        pass
    sys.stdout.write("\x1b[?1049h\x1b[?25l")
    last, n = None, 0
    try:
        while True:
            size = tuple(shutil.get_terminal_size())
            dirty = False
            if size != last:
                sys.stdout.write("\x1b[2J")
                last, dirty = size, True
            if n % 3 == 0:
                lv.tick()
                dirty = True
            if dirty:
                fr = frame(lv, *size)
                sys.stdout.write("\x1b[H" + ("\n".join(fr) if fr else too_small(*size)))
                sys.stdout.flush()
            for _ in range(10):
                time.sleep(.1)
                k = poll_key()
                if k in ("+", "=", "]", "-", "_", "["):
                    ASPECT = round(max(1.2, min(3.0, ASPECT + (.05 if k in "+=]" else -.05))), 2)
                    last = None
                    break
            n += 1
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        if old_tty is not None:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_tty)


if __name__ == "__main__":
    main()