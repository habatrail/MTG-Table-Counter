# MTG Table Counter

A handheld tabletop companion for Magic: The Gathering and other card games. It tracks the counters that are a pain to keep on dice or paper: energy, commander damage, poison and speed. It's built on an Adafruit Feather RP2040 running CircuitPython, with a 128×64 OLED, eight buttons and battery power, all on a custom PCB.

## Pages

Use the menu to pick a page:

| Page | Tracks | Buttons |
|---|---|---|
| **Joules** | Energy counters | B1 +1, B2 −1, B3 +2, B4 −2, B5 +3, B6 reset |
| **CMD Counters** | Commander damage from three opponents | B1/B2 opponent 1 ±1, B3/B4 opponent 2 ±1, B5/B6 opponent 3 ±1 |
| **Toxic** | Poison counters (0–10; shows **COMPLEATED** at 10) | B1 +1, B2 −1, B6 reset |
| **Speed** | Speed 1–4 (shows **MAX SPEED** at 4) | B1 +1, B2 −1 |
| **Battery** | Battery voltage, updated every second | — |
| **Sleep Delay** | How long before the screen saver starts, 5–300 s (default 15 s) | B1 +5 s, B2 −5 s |

**Navigating:** in the menu, B3 and B4 scroll and the **page** button opens the highlighted page. Inside a page, **B7** goes back to the menu.

**Resetting:** inside a counter page, press the **page** button to reset it. Joules, CMD and Toxic go to 0, and Speed goes back to 1.

**Screen saver:** after the Sleep Delay time with no button presses, the screen shows table-talk phrases ("I'll pay the two", "You know you don't have to assign the trample damage"...). A new phrase appears every 6 seconds, each at a random spot so the OLED doesn't burn in. Any button wakes the screen, and that press doesn't change anything. To add your own phrases, edit the `SAVER_PHRASES` list near the top of `code.py`.

When the battery drops below 3.3 V, a battery icon flashes in the top right corner.

## Hardware

- Adafruit Feather RP2040
- SSD1306 128×64 OLED over I²C (address `0x3C`)
- 8 buttons wired to ground, using the internal pull-ups:

| Button | Pin |
|---|---|
| B1 | D5 |
| B2 | D6 |
| B3 | D9 |
| B4 | D10 |
| B5 | D11 |
| B6 | D12 |
| B7 | D13 |
| page | D4 |

- A LiPo battery. Its voltage is read on **A3** through a ÷2 divider.

## Files

| File | What it is |
|---|---|
| `code.py` | **Current firmware.** Copy it to the board as-is. |
| `2025_19_5_primary_code.py` | Older version from 2025-05-19 (no Sleep Delay page; uses the older `displayio.I2CDisplay` API) |
| `MTG Counter RP2040.kicad_sch` | KiCad schematic |
| `MTG Counter RP2040 MK3 corrected traces.kicad_pcb` | KiCad PCB layout (MK3, with corrected traces) |
| `MTG Counter RP2040 model.step` | 3D model of the finished board, roughly accurate, for designing a case |
| `*.bdf` | Bitmap fonts converted with FontForge. They're small files, so they suit the Feather. |
| `tools/desktop_sim.py` | Runs `code.py` on a computer with fake buttons and screen, checks the controls and saves screenshots. Run `python3 tools/desktop_sim.py . /tmp/mtg-sim` (needs Pillow), then open `/tmp/mtg-sim/index.html`. |

## Setup

1. Install CircuitPython on the Feather RP2040.
2. From the Adafruit library bundle, copy `adafruit_display_text`, `adafruit_displayio_ssd1306` and `adafruit_bitmap_font` into `lib/`.
3. Copy the fonts to `lib/adafruit_gfx/fonts/` on the board. The code loads `NokiaCellphoneFC-Small-8.bdf` (menu) and `GallaeciaForte-16.bdf` (pages).
4. Copy `code.py` to the root of the board.
