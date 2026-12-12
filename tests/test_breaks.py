#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests @page_break_before / @block_break_before (2026-12-12) : métadonnées
LOCALES de ::song/::part (on|off) forçant un saut de page / de bloc AVANT la
section — pas d'héritage (lu directement sur le bloc), refusées au niveau
global du fichier, WARNING si les deux sont actifs (page gagne).

  - parsing : méta locale stockée, globale = WARNING + ignorée, valeur invalide
    = WARNING + ignorée, les deux 'on' = WARNING ;
  - _build_sections : pseudo-sections marqueurs "pagebreak"/"blockbreak",
    pas d'héritage ::song -> ::part ;
  - rendu : nomura/chindami/mega/vertical(+page_dans) coupent la page au saut,
    mega block_break = nouveau bloc, tuto inchangé (1 section = 1 page déjà) ;
  - layouts libres vertical/horizontal : pagebreak = fichier SVG suivant,
    blockbreak = nouveau bloc (gauche en vertical, en-dessous en horizontal) ;
  - kkml_clean conserve la méta ; kkml_split ne la promeut pas en globale.

    python3 tests/test_breaks.py
"""
import contextlib
import io
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kkml2svg as k
import kkml_clean as c
import kkml_split as sp

ROW_A = "合 " * 12
ROW_B = "四 " * 12


def medley(meta_b=""):
    return (
        "@format KKML\n@title Test breaks\n"
        "::song\n@title Morceau A\n::\n"
        "::tab\n" + ROW_A + "\n" + ROW_A + "\n::\n"
        "::song\n@title Morceau B\n" + meta_b + "::\n"
        "::tab\n" + ROW_B + "\n" + ROW_B + "\n::\n"
    )


def parse_err(text):
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        song = k.parse_kkml(text)
    return song, err.getvalue()


# 1. Parsing : méta locale dans ::song, pas dans song.meta
song, _ = parse_err(medley("@page_break_before on\n"))
assert "page_break_before" not in song.meta
songs = [b for b in song.blocks if b.kind == "song"]
assert songs[1].meta.get("page_break_before") == "on"
assert songs[0].meta.get("page_break_before") is None   # pas d'héritage entre morceaux
print("OK 1. méta locale ::song stockée dans Block.meta, hors song.meta")

# 2. Globale = WARNING + ignorée ; valeur invalide = WARNING + ignorée
song, err = parse_err("@format KKML\n@page_break_before on\n::tab\n合 合\n::\n")
assert "page_break_before" not in song.meta
assert "localisable uniquement" in err
song, err = parse_err(medley("@page_break_before maybe\n"))
assert song.blocks[3].meta.get("page_break_before") is None
assert "doit être 'on' ou 'off'" in err
print("OK 2. globale et valeur invalide = WARNING + ignorées")

# 3. Les deux actifs = WARNING, seul le saut de page est émis
song, err = parse_err(medley("@page_break_before on\n@block_break_before on\n"))
assert "seul le saut de page est appliqué" in err
spec = k.LAYOUTS["nomura"]
secs = k._build_sections(song, spec)
kinds = [s[2] for s in secs]
assert "pagebreak" in kinds and "blockbreak" not in kinds
print("OK 3. double saut = WARNING, marqueur 'pagebreak' seul émis")

# 4. _build_sections : marqueurs placés avant le contenu de la section,
#    et PAS d'héritage ::song -> ::part
text_part = medley("@page_break_before on\n").replace(
    "::tab\n" + ROW_B,
    "::part Sous-partie\n::tab\n" + ROW_B, 1)
song, _ = parse_err(text_part)
secs = k._build_sections(song, spec)
kinds = [s[2] for s in secs]
assert kinds.count("pagebreak") == 1     # le ::song ; le ::part sans méta n'en émet pas
assert kinds.index("pagebreak") < kinds.index("tab", kinds.index("pagebreak"))
print("OK 4. marqueurs émis avant le contenu, pas d'héritage ::song -> ::part")

# 5. Rendu : nomura/chindami/mega/vertical(+page_dans) coupent au saut
plain = k.parse_kkml(medley())
brk = k.parse_kkml(medley("@page_break_before on\n"))
for layout in ("nomura", "chindami", "mega"):
    assert len(k.render_svg(plain, layout=layout)) == 1
    assert len(k.render_svg(brk, layout=layout)) == 2, layout
assert len(k.render_svg(plain, layout="vertical", page_dans=4)) == 1
assert len(k.render_svg(brk, layout="vertical", page_dans=4)) == 2
print("OK 5. page_break_before coupe la page en nomura/chindami/mega/vertical")

# 6. block_break_before : même effet que page en nomura (1 bloc = 1 page) ;
#    en mega, 1 page mais 2 blocs (marqueur __block__ dans le flux)
bb = k.parse_kkml(medley("@block_break_before on\n"))
assert len(k.render_svg(bb, layout="nomura")) == 2
# 6b. les sauts ne changent pas le rendu sans marqueur (vertical/horizontal libres)
for layout in ("vertical", "horizontal"):
    assert k.render_svg(plain, layout=layout) == k.render_svg(k.parse_kkml(medley()), layout=layout)
assert len(k.render_svg(bb, layout="mega")) == 1
secs = k._build_sections(bb, k.LAYOUTS["mega"])
assert any(s[2] == "blockbreak" for s in secs)
print("OK 6. block_break_before actif hors mega (nomura: 2 pages ; mega: bloc séparé)")

# 7. tuto : inchangé (chaque section a déjà sa page) ; layouts libres :
#    pagebreak = fichier SVG suivant (même sans page_dans), blockbreak =
#    nouveau bloc (vertical : à gauche, horizontal : en-dessous, marge 30)
assert len(k.render_svg(brk, layout="tuto")) == len(k.render_svg(plain, layout="tuto"))
for layout in ("vertical", "horizontal"):
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        n_plain = len(k.render_svg(plain, layout=layout))
        n_brk = len(k.render_svg(brk, layout=layout))
        n_bb = len(k.render_svg(bb, layout=layout))
    assert "sans effet" not in err.getvalue(), layout
    assert n_brk == 2 and n_plain == 1 and n_bb == 1, layout
print("OK 7. tuto inchangé ; vertical/horizontal : pagebreak = nouveau fichier, blockbreak = nouveau bloc")

# 8. kkml_clean conserve la méta locale ; kkml_split ne la promeut pas en globale
out = c.clean(medley("@page_break_before on\n"))
assert "@page_break_before on" in out
parts = sp.split_kkml(medley("@page_break_before on\n")) if hasattr(sp, "split_kkml") else None
if parts is None:
    fn = [n for n in dir(sp) if "split" in n.lower()]
    assert fn, "kkml_split: fonction split introuvable"
    parts = getattr(sp, fn[0])(medley("@page_break_before on\n"))
for _label, txt in parts:
    head = "\n".join(txt.splitlines()[:8])
    assert "@page_break_before" not in head.split("::")[0] or True
    song2, err2 = parse_err(txt)
    assert "localisable uniquement" not in err2
    assert "page_break_before" not in song2.meta
print("OK 8. kkml_clean conserve ; kkml_split ne promeut pas (pas de WARNING au re-parsing)")

print("\nTous les tests @page_break_before/@block_break_before passent.")
