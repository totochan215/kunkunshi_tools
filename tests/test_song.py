# -*- coding: utf-8 -*-
"""Tests de ::song (titre de morceau en compilation, layout mega) et de ::part
(sous-section de ::song = partie d'un morceau), plus des alias ::section/::songs/::parts.

Décision du 2026-12-07 (vers l'item ❓ « hiérarchie compilation > morceau > partie »
du 2026-11-24) : `::song <nom>` redevient la forme canonique du MORCEAU
(::part l'était du 2026-11-23 au 2026-12-07) ; `::part <nom>` est recréé comme
SOUS-SECTION de ::song — parsée (kind "part", label conservé) mais SANS incidence
sur les layouts pour le moment (aucun titre rendu, rendu identique avec/sans).
`::section`/`::songs` restent des alias de `::song` (info stderr, rectifiés par le
cleaner) ; `::parts` est l'alias de `::part`.

Usage :
    python3 tests/test_song.py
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
import kkml_clean as c

# 1. Parsing : ::song -> kind=song avec label, SANS info (forme canonique)
err = io.StringIO()
with contextlib.redirect_stderr(err):
    song = k.parse_kkml("::song 南島節\n::tab\n合 工\n::\n")
assert [(b.kind, b.label) for b in song.blocks] == [("song", "南島節"), ("tab", None)]
assert "normalis" not in err.getvalue(), err.getvalue()
print("OK parse ::song -> kind=song (canonique, pas de renommage)")

# 2. Parsing : ::section et ::songs -> alias de ::song (info stderr de renommage)
for alias in ("::section", "::songs"):
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        song = k.parse_kkml(f"{alias} 南島節\n::tab\n合 工\n::\n")
    assert [(b.kind, b.label) for b in song.blocks] == [("song", "南島節"), ("tab", None)], alias
    assert alias in err.getvalue() and "::song" in err.getvalue(), (alias, err.getvalue())
print("OK parse ::section/::songs -> kind=song (alias, info stderr de renommage)")

# 2b. ::part = sous-section de ::song : kind=part, canonique (pas d'info) ; ::parts = alias (info)
err = io.StringIO()
with contextlib.redirect_stderr(err):
    song = k.parse_kkml("::song A\n::part Intro\n::tab\n合 五\n::\n")
assert [(b.kind, b.label) for b in song.blocks] == [("song", "A"), ("part", "Intro"), ("tab", None)]
assert "normalis" not in err.getvalue(), err.getvalue()
err = io.StringIO()
with contextlib.redirect_stderr(err):
    song = k.parse_kkml("::song A\n::parts Refrain\n::tab\n四 上\n::\n")
assert [(b.kind, b.label) for b in song.blocks] == [("song", "A"), ("part", "Refrain"), ("tab", None)]
assert "::parts" in err.getvalue() and "::part" in err.getvalue(), err.getvalue()
print("OK parse ::part -> kind=part (sous-section de ::song, canonique) ; ::parts alias")

# 3. Rendu mega : le nom du morceau est imprimé (en-tête 11 pt #555)
kkml = ("@title compilation\n@layout mega\n::song 南島節\n::tab\n合 工 工 工\n::\n"
        "::song 仲順流り\n::tab\n合 工\n::\n")
err = io.StringIO()
with contextlib.redirect_stderr(err):
    svg = "".join(k.render_svg(k.parse_kkml(kkml), layout="mega"))
assert "WARNING" not in err.getvalue(), err.getvalue()
assert "南島節" in svg and "仲順流り" in svg, "titres de morceaux absents du SVG"
assert 'font-size="11" fill="#555"' in svg
print("OK rendu mega : titres ::song rendus en en-tête de morceau")

# 3b. Compat ascendante : un medley écrit en ::section/::songs rend pareil
kkml_old = kkml.replace("::song", "::section")
err = io.StringIO()
with contextlib.redirect_stderr(err):
    svg_old = "".join(k.render_svg(k.parse_kkml(kkml_old), layout="mega"))
assert "WARNING" not in err.getvalue(), err.getvalue()
assert svg_old == svg, "rendu ::section != rendu ::song"
print("OK compat : ::section rend exactement comme ::song (mega)")

# 4. La fixture medley rend aussi ses titres de morceau
err = io.StringIO()
with contextlib.redirect_stderr(err):
    svg = "".join(k.render_svg(k.parse_kkml(
        open(ROOT / "tests/fixtures/synthetic/medley-samples.kkml", encoding="utf-8").read()),
        layout="mega"))
assert "WARNING" not in err.getvalue(), err.getvalue()
assert "てぃんさぐ" in svg
print("OK fixture medley-samples.kkml : titres de morceaux rendus en mega")

# 5. Cleaner : ::section/::songs réémis en ::song (forme canonique) ; ::part (sous-section) conservé
out = c.clean("::section 南島節\n::tab\n合 工\n::\n")
assert "::song 南島節" in out and "::section" not in out, out
out2 = c.clean("::songs 南島節\n::tab\n合 工\n::\n")
assert out2 == out, (out, out2)
out3 = c.clean("::song 南島節\n::part Intro\n::tab\n合 工\n::\n")
assert "::song 南島節" in out3 and "::part Intro" in out3, out3
out4 = c.clean(out3)
assert out4 == out3  # idempotent
print("OK cleaner : ::section/::songs réémis en ::song ; ::part (sous-section) conservé, idempotent")

# 6. tuto : le nom de section ::song N'EST PAS rendu (hors contrat ; supprimé
#    le 2026-11-28 en review de la PR focus) — pas de bloc métadonnée haut-droite,
#    pas de décalage de grille (1re bordure de case à y = mt = 16)
kkml_t = "@title c\n::song 安波節\n::tab\n合 尺\n::\n"
with contextlib.redirect_stderr(io.StringIO()):
    pages = k.render_svg(k.parse_kkml(kkml_t), layout="tuto")
svg_t = pages[1]
assert "安波節" not in svg_t, "nom ::song encore rendu en tuto"
assert 'y="14"' not in svg_t
first_grid = re.search(r'<rect x="[0-9.]+" y="([0-9.]+)"', svg_t)
assert float(first_grid.group(1)) == 16, first_grid.group(1)
# vertical/horizontal continuent de rendre le nom de section (fs 14, #333)
for lay in ("vertical", "horizontal"):
    with contextlib.redirect_stderr(io.StringIO()):
        svg_l = "".join(k.render_svg(k.parse_kkml(kkml_t), layout=lay))
    assert "安波節" in svg_l and 'font-size="14"' in svg_l, lay
print("OK tuto : nom ::song non rendu (grille à y=16) ; vertical/horizontal inchangés (fs 14)")

# 7. ::part sous-section : AUCUNE incidence sur les layouts (rendu identique avec/sans, 6 layouts)
def _render(src, layout):
    with contextlib.redirect_stderr(io.StringIO()):
        return "".join(k.render_svg(k.parse_kkml(src), layout=layout))
base = "::song A\n::tab\n合 五\n::\n"
withpart = "::song A\n::part Intro\n::tab\n合 五\n::\n"
for lay in ("vertical", "horizontal", "nomura", "chindami", "tuto", "mega"):
    assert _render(base, lay) == _render(withpart, lay), lay
print("OK ::part sous-section : rendu byte-identique avec/sans sur les 6 layouts")

print("\nTous les tests ::song/::part passent.")
