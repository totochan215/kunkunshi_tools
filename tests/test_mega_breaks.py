# -*- coding: utf-8 -*-
"""Tests du layout mega : @dans_per_block (dans par bloc) et sauts ::block/::page.

Implémenté le 2026-11-21 (méthode alors nommée différemment, renommée @dans_per_block le 2026-12-10) :
- `@dans_per_block N` = nombre de colonnes (dans) par bloc horizontal en mega
  (défaut 32, spec MEGA) ; la géométrie (cell_w, pagination) s'adapte ;
- `::block` ferme le bloc courant et `::page` ferme la page courante, même
  si les colonnes prévues ne sont pas remplies (marqueurs sans contenu,
  ignorés par les autres layouts) ;
- `@lyr_blocks N` = blocs de paroles horizontaux empilés des pages A3 dédiées
  en mega (défaut `lyr_blocks` = 2, plafonné à `lyr_blocks_max` = 5).

Usage :
    python3 tests/test_mega_breaks.py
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

# 1. _mega_paginate : sans marqueur = comportement historique (blocs de 32, pages de 64)
s = [("c%d" % i,) for i in range(70)]
pages = k._mega_paginate(s, 32, 2, 64)
assert [[len(b) for b in p] for p in pages] == [[32, 32], [6]], pages
print("OK _mega_paginate : sans marqueur, blocs de 32 / pages de 64 (inchangé)")

# 2. ::block ferme le bloc courant même non plein
s2 = [("c%d" % i,) for i in range(10)] + [("__block__",)] + [("c%d" % i,) for i in range(10, 70)]
pages = k._mega_paginate(s2, 32, 2, 64)
assert [[len(b) for b in p] for p in pages] == [[32, 32], [28]], pages
# les colonnes ajoutées sont bien des dans vides (cases vides, pas de titre)
assert pages[0][0][10] == ([k.EMPTY_TOKEN] * 12, None, None, -1), pages[0][0][10]
print("OK ::block : bloc sauté rempli de dans vides (32, 32) puis page suivante")

# 3. ::page ferme la page courante même non pleine
s3 = [("c%d" % i,) for i in range(10)] + [("__page__",)] + [("c%d" % i,) for i in range(10, 70)]
pages = k._mega_paginate(s3, 32, 2, 64)
assert [[len(b) for b in p] for p in pages] == [[32, 32], [32, 28]], pages
print("OK ::page : page complétée de blocs vides (32, 32) puis page suivante")

# 4. @dans_per_block change la pagination (33 colonnes/bloc -> 66/page)
pages = k._mega_paginate([("c%d" % i,) for i in range(130)], 33, 2, 66)
assert [[len(b) for b in p] for p in pages] == [[33, 33], [33, 31]], pages
print("OK _mega_paginate : 33 dans/bloc -> pages de 66")

# 5. Parsing : ::block / ::page = blocs marqueurs (sans contenu)
song = k.parse_kkml("::tab\n合\n::\n::block\n::tab\n工\n::\n::page\n::tab\n合\n::\n")
assert [b.kind for b in song.blocks] == ["tab", "block", "tab", "page", "tab"]
print("OK parse ::block / ::page")

# 6. E2E mega : @dans_per_block 33 (130 dans -> 2 pages au lieu de 3) et ::block
tab130 = " ".join(["合"] * 12 * 130)
err = io.StringIO()
with contextlib.redirect_stderr(err):
    p_def = k.render_svg(k.parse_kkml("@title t\n@layout mega\n::tab\n" + tab130 + "\n::\n"),
                         layout="mega")
    p_33 = k.render_svg(k.parse_kkml(
        "@title t\n@layout mega\n@dans_per_block 33\n::tab\n" + tab130 + "\n::\n"), layout="mega")
assert "WARNING" not in err.getvalue() and "INFO" not in err.getvalue(), err.getvalue()   # plus de dépréciation
assert len(p_def) == 3 and len(p_33) == 2, (len(p_def), len(p_33))
print("OK e2e @dans_per_block 33 : 130 dans -> 2 pages (3 par défaut), sans INFO de dépréciation")

kkml_b = ("@title t\n@layout mega\n::tab\n" + " ".join(["合"] * 480) + "\n::\n::block\n"
          "::tab\n" + " ".join(["工"] * 480) + "\n::\n")
err = io.StringIO()
with contextlib.redirect_stderr(err):
    pages_b = k.render_svg(k.parse_kkml(kkml_b), layout="mega")
assert "WARNING" not in err.getvalue(), err.getvalue()
assert len(pages_b) == 2
print("OK e2e ::block : rendu mega 2 pages sans avertissement")

# 7. @dans_per_block invalide -> WARNING + défaut
err = io.StringIO()
with contextlib.redirect_stderr(err):
    k.render_svg(k.parse_kkml("@title t\n@layout mega\n@dans_per_block abc\n::tab\n合\n::\n"),
                 layout="mega")
assert "WARNING" in err.getvalue() and "@dans_per_block" in err.getvalue()
print("OK @dans_per_block invalide : WARNING + défaut 32")


# 8. lyr_blocks en mega : défaut 2 (byte-identique à l'ancien 2 blocs de tab), @lyr_blocks 5 -> 5 blocs
LYR = "\n\n".join("\u3042" * 30 + str(i) for i in range(150))   # couplets séparés par une ligne vide
BASE = "@title t\n@layout mega\n::tab\n" + " ".join(["\u5408"] * 24) + "\n::\n::lyrics\n" + LYR + "\n::\n"
def r(kkml):
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        return k.render_svg(k.parse_kkml(kkml), layout="mega"), err.getvalue()
p_def, _ = r(BASE)
p_2, _ = r(BASE.replace("@layout mega", "@layout mega\n@lyr_blocks 2"))
p_5, _ = r(BASE.replace("@layout mega", "@layout mega\n@lyr_blocks 5"))
assert p_def == p_2                      # défaut 2 = byte-identique
assert p_5 != p_def                      # 5 blocs : rendu différent
spec = k.MEGA
cell_h = (spec.page_h - 2 * spec.margin_t - (spec.tab_blocks - 1) * spec.tab_block_gap) / (spec.tab_blocks * spec.cells_per_dan)
avail = spec.tab_blocks * spec.cells_per_dan * cell_h + (spec.tab_blocks - 1) * spec.tab_block_gap
spans5 = spec.lyr_block_spans(spec.margin_l, spec.margin_l + avail, 5)
TXT = re.compile(r'<text[^>]*y="([\d.]+)"[^>]*fill="#333"')
ys = [float(m) for svg in p_5 for m in TXT.findall(svg)]
used = {b for y in ys for b, (a, _z) in enumerate(spans5) if a <= y <= _z}
assert len(used) >= 4, (len(used), spans5)   # les paroles remplissent au moins 4 des 5 blocs
print("OK mega @lyr_blocks : défaut 2 byte-identique, @lyr_blocks 5 -> 5 blocs remplis haut->bas")

print("\nTous les tests mega (@dans_per_block, ::block/::page, @lyr_blocks) passent.")
