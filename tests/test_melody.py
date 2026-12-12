# -*- coding: utf-8 -*-
"""Tests de la section ::melody (rendu nomura uniquement pour l'instant).

- parsing : ::melody conservé, mêmes règles d'alignement que ::vocal
  (aplatissement avec padding par ligne de ::tab, rattaché au ::tab) ;
  PAS de koedashi/koekiri ( ) dans ::melody : WARNING + retirés ;
- _build_sections : melody_flat dans le 6e champ du uplet ::tab, retiré si
  le layout ne déclare pas "melody" dans render_sections ;
- rendu nomura : kandokoro de ::melody dans le 3e tiers de la colonne marker
  (compté depuis la droite), centré horizontalement sur mx + marker_w/6,
  mêmes sous-parties verticales (j/n) que ::vocal ; autres layouts : non rendu.

Usage :
    python3 tests/test_melody.py
"""
import io
import contextlib
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import kkml2svg as k

SAMPLE = ROOT / "samples" / "kkml" / "十九の春.kkml"

# 1. parsing de l'échantillon : ::melody conservé, grille identique à ::vocal
song = k.parse_kkml(SAMPLE.read_text(encoding="utf-8"))
blocks = {b.kind: b for b in song.blocks}
assert set(blocks) >= {"tab", "vocal", "melody", "lyrics"}, list(blocks)
voc, mel = blocks["vocal"], blocks["melody"]
assert len(voc.lines) == len(mel.lines)
for lv, lm in zip(voc.lines, mel.lines):
    assert len(lv) == len(lm), (lv, lm)
assert any("合" in t for ln in mel.lines for t in ln)
print("OK 1 échantillon 十九の春 : ::melody présent, grille identique à ::vocal")

# 2. pas de koedashi/koekiri dans ::melody : WARNING + retirés au parsing
err = io.StringIO()
with contextlib.redirect_stderr(err):
    s2 = k.parse_kkml("@title t\n::tab\n合\n::\n::vocal\nあ\n::\n::melody\n(五)\n::\n")
mel2 = [b for b in s2.blocks if b.kind == "melody"][0]
assert mel2.lines == [["五"]], mel2.lines
assert "koedashi/koekiri" in err.getvalue(), err.getvalue()
print("OK 2 ( ) retirés de ::melody au parsing (WARNING)")

# 2b. caractère non kandokoro dans ::melody -> WARNING (liste étendue autorisée)
err = io.StringIO()
with contextlib.redirect_stderr(err):
    s2b = k.parse_kkml("@title t\n::tab\n合\n::\n::melody\n四" + chr(0x3093) + "\n::\n")
assert "non kandokoro" in err.getvalue(), err.getvalue()
print("OK 2b caractère non kandokoro dans ::melody : WARNING")

# 3. _build_sections : melody_flat rattaché au ::tab (6e champ), retiré sinon
secs_n = k._build_sections(song, k.NOMURA)
tab_n = [s for s in secs_n if s[2] == "tab"][0]
assert len(tab_n) == 6 and tab_n[5], "melody_flat absent du uplet tab (nomura)"
secs_v = k._build_sections(song, k.VERTICAL)
tab_v = [s for s in secs_v if s[2] == "tab"][0]
assert len(tab_v) == 6 and tab_v[5] is None, "melody_flat devrait être retiré en vertical"
assert "melody" in k.NOMURA.render_sections and "melody" not in k.VERTICAL.render_sections
print("OK 3 _build_sections : melody rattachée à nomura, retirée ailleurs")

# 4. rendu nomura (synthétique) : Five (五) en 3e tiers du marker, à gauche du vocal
SRC = ("@title t\n::tab\n合 四\n::\n::vocal\nあ い\n::\n::melody\n五 合\n::\n"
       "::lyrics\nテスト\n::\n")
svgs = k.render_svg(k.parse_kkml(SRC), layout="nomura")
svg = svgs[0] if isinstance(svgs, list) else svgs
texts = [(float(x), float(y), float(fs), t) for x, y, fs, t in
         re.findall(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*font-size="([\d.]+)"[^>]*>([^<]*)</text>', svg)]
five = [(x, y, fs) for x, y, fs, t in texts if t == "五"]
a = [(x, y, fs) for x, y, fs, t in texts if t == "あ"]
assert len(five) == 1 and len(a) == 1, (five, a)
assert five[0][0] > a[0][0], "melody devrait être à droite du vocal (tiers droit vs tiers gauche)"
assert abs(five[0][1] - a[0][1]) < 3, "melody centré en vertical sur la syllabe ::vocal"
assert five[0][2] == a[0][2], f"melody et vocal devraient avoir la même fs ({five[0][2]} vs {a[0][2]})"
print(f"OK 4 nomura : 五 en tiers droit du marker (x={five[0][0]:.1f} > vocal x={a[0][0]:.1f}), "
      f"aligné en y sur あ, même fs={five[0][2]:g} pt")

# 5. autres layouts : ::melody non rendu
sv = k.render_svg(k.parse_kkml(SRC), layout="vertical")
sv = sv[0] if isinstance(sv, list) else sv
assert "五" not in sv
print("OK 5 vertical : ::melody non rendu")

# 6. ::vocal et ::melody sont optionnels : aucune erreur ni WARNING au rendu
#    nomura, quelles que soient les sections présentes
base_tab = "@title t\n::tab\n合 四 中\n::\n"
for name, extra in [("tab seul", ""), ("tab+vocal", "::vocal\nあ い う\n::\n"),
                    ("tab+melody", "::melody\n五 合 中\n::\n"),
                    ("tab+vocal+melody", "::vocal\nあ い う\n::\n::melody\n五 合 中\n::\n")]:
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        svgs = k.render_svg(k.parse_kkml(base_tab + extra), layout="nomura")
    assert len(svgs) >= 1
    assert "WARNING" not in err.getvalue() and "ERROR" not in err.getvalue(), (name, err.getvalue())
print("OK 6 nomura : ::vocal/::melody optionnels, aucun WARNING (4 combinaisons)")

# 6b. idem sur l\'échantillon réel amputé d\'une section
import re as _re
src_s = SAMPLE.read_text(encoding="utf-8")
for label, pat in [("sans ::melody", r"::melody\n.*?\n::\n"), ("sans ::vocal", r"::vocal\n.*?\n::\n")]:
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        svgs = k.render_svg(k.parse_kkml(_re.sub(pat, "", src_s, flags=_re.S)), layout="nomura")
    assert len(svgs) >= 1
    assert "WARNING" not in err.getvalue() and "ERROR" not in err.getvalue(), (label, err.getvalue())
print("OK 6b échantillon 十九の春 sans ::melody / sans ::vocal : rendu OK, aucun WARNING")

print("\nTous les tests ::melody passent.")
