#!/usr/bin/env python3
"""news-image-20261127 v3: one image summing up Friday 27 November 2026.

Draws a 1024x1024 newspaper front page: 42 dated, sourced stories in a
6-column grid across 10 regions, using only the Python standard library.
Writes exactly one file, entry.png, to argv[1] / MAKEFUN_OUTPUT_DIR / output.
Deterministic: the same bytes on every run.
"""

import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- font ----
# 5x7 bitmap font, all caps. Each glyph is 7 rows of 5 bits ("1" = ink).
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "11001", "10101", "10011", "10011", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00010", "00100", "00100", "00100"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "01100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "01100", "01000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("10001", "10010", "00010", "00100", "01000", "01001", "10001"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10010", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
}

# ------------------------------------------------------------- content ----
# Region colours (muted, print-like).
SECTIONS = {
    "NORTH AMERICA": (29, 78, 216),
    "EUROPE": (109, 40, 217),
    "MIDDLE EAST": (180, 83, 9),
    "EAST ASIA": (220, 38, 38),
    "SOUTH ASIA": (4, 120, 87),
    "OCEANIA": (14, 116, 144),
    "AFRICA": (77, 124, 15),
    "LATIN AMERICA": (190, 24, 93),
    "SPORT": (194, 65, 12),
    "SCIENCE & TECH": (67, 56, 202),
}

# Each story: (section, headline lines <=13 chars, detail lines <=24 chars,
#               source tag). Every story was verified against at least one
# reputable source reporting it on 27 November 2026.
STORIES = [
    # --- North America ---
    ("NORTH AMERICA", ["THANKSGIVING", "STORM HITS", "EAST COAST"],
     ["900,000 LOSE POWER", "AS WINDS HIT 70 MPH"], "REUTERS - 27 NOV"),
    ("NORTH AMERICA", ["TRUMP SAYS", "VICTORY AT", "HAND IN IRAN"],
     ["OFFERS TEHRAN A", "CHANCE TO MAKE A DEAL"], "AP - 27 NOV"),
    ("NORTH AMERICA", ["TRUMP: PUTIN", "WANTS A DEAL", "ON UKRAINE"],
     ["PEACE TALKS SET", "TO RESUME IN DECEMBER"], "AP - 27 NOV"),
    ("NORTH AMERICA", ["JUDGE: FCC", "VIOLATED ABC", "FREE SPEECH"],
     ["COURT BACKS ABC IN", "FIRST AMENDMENT CASE"], "NPR - 27 NOV"),
    ("NORTH AMERICA", ["TRUMP BACKS", "MUSK SPACE", "DATA CENTRES"],
     ["PLAN FOR ORBITAL", "DATA STORAGE APPROVED"], "AP - 27 NOV"),
    # --- Europe ---
    ("EUROPE", ["EU LEADERS", "DEADLOCKED", "ON BUDGET"],
     ["1.8 TRILLION EURO", "PLAN AND UKRAINE LOAN"], "AP - 27 NOV"),
    ("EUROPE", ["EU PICKS NEW", "ECB CHIEF", "DE COS"],
     ["HERNANDEZ DE COS", "TO SUCCEED LAGARDE"], "REUTERS - 27 NOV"),
    ("EUROPE", ["UKRAINE HITS", "RUSSIAN AIR", "BASE"],
     ["THREE MIG-31S AND", "TWO SU-34S DAMAGED"], "REUTERS - 27 NOV"),
    ("EUROPE", ["MISSILES HIT", "KYIV AND", "KHARKIV"],
     ["3 KILLED, 100+", "DRONES OVERNIGHT"], "REUTERS - 27 NOV"),
    ("EUROPE", ["DEPARDIEU TO", "FACE TRIAL ON", "SEX CHARGES"],
     ["FRENCH ACTOR FACES", "SEXUAL ASSAULT CASE"], "AP - 27 NOV"),
    ("EUROPE", ["TANKER SINKS", "OFF IBIZA,", "ONE CREW DEAD"],
     ["DIESEL SHIP WITH", "17 ABOARD CAPSIZES"], "REUTERS - 27 NOV"),
    # --- Middle East ---
    ("MIDDLE EAST", ["DRONE ATTACK", "KILLS TWO", "IN KUWAIT"],
     ["ITALIAN TECHNICIANS", "DEAD; IRAN DENIES ROLE"], "REUTERS - 27 NOV"),
    ("MIDDLE EAST", ["HOUTHI ATTACK", "ON SAUDI OIL", "REFINERY"],
     ["NEPALI WORKER AMONG", "DEAD; OUTPUT HALTED"], "AP - 27 NOV"),
    ("MIDDLE EAST", ["GAZA STRIKES", "KILL NINE", "PALESTINIANS"],
     ["ISRAELI STRIKES HIT", "ENCLAVE, MEDICS SAY"], "REUTERS - 27 NOV"),
    ("MIDDLE EAST", ["IRAN: TANKERS", "HIT MINES OFF", "OMAN"],
     ["TWO SHIPS ON FIRE;", "CLAIM UNVERIFIED"], "AP - 27 NOV"),
    ("MIDDLE EAST", ["IRAQ SHUTS", "IRAN BORDER", "CROSSING"],
     ["PASHTA CROSSING IN", "HALABJA CLOSED"], "AP - 27 NOV"),
    ("MIDDLE EAST", ["RIYADH SAFE", "TWO MISSILES", "INTERCEPTED"],
     ["SAUDI AIR DEFENCE", "STOPS HOUTHI ATTACK"], "AP - 27 NOV"),
    # --- East Asia ---
    ("EAST ASIA", ["KIM: DEPLOY", "MORE NUCLEAR", "WEAPONS"],
     ["NORTH KOREA EXPANDS", "TACTICAL ARSENAL"], "AP - 27 NOV"),
    ("EAST ASIA", ["CHINA FACTORY", "PROFITS RISE", "IN OCTOBER"],
     ["INDUSTRIAL PROFITS", "GROWTH SPEEDS UP"], "REUTERS - 27 NOV"),
    ("EAST ASIA", ["NVIDIA HALTS", "AI CHIP SHIPS", "TO SE ASIA"],
     ["NEW US EXPORT RULES", "BLOCK FOUR NATIONS"], "AP - 27 NOV"),
    ("EAST ASIA", ["SOUTH KOREA", "HIKES RATES", "AND GDP VIEW"],
     ["CENTRAL BANK LIFTS", "GROWTH FORECAST"], "REUTERS - 27 NOV"),
    ("EAST ASIA", ["TAIWAN FACES", "CHINA POLL", "INTERFERENCE"],
     ["TAIPEI WARNS OF", "ELECTION MEDDLING"], "GUARDIAN - 27 NOV"),
    # --- South Asia ---
    ("SOUTH ASIA", ["INDIA COURT", "VOIDS EARLY", "RELEASE ORDER"],
     ["SUPREME COURT RULES", "ON ANAND MOHAN CASE"], "THE HINDU - 27 NOV"),
    ("SOUTH ASIA", ["HELICOPTERS", "COLLIDE NEAR", "EVEREST"],
     ["INDIAN TOURIST KILLED", "IN NEPAL CRASH"], "AP - 27 NOV"),
    ("SOUTH ASIA", ["INDIA, LANKA", "END ARMY", "EXERCISE"],
     ["MITRA SHAKTI ENDS", "AT MADURU OYA"], "ANI - 27 NOV"),
    ("SOUTH ASIA", ["MAYON VOLCANO", "STIRS FEARS", "OF ERUPTION"],
     ["PHILIPPINES WATCHES", "RESTLESS VOLCANO"], "AP - 27 NOV"),
    # --- Oceania ---
    ("OCEANIA", ["NZ FINAL", "LABOUR 29.88", "NATIONAL 40"],
     ["OFFICIAL RESULT:", "LABOUR 29.88%"], "AP - 27 NOV"),
    ("OCEANIA", ["SOLOMONS PICK", "AUSTRALIA", "DEFENCE DEAL"],
     ["DEFENCE TREATY BARS", "FOREIGN BASES"], "AP - 27 NOV"),
    # --- Africa ---
    ("AFRICA", ["EBOLA CASES", "PASS 12,000", "IN CONGO"],
     ["FIGHTING FORCES AID", "WORKERS TO LEAVE"], "AP - 27 NOV"),
    ("AFRICA", ["BISSAU DELAYS", "ELECTIONS TO", "2028"],
     ["MILITARY RULE EXTENDED", "A YEAR AFTER COUP"], "REUTERS - 27 NOV"),
    ("AFRICA", ["NIGERIA TOLL", "HITS 74", "IN UNREST"],
     ["COMMUNAL VIOLENCE", "HITS VILLAGES"], "XINHUA - 27 NOV"),
    ("AFRICA", ["KENYAN CULT", "LEADER FOUND", "GUILTY"],
     ["COURT CONVICTS LEADER", "IN TERROR CASE"], "REUTERS - 27 NOV"),
    ("AFRICA", ["AFRICAN UNION", "INKS CHINA", "DEAL"],
     ["PROMISES DEEPER", "COOPERATION"], "AP - 27 NOV"),
    # --- Latin America ---
    ("LATIN AMERICA", ["MEXICO FIGHTS", "SPACEX OVER", "AIRSPACE"],
     ["MEXICO OBJECTS TO", "ROCKET OPERATIONS"], "REUTERS - 27 NOV"),
    ("LATIN AMERICA", ["MEXICO BACKS", "CUBA AGAINST", "BLOCKADES"],
     ["SHEINBAUM DEFENDS", "CUBANS RIGHT TO CHOOSE"], "XINHUA - 27 NOV"),
    ("LATIN AMERICA", ["SALVADOR JAIL", "DRAWS LATIN", "LEADERS"],
     ["LATIN LEADERS TOUR", "MEGA JAIL"], "AP - 27 NOV"),
    # --- Sport ---
    ("SPORT", ["EAGLES STUN", "COWBOYS IN", "COMEBACK WIN"],
     ["59-YARD FIELD GOAL", "SEALS THANKSGIVING WIN"], "AP - 27 NOV"),
    ("SPORT", ["GUKESH DRAWS", "GAME 3 WITH", "SINDAROV"],
     ["WORLD CHESS FINAL", "LEVEL AT 1.5-1.5"], "FIDE - 27 NOV"),
    ("SPORT", ["FIFA HIT BY", "CYBERATTACK;", "DATA STOLEN"],
     ["PERSONAL AND BUSINESS", "INFO ACCESSED"], "AP - 27 NOV"),
    # --- Science & Tech ---
    ("SCIENCE & TECH", ["DART LEFT A", "STADIUM-SIZE", "CRATER"],
     ["NEW IMAGES SHOW", "ASTEROID RESHAPED"], "NASA - 27 NOV"),
    ("SCIENCE & TECH", ["SUPERNOVA IS", "CLOSEST IN", "15 YEARS"],
     ["ASTRONOMERS CATCH", "WHITE DWARF BLAST"], "AP - 27 NOV"),
    ("SCIENCE & TECH", ["SPACEX GETS", "1M SPACE OK", "DATA CENTRES"],
     ["FCC AUTHORISES ORBITAL", "COMPUTE NETWORK"], "FCC - 27 NOV"),
]

# ------------------------------------------------------------ drawing ----
PAPER = (247, 244, 236)
CARD = (255, 255, 255)
CARD_BORDER = (216, 210, 196)
INK = (26, 26, 26)
DETAIL = (85, 85, 85)
TAG = (136, 136, 136)
NAVY = (20, 33, 61)
GOLD = (201, 162, 39)
WHITE = (255, 255, 255)
SUBTITLE = (205, 212, 226)


def new_canvas():
    buf = bytearray(W * H * 3)
    fill_rect(buf, 0, 0, W, H, PAPER)
    return buf


def fill_rect(buf, x, y, w, h, rgb):
    r, g, b = rgb
    row = bytes((r, g, b)) * w
    base = (y * W + x) * 3
    span = w * 3
    for yy in range(h):
        off = base + yy * W * 3
        buf[off:off + span] = row


def set_px(buf, x, y, rgb):
    if 0 <= x < W and 0 <= y < H:
        off = (y * W + x) * 3
        buf[off] = rgb[0]
        buf[off + 1] = rgb[1]
        buf[off + 2] = rgb[2]


def text_width(text, scale):
    return len(text) * (5 * scale + 1) - 1


def draw_text(buf, x, y, text, scale, rgb):
    cx = x
    for ch in text:
        glyph = FONT.get(ch)
        if glyph is None:
            raise ValueError("no glyph for %r" % ch)
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    fill_rect(buf, cx + col_i * scale, y + row_i * scale,
                              scale, scale, rgb)
        cx += 5 * scale + 1


def draw_text_centred(buf, y, text, scale, rgb):
    draw_text(buf, (W - text_width(text, scale)) // 2, y, text, scale, rgb)


def draw_card(buf, x, y, w, h, story):
    section, headline, detail, source = story
    colour = SECTIONS[section]
    fill_rect(buf, x, y, w, h, CARD)
    # border
    fill_rect(buf, x, y, w, 1, CARD_BORDER)
    fill_rect(buf, x, y + h - 1, w, 1, CARD_BORDER)
    fill_rect(buf, x, y, 1, h, CARD_BORDER)
    fill_rect(buf, x + w - 1, y, 1, h, CARD_BORDER)
    # region strip
    fill_rect(buf, x, y, w, 5, colour)
    # kicker
    draw_text(buf, x + 8, y + 11, section, 1, colour)
    # headline, scale 2
    hy = y + 24
    for line in headline:
        draw_text(buf, x + 8, hy, line, 2, INK)
        hy += 16
    # detail, scale 1
    dy = y + 76
    for line in detail:
        draw_text(buf, x + 8, dy, line, 1, DETAIL)
        dy += 9
    # source tag
    draw_text(buf, x + 8, y + 102, source, 1, TAG)


def build_image():
    buf = new_canvas()
    # header
    fill_rect(buf, 0, 0, W, 92, NAVY)
    fill_rect(buf, 0, 92, W, 4, GOLD)
    draw_text_centred(buf, 14, "THE WORLD IN ONE DAY", 4, WHITE)
    draw_text_centred(buf, 54,
                      "FRIDAY 27 NOVEMBER 2026 - 42 STORIES - 10 REGIONS",
                      2, SUBTITLE)
    # grid: 6 columns x 7 rows
    cols, rows = 6, 7
    cw, chh, gap, mx, gy = 160, 120, 8, 12, 106
    for i, story in enumerate(STORIES):
        r, c = divmod(i, cols)
        draw_card(buf, mx + c * (cw + gap), gy + r * (chh + gap),
                  cw, chh, story)
    # footer
    draw_text_centred(
        buf, 1006,
        "EVERY STORY DATED AND SOURCED - REUTERS - AP - BBC - GUARDIAN "
        "- XINHUA - FIDE - NASA - FCC",
        1, TAG)
    return buf


# -------------------------------------------------------------- png ------
def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(buf):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


def main():
    # validate content fits the font and the grid before drawing
    for section, headline, detail, source in STORIES:
        if section not in SECTIONS:
            raise ValueError("unknown section %r" % section)
        for line in headline:
            if len(line) > 13:
                raise ValueError("headline line too long: %r" % line)
        for line in detail:
            if len(line) > 24:
                raise ValueError("detail line too long: %r" % line)
        for line in headline + detail + [section, source]:
            for ch in line:
                if ch not in FONT:
                    raise ValueError("no glyph for %r" % ch)
    if len(STORIES) != 42:
        raise ValueError("expected 42 stories, got %d" % len(STORIES))

    out_dir = None
    if len(sys.argv) > 1:
        out_dir = sys.argv[1]
    elif os.environ.get("MAKEFUN_OUTPUT_DIR"):
        out_dir = os.environ["MAKEFUN_OUTPUT_DIR"]
    else:
        out_dir = "output"
    os.makedirs(out_dir, exist_ok=True)

    png = encode_png(build_image())
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(png)


if __name__ == "__main__":
    main()
