# -*- coding: utf-8 -*-
"""Tests du codage des doigtés (yubii) en KKML.

Encodage retenu (2026-11-19) : le doigté est un SUFFIXE de note dans `::tab`,
㊀-㊃ (U+3280-U+3283) accolés au token (ex. 合㊀), jamais une position autonome
(confusion avec le silence ◯). Variantes parenthésées ㈠-㈣ (U+3220-U+3223)
normalisées en ㊀-㊃. Portama : champ cell.yubii 1-4 (PUA U+E041-E044).
Rendu SVG calibré sur le PDF Portama (テスト節.pdf) : glyphe à gauche de la
note, même baseline, fs ≈ 0,735 × fs note.

Usage :
    python3 tests/test_yubii.py
"""
import contextlib
import io
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import kkml2svg as k
import portama2kkml as p2k

Y = {1: chr(0x3280), 2: chr(0x3281), 3: chr(0x3282), 4: chr(0x3283)}
GO, GOU = chr(0x5408), chr(0x4e94)          # 合 五
UCHI = chr(0xFF40)                           # ＠ rendu de uchi-utu
PAREN1 = chr(0x3220)                         # ㈠ variante parenthésée de ㊀
REST = chr(0x25EF)                           # ◯ silence


def render(kkml, layout="vertical"):
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        svgs = k.render_svg(k.parse_kkml(kkml), layout=layout)
    return svgs, err.getvalue()


# 1. ㊀-㊃ ne sont pas des positions de grille
assert not (k.YUBII_CHARS & k.POSITION_CHARS)
assert k.YUBII_CHARS <= k.TECHNIQUE_CHARS  # strippés comme les autres suffixes
print("OK ㊀-㊃ absents de POSITION_CHARS, présents dans TECHNIQUE_CHARS")

# 2. Suffixe yubii rendu (glyphe ㊀ dans le SVG, taille réduite, pas d'alerte)
svgs, err = render(f"::tab\n{GO}{Y[1]} {GOU}\n::\n")
assert Y[1] in svgs[0] and "WARNING" not in err, err
import re
m = re.search(r'<text x="([\d.]+)"[^>]*font-size="(\d+)"[^>]*>' + Y[1], svgs[0])
assert m, "pas de glyphe ㊀"
mn = re.search(r'<text x="([\d.]+)"[^>]*font-size="(\d+)"[^>]*>' + GO, svgs[0])
assert mn
yb_x, yb_fs = float(m.group(1)), int(m.group(2))
note_x, note_fs = float(mn.group(1)), int(mn.group(2))
# calibrage Portama : fs ≈ 73 % de la note (position testée en 2b : 1er tiers gauche en vertical)
assert abs(yb_fs / note_fs - 0.735) < 0.1, (yb_fs, note_fs)
print(f"OK {GO}㊀ rendu (fs={yb_fs}/{note_fs}={yb_fs/note_fs:.3f}) ; position : voir 2b")

# 2b. Position (retour visuel PR #98) : vertical = centre du 1er tiers GAUCHE de la case,
# ancré sur la centerline de la note ; horizontal = tiers INFÉRIEUR, centerline de la note ; tuto = off
_cx, _cy, _fs, _cw, _ch = 42, 29, 22, 52, 58
def _yb(tok, orient="v"):
    out = []
    k.render_cell(out, tok, _cx, _cy, _fs, cell_w=_cw, cell_h=_ch, orient=orient, opts={})
    m = re.search(r'<text x="([\d.-]+)" y="([\d.-]+)"[^>]*font-size="(\d+)"[^>]*>' + Y[1] + r'</text>', "".join(out))
    return float(m.group(1)), float(m.group(2)), int(m.group(3))
# vertical, note seule : tx = cx - cell_w/3 ; ty = base_y - 0,318*note_fs + 0,318*mark_fs
x, y, yfs = _yb(GO + Y[1], "v")
mfs = int(_fs * 1.1 * k.TECHNIQUE_SUFFIXES[Y[1]]["scale"])
assert yfs == mfs and abs(x - (_cx - _cw / 3)) < 1e-9 and abs(y - ((_cy + _fs * 0.318) - 0.318 * _fs + 0.318 * mfs)) < 1e-9, (x, y, yfs)
# vertical, composite : idem (indépendant du token)
x, y, yfs = _yb(chr(0x4E0B) + chr(0x8001) + Y[1], "v")
assert abs(x - (_cx - _cw / 3)) < 1e-9 and yfs == mfs, (x, y, yfs)
# vertical, straddle : ancré sur la centerline de la note à cheval (note_fs = ss)
x, y, yfs = _yb(GO + "/" + chr(0x5C3A) + Y[1], "v")
ss = int(_fs * k.STRADDLE_RATIO)
mfs_ss = int(ss * 1.1 * k.TECHNIQUE_SUFFIXES[Y[1]]["scale"])
straddle_y = _cy + _ch / 2 + int(_fs * k.STRADDLE_RATIO) / 3
assert yfs == mfs_ss and abs(y - (straddle_y - 0.318 * ss + 0.318 * mfs_ss)) < 1e-9, (x, y, yfs)
# horizontal : tiers inférieur de la case, sur la centerline de la note (tx = cx)
x, y, yfs = _yb(GO + Y[1], "h")
assert abs(x - _cx) < 1e-9 and abs(y - (_cy + _ch / 3 + 0.318 * mfs)) < 1e-9, (x, y, yfs)
# tuto : pas de yubii (collision avec les vocals)
svgs, err = render(f"::tab\n{GO}{Y[1]} {GOU}\n::\n", layout="tuto")
assert Y[1] not in "".join(svgs) and "WARNING" not in err, err
print("OK yubii : 1er tiers gauche + centerline de la note (vertical), tiers inférieur + centerline (horizontal), off en tuto")

# 2c. Layout nomura : yubii HORS de la case, à gauche, centré dans l'intercase (dan_gap)
_gap = 14.5
def _yb_out(tok, orient="v"):
    out = []
    k.render_cell(out, tok, _cx, _cy, _fs, cell_w=_cw, cell_h=_ch, orient=orient,
                  opts={"yubii_pos": "left-out", "intercase_gap": _gap})
    m = re.search(r'<text x="([\d.-]+)" y="([\d.-]+)"[^>]*font-size="(\d+)"[^>]*>' + Y[1] + r'</text>', "".join(out))
    return float(m.group(1)), float(m.group(2)), int(m.group(3))
x, y, yfs = _yb_out(GO + Y[1], "v")
mfs = int(_fs * 1.1 * k.TECHNIQUE_SUFFIXES[Y[1]]["scale"])
assert yfs == mfs and abs(x - (_cx - _cw / 2 - _gap / 2)) < 1e-9, (x, y, yfs)   # tx = bord case - intercase/2
assert abs(y - ((_cy + _fs * 0.318) - 0.318 * _fs + 0.318 * mfs)) < 1e-9, (x, y, yfs)  # ty = centerline note (inchangé)
x, y, yfs = _yb(GO + Y[1], "v")                                                 # sans l'opt : 1er tiers gauche DANS la case
assert abs(x - (_cx - _cw / 3)) < 1e-9, (x, y)
svgs, err = render(f"@title T\n::tab\n{GO}{Y[1]} {GOU}\n::\n", layout="nomura")   # rendu nomura complet
assert Y[1] in svgs[0] and "WARNING" not in err, err
m = re.search(r'<text x="([\d.-]+)"[^>]*font-size="(\d+)"[^>]*>' + Y[1], svgs[0])
ybx = float(m.group(1))
ybfs = int(m.group(2))
assert ybfs == int(26.0 * 1.1 * 0.42) == 12, ybfs   # échelle réduite nomura : le glyphe tient dans l'intercase (14,5 pt)
# unité : avec yubii_scale, tech_fs est réduit ; sans, échelle d'origine (0,67)
out = []
k.render_cell(out, GO + Y[1], _cx, _cy, _fs, cell_w=_cw, cell_h=_ch, orient="v",
              opts={"yubii_pos": "left-out", "intercase_gap": _gap, "yubii_scale": 0.42})
m = re.search(r'font-size="(\d+)"[^>]*>' + Y[1], "".join(out))
assert int(m.group(1)) == int(_fs * 1.1 * 0.42), m.group(1)
fx0, fy0, fx1, fy1 = k.NOMURA.frame_rect()
hx0, hy0, hx1, hy1 = k.NOMURA.hanmen_rect()
dg = k.NOMURA.dan_gap
cw = (fx1 - fx0 - 8 * dg) / 14.0
gw = cw * (1 + k.NOMURA.marker_ratio)
gx = hx1 - (gw + dg) - gw          # 1er dan de musique après la colonne titre (p.1)
assert ybx < gx and abs(ybx - (gx - dg / 2)) < 1e-6, (ybx, gx)   # hors case, centré dans l'intercase
print("OK yubii nomura : hors case, à gauche, centré dans l'intercase (gx - dan_gap/2)")

# 3. Combinaison avec un suffixe de technique
svgs, err = render(f"::tab\n{GO}'{Y[2]}\n::\n")
assert Y[2] in svgs[0] and UCHI in svgs[0] and "WARNING" not in err, err
print(f"OK {GO}'㊁ : technique + yubii rendus ensemble")

# 4. ㊀ seul : avertissement, jamais rendu comme une note
svgs, err = render(f"::tab\n{Y[1]} {GO}\n::\n")
assert "WARNING" in err and "yubii" in err, err
print("OK ㊀ seul : avertissement « yubii sans note », rien rendu comme note")

# 5. Variantes parenthésées normalisées (idempotent)
tok, changed = k._normalize_tab_token(GO + PAREN1)
assert tok == GO + Y[1] and changed, tok
tok2, changed2 = k._normalize_tab_token(GO + Y[1])
assert tok2 == GO + Y[1] and not changed2
print("OK ㈠ -> ㊀ (normalisation canonique, idempotente)")

# 6. Croche et shuffle avec yubii en fin de token
for t in (f"{GO}/{GOU}{Y[1]}", f"{GO}:{GOU}{Y[2]}"):
    svgs, err = render(f"::tab\n{t}\n::\n")
    assert t[-1] in svgs[0] and "WARNING" not in err, (t, err)
print(f"OK croche {GO}/{GOU}㊀ et shuffle {GO}:{GOU}㊁")

# 7. portama2kkml : cell.yubii -> suffixe ; note PUA E041-E044 -> suffixe
tok, yb = p2k.cell_to_note({"note": chr(0xE000), "yubii": 1}, True)
assert tok == GO and yb == Y[1], (tok, yb)
tok, yb = p2k.cell_to_note({"note": chr(0xE043)}, True)
assert tok is None and yb == Y[3], (tok, yb)
dans = p2k.dan_to_tokens([{"note": chr(0xE000), "yubii": 4}, {"note": ""},
                          {"note": chr(0xE010)}, {"note": ""}])
assert dans[0] == GO + Y[4], dans
print("OK portama2kkml : yubii=4 -> 合㊃, PUA E043 -> ㊂ sans note")

# 8. portama2kkml sur l'échantillon qui contient des yubii (テスト節.json :
#    dan 2, cellules 18/20/22 -> 合㊀ 合㊁ 合㊃). Localisation via le JSON :
#    os.listdir n'a pas d'ordre garanti (テンヨー節 commence aussi par テ).
import json as _json
JSON_PATHS = [f"samples/portama-json/{n}" for n in sorted(os.listdir("samples/portama-json"))] + \
             [f"tests/fixtures/portama/{n}" for n in sorted(os.listdir("tests/fixtures/portama"))
              if n.endswith(".json") and n != "puaAudioMap.json"]   # テスト節* déplacés en fixtures (2026-12-03, + .pdf 2026-12-12)
target = None
for path in JSON_PATHS:
    j = _json.load(open(path, encoding="utf-8"))
    hits = [(di, c["yubii"]) for di, dan in enumerate(j.get("score", []))
            for c in dan if c.get("yubii")]
    if hits:
        target = (path, hits)
        break
assert target, "aucun échantillon Portama avec yubii"
path, hits = target
r = subprocess.run([sys.executable, "portama2kkml.py", path],
                   capture_output=True, text=True)
assert r.returncode == 0, r.stderr
tab_lines = [ln for ln in r.stdout.split("::tab")[1].splitlines() if ln.strip()]
for di, yb in hits:
    assert di < len(tab_lines), (di, len(tab_lines))
    assert GO + Y[yb] in tab_lines[di], (path, di, tab_lines[di])
n_yb = sum(ln.count(y) for ln in tab_lines for y in Y.values())
assert n_yb == len(hits), (n_yb, len(hits))
print(f"OK {path} -> {len(hits)} doigtés convertis (ex. dan {hits[0][0]} : {GO}{Y[hits[0][1]]})")

# 9. Extraction inverse (préparation kkml2portama) : suffixe final -> int yubii
SUFFIX_TO_INT = {v: i for i, v in Y.items()}
for t in (f"{GO}{Y[1]}", f"{GO}/{GOU}'{Y[3]}", f"-{Y[2]}"):
    yb_tok, rest = None, t
    while rest and rest[-1] in k.YUBII_CHARS:
        yb_tok, rest = rest[-1], rest[:-1]
    assert yb_tok and SUFFIX_TO_INT[yb_tok] in (1, 2, 3, 4)
print("OK extraction du suffixe ㊀-㊃ en fin de token (sens Portama)")

# 10. Non-régression : portama2kkml -> kkml2svg sur les 7 échantillons réels
#     (テスト節 exclu : PUA composites non mappés, '?' pré-existant)
for n in sorted(os.listdir("samples/portama-json")):
    if n.startswith(chr(0x30C6)):
        continue
    r = subprocess.run([sys.executable, "portama2kkml.py",
                        f"samples/portama-json/{n}"], capture_output=True, text=True)
    assert r.returncode == 0, (n, r.stderr)
    svgs, err = render(r.stdout)
    assert "WARNING" not in err, (n, err)
print("OK non-régression : 7 échantillons Portama -> KKML -> SVG sans avertissement")

print("Tous les tests yubii passent.")
