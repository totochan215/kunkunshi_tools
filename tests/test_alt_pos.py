"""Tests de la m\u00e9tadonn\u00e9e @alt_pos right|left (d\u00e9faut right) : position des
alt\u00e9rations \u266f/\u266d (et formes non canoniques #, b, \uff03 normalis\u00e9es) par
rapport au kandokoro \u2014 \u00e0 droite (d\u00e9faut, haut-droite) ou \u00e0 gauche (haut-gauche).

Impl\u00e9mentation : 'alt_pos' dans META_KEYS + opts (kkml2svg.py), branche
'corner': 'top-left' sym\u00e9trique de _tech_char_pos (tx = cx \u2212 box_w/2 \u2212
note_fs*dx, m\u00eame ty), surcharge du tech map \u266f/\u266d dans render_cell quand
@alt_pos left, et tspan avant le kanji dans _note_svg (cas \u5c3a\u266f non d\u00e9compos\u00e9).
Valeur invalide = WARNING + d\u00e9faut right. Aucun impact sur les hauteurs
(player/MIDI) ni sur les rendus par d\u00e9faut (goldens inchang\u00e9s).

Usage :
    python3 tests/test_alt_pos.py
"""
import contextlib
import io
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import kkml2svg as k

SHARP, FLAT, FW_SHARP = chr(0x266F), chr(0x266D), chr(0xFF03)
GO, SHI4, GO5, SHAKU = chr(0x5408), chr(0x56DB), chr(0x4E94), chr(0x5C3A)


def render(src, layout="vertical"):
    with contextlib.redirect_stderr(io.StringIO()):
        return "\n".join(k.render_svg(k.parse_kkml(src), layout=layout))


def texts(svg):
    out = []
    for a, t in re.findall(r'<text\b([^>]*)>([^<]*)</text>', svg):
        mx, my = re.search(r'x="([\d.]+)"', a), re.search(r'y="([\d.]+)"', a)
        if mx and my:
            out.append((float(mx.group(1)), float(my.group(1)), t))
    return out


def alt_els(svg):
    return [e for e in texts(svg) if SHARP in e[2] or FLAT in e[2]]


def note_x(svg, note):
    return [x for x, _y, t in texts(svg) if t == note]


SRC = f"@title t\n@shaku_sharp on\n::tab\n{GO}{SHARP} {SHI4}{FLAT} {SHAKU}{SHARP}\n::\n"

# 1. d\u00e9faut right : \u266f/\u266d \u00e0 droite du kanji (haut-droite), rendu inchang\u00e9
right = alt_els(render(SRC))
assert len(right) == 3, right
for (x, _y, _t), nx in zip(right, note_x(render(SRC), GO) + note_x(render(SRC), SHI4)
                           + note_x(render(SRC), SHAKU)):
    assert x > nx, (x, nx)
print("OK 1 d\u00e9faut @alt_pos right : alt\u00e9rations \u00e0 droite du kandokoro")

# 2. @alt_pos left : m\u00eames marques \u00e0 gauche, m\u00eame hauteur (sym\u00e9trique du coin haut-gauche)
left = alt_els(render("@alt_pos left\n" + SRC))
assert len(left) == 3, left
for (xr, yr, _), (xl, yl, _), nx in zip(right, left, note_x(render(SRC), GO)
                                        + note_x(render(SRC), SHI4) + note_x(render(SRC), SHAKU)):
    assert xl < nx and xr > nx, (xl, xr, nx)
    assert abs(yr - yl) < 1e-9, (yr, yl)
print("OK 2 @alt_pos left : alt\u00e9rations \u00e0 gauche, m\u00eame y que right")

# 3. _tech_char_pos, branche corner 'top-left' : tx = cx \u2212 box_w/2 \u2212 note_fs*dx
tech_r = k.TECHNIQUE_SUFFIXES[SHARP]
tech_l = dict(tech_r, corner="top-left")
base_y, fs, note_fs = 100.0, 26.0, 18.0
txr, tyr, ar = k._tech_char_pos(tech_r, 50.0, base_y, fs, note_fs)
txl, tyl, al = k._tech_char_pos(tech_l, 50.0, base_y, fs, note_fs)
assert abs(txr - (50.0 + note_fs / 2 + note_fs * tech_r["dx"])) < 1e-9
assert abs(txl - (50.0 - note_fs / 2 - note_fs * tech_r["dx"])) < 1e-9
assert tyr == tyl and ar == al == "middle"
print("OK 3 _tech_char_pos top-left : sym\u00e9trique de top-right (m\u00eame ty, ancre middle)")

# 4. formes non canoniques #, b, \uff03 normalis\u00e9es -> m\u00eame position gauche
src_nc = f"@alt_pos left\n::tab\n{GO}# {SHI4}b {GO5}{FW_SHARP}\n::\n"
els_nc = alt_els(render(src_nc))
assert len(els_nc) == 3, els_nc
for (x, _y, _t), nx in zip(els_nc, note_x(render(src_nc), GO) + note_x(render(src_nc), SHI4)
                           + note_x(render(src_nc), GO5)):
    assert x < nx, (x, nx)
print("OK 4 formes non canoniques # b \uff03 -> gauche avec @alt_pos left")

# 5. croche : alt\u00e9ration sur la note \u00e0 cheval (\u5408/\u5c3a\u266f) suit aussi
src_c = f"@title t\n@shaku_sharp on\n@alt_pos left\n::tab\n{GO}/{SHAKU}{SHARP} {SHI4}\n::\n"
e_c = alt_els(render(src_c))
assert len(e_c) == 1, e_c
print("OK 5 croche : alt\u00e9ration de la note \u00e0 cheval positionn\u00e9e aussi")

# 6. valeur invalide -> WARNING + d\u00e9faut right
err = io.StringIO()
with contextlib.redirect_stderr(err):
    svg_bad = k.render_svg(k.parse_kkml("@alt_pos haut\n" + SRC), layout="vertical")
assert "WARNING" in err.getvalue() and "@alt_pos" in err.getvalue(), err.getvalue()
assert alt_els("\n".join(svg_bad)) == right
print("OK 6 @alt_pos invalide -> WARNING + d\u00e9faut right")

# 7. @alt_pos reconnu par META_KEYS (cleaner) et tous les layouts rendent sans erreur
assert "alt_pos" in k.META_KEYS
for lay in ("vertical", "horizontal", "nomura", "chindami", "tuto", "mega"):
    render("@alt_pos left\n" + SRC, layout=lay)
print("OK 7 META_KEYS + 6 layouts OK avec @alt_pos left")

# 8. aucun impact hauteur : le player/MIDI jouent la m\u00eame note
assert k.kandokoro_midi(SHAKU + SHARP, "tab", "honchoushi", 60)[0] == 71
assert k.kandokoro_midi(GO + SHARP, "tab", "honchoushi", 60)[0] == 61
print("OK 8 pitch inchang\u00e9 (\u5c3a\u266f = 71, \u5408\u266f = 61)")

print("\nTous les tests @alt_pos passent.")
