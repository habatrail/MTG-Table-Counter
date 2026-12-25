"""Desktop simulator for MTG-Table-Counter code.py.

Stubs the CircuitPython modules, runs code.py's loop with a fake clock, presses
buttons on a script, and saves 128x64 screenshots (scaled up) drawn with the
repo's real BDF fonts.

    python3 tools/desktop_sim.py . /tmp/mtg-sim   (needs Pillow; open /tmp/mtg-sim/index.html)
"""
import sys, types, io, os
from PIL import Image, ImageDraw, ImageFont, BdfFontFile

REPO, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

# ---- fonts ----
_fonts = {}
def pil_font(path):
    name = os.path.basename(path)
    if name not in _fonts:
        with open(os.path.join(REPO, name), "rb") as f:
            bdf = BdfFontFile.BdfFontFile(f)
        stem = os.path.join(OUT, name.replace(".bdf", ""))
        bdf.save(stem)
        _fonts[name] = ImageFont.load(stem + ".pil")
    return _fonts[name]

class FakeFont:
    def __init__(self, path): self.pil = pil_font(path)

# ---- clock ----
class Clock:
    t = 1000.0
clock = Clock()
import time as real_time
fake_time = types.ModuleType("time")
fake_time.monotonic = lambda: clock.t
def _sleep(s): clock.t += s
fake_time.sleep = _sleep

# ---- buttons ----
pressed = set()
class DIO:
    def __init__(self, pin): self.pin = pin; self.direction = None; self.pull = None
    @property
    def value(self): return self.pin not in pressed   # pull-up: pressed = False

digitalio = types.ModuleType("digitalio")
digitalio.DigitalInOut = DIO
digitalio.Direction = types.SimpleNamespace(INPUT="in")
digitalio.Pull = types.SimpleNamespace(UP="up")

board = types.ModuleType("board")
for n in ["D4", "D5", "D6", "D9", "D10", "D11", "D12", "D13", "A3", "SCL", "SDA"]:
    setattr(board, n, n)

battery = {"raw": 40000}   # ~4.0 V
class AIn:
    def __init__(self, pin): pass
    @property
    def value(self): return battery["raw"]
analogio = types.ModuleType("analogio"); analogio.AnalogIn = AIn

busio = types.ModuleType("busio"); busio.I2C = lambda *a: None
i2cdisplaybus = types.ModuleType("i2cdisplaybus"); i2cdisplaybus.I2CDisplayBus = lambda *a, **k: None

# ---- display ----
class Group(list): pass
class Bitmap:
    def __init__(self, w, h, n): self.w, self.h = w, h; self.px = {}
    def __setitem__(self, k, v): self.px[k] = v
class Palette(list):
    def __init__(self, n): super().__init__([0] * n)
class TileGrid:
    def __init__(self, bmp, pixel_shader, x=0, y=0): self.bmp, self.x, self.y = bmp, x, y
displayio = types.ModuleType("displayio")
displayio.Group, displayio.Bitmap, displayio.Palette, displayio.TileGrid = Group, Bitmap, Palette, TileGrid
displayio.release_displays = lambda: None

class Display:
    width, height = 128, 64
    root_group = None
SCREEN = Display()
ssd = types.ModuleType("adafruit_displayio_ssd1306")
ssd.SSD1306 = lambda *a, **k: SCREEN

class Label:
    """adafruit_display_text.label.Label: y is the vertical centre of the text."""
    def __init__(self, font, text="", color=0xFFFFFF, scale=1, x=0, y=0):
        self.font, self.text, self.scale, self.x, self.y = font, text, scale, x, y
        l, t, r, b = font.pil.getbbox(text) if text else (0, 0, 0, 0)
        self.bounding_box = (0, 0, r, b - t)
text_mod = types.ModuleType("adafruit_display_text"); label_mod = types.ModuleType("adafruit_display_text.label")
label_mod.Label = Label; text_mod.label = label_mod
bf = types.ModuleType("adafruit_bitmap_font"); bfm = types.ModuleType("adafruit_bitmap_font.bitmap_font")
bfm.load_font = FakeFont; bf.bitmap_font = bfm

for name, mod in {"time": fake_time, "digitalio": digitalio, "board": board, "analogio": analogio,
                  "busio": busio, "i2cdisplaybus": i2cdisplaybus, "displayio": displayio,
                  "adafruit_displayio_ssd1306": ssd, "adafruit_display_text": text_mod,
                  "adafruit_display_text.label": label_mod, "adafruit_bitmap_font": bf,
                  "adafruit_bitmap_font.bitmap_font": bfm, "terminalio": types.ModuleType("terminalio")}.items():
    sys.modules[name] = mod

def render(path):
    img = Image.new("1", (128, 64), 0)
    d = ImageDraw.Draw(img)
    for item in SCREEN.root_group or []:
        if isinstance(item, Label):
            f = item.font.pil
            l, t, r, b = f.getbbox(item.text) if item.text else (0, 0, 0, 0)
            txt = Image.new("1", (max(1, r), max(1, b)), 0)
            ImageDraw.Draw(txt).text((0, 0), item.text, font=f, fill=1)
            txt = txt.crop((0, t, max(1, r), max(t + 1, b)))
            if item.scale != 1:
                txt = txt.resize((txt.width * item.scale, txt.height * item.scale))
            img.paste(1, (item.x, item.y - txt.height // 2), txt)
        elif isinstance(item, TileGrid):
            for (x, y), v in item.bmp.px.items():
                if v: img.putpixel((item.x + x, item.y + y), 1)
    big = img.convert("RGB").resize((512, 256), Image.NEAREST)
    # OLED-blue tint
    big = Image.eval(big, lambda v: v)
    framed = Image.new("RGB", (532, 276), (40, 40, 40)); framed.paste(big, (10, 10))
    framed.save(path)

# ---- run code.py with a scripted session ----
src = open(os.path.join(REPO, "code.py")).read()
src = src.replace("/lib/adafruit_gfx/fonts/", "")
loop_at = src.index("while True:")
setup, loop_body = src[:loop_at], "check_button_presses()\nupdate_timers()\nupdate_display()\ntime.sleep(0.01)\n"
g = {"__name__": "__main__"}
exec(compile(setup, "code.py", "exec"), g)
step = compile(loop_body, "loop", "exec")

def run(seconds):
    end = clock.t + seconds
    while clock.t < end:
        exec(step, g)

PINS = {"B1": "D5", "B2": "D6", "B3": "D9", "B4": "D10", "B5": "D11", "B6": "D12", "B7": "D13", "page": "D4"}
def press(name):
    pressed.add(PINS[name]); run(0.05); pressed.discard(PINS[name]); run(0.3)

shots = []
def shot(name, note):
    p = os.path.join(OUT, f"{len(shots):02d}-{name}.png"); render(p); shots.append((p, note))

def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond: check.failed = True
check.failed = False

run(0.5); shot("menu", "Start: menu")
# CMD page, count up, page-button reset
press("B4"); press("page"); press("B1"); press("B1"); press("B3"); press("B5")
check((g["cmd1_counter"], g["cmd2_counter"], g["cmd3_counter"]) == (2, 1, 1), "CMD counters count up")
shot("cmd-before-reset", "CMD Counters after B1 B1 B3 B5")
press("page")
check((g["cmd1_counter"], g["cmd2_counter"], g["cmd3_counter"]) == (0, 0, 0), "page button resets CMD")
check(g["selected_page"] == "CMD Counters", "reset stays on the CMD page")
shot("cmd-after-reset", "After pressing page: all reset, still on CMD page")
press("B7"); check(g["selected_page"] is None, "B7 goes back to the menu")
# Speed page reset to 1
press("B4"); press("B4"); press("page"); press("B1"); press("B1")
check(g["speed_counter"] == 3, "speed counts up")
press("page"); check(g["speed_counter"] == 1, "page button resets speed to 1")
press("B7")
# Toxic starts at 0
check(g["infect_counter"] == 0, "toxic starts at 0")
# screen saver
run(14.0); check(not g["saver_on"], "no saver before 15 s")
run(1.5); check(g["saver_on"], "saver on after 15 s idle"); shot("saver-1", "Screen saver after 15 s idle")
first = g["saver_index"]
run(6.5); check(g["saver_index"] != first, "phrase changes after 6 s"); shot("saver-2", "Next phrase 6 s later")
g["saver_index"] = 1; g["display_dirty"] = True; run(0.1); shot("saver-trample", "Long phrase wraps")
before = (g["current_page_index"], g["selected_page"])
press("B4")
check(not g["saver_on"], "a button press wakes the screen")
check((g["current_page_index"], g["selected_page"]) == before, "the waking press doesn't act")
shot("woken", "Woken by B4: menu unchanged")
# sleep delay setting changes the saver
press("B3"); press("B3")
while g["pages"][g["current_page_index"]] != "Sleep Timer": press("B4")
press("page"); press("B1"); check(g["inactivity_timeout"] == 20, "Sleep Delay +5 s")
shot("sleep-delay", "Sleep Delay set to 20 s"); press("B7")
run(16.0); check(not g["saver_on"], "no saver at 16 s with 20 s delay")
run(5.0); check(g["saver_on"], "saver at 20 s with 20 s delay")
press("B1")
# battery page live + low battery flash
while g["pages"][g["current_page_index"]] != "Battery Voltage": press("B4")
press("page"); shot("battery-4v", "Battery page at 4.0 V")
battery["raw"] = 30000; run(1.2)
check("3.02V" in [getattr(i, "text", "") for i in SCREEN.root_group], "battery page updates live")
seen = set()
for _ in range(10):
    run(0.25); seen.add(any(isinstance(i, TileGrid) for i in SCREEN.root_group))
check(seen == {True, False}, "low-battery icon flashes")
run(0.3)
if not any(isinstance(i, TileGrid) for i in SCREEN.root_group): run(0.5)
shot("battery-low", "Low battery: live reading + flashing icon")

# gallery
with open(os.path.join(OUT, "index.html"), "w") as f:
    f.write("<html><body style='background:#222;color:#eee;font-family:sans-serif'><h2>MTG Table Counter simulator</h2>")
    for p, note in shots:
        f.write(f"<div style='display:inline-block;margin:8px'><img src='{os.path.basename(p)}'><br>{note}</div>")
    f.write("</body></html>")
print("FAILED" if check.failed else "ALL PASS", "-", len(shots), "shots in", OUT)
