# -*- coding: utf-8 -*-
"""Tests de la carte d'événements et du focus (--focus/-F, --events-map,
--focus-color) en layout tuto.

Carte d'événements (ordre de lecture tuto : dans 1->7 de gauche à droite,
cases de haut en bas dans chaque dan ; page 1 = titre) :
- chaque case non vide = 1 temps ; case vide (- / ー normalisé) : aucun rôle
  musical (ni événement ni temps, y compris en fin de chanson / entre deux
  morceaux d'une compilation) ;
- note seule, accord (A-B), silence ◯ : 1 événement à t entier de la case ;
- gobu (五分, note à cheval A/B) : 2 événements à t et t+0,5 ;
- hayabiki A:B : t et t+0,625 (shuffle 5:3, mode 半拍 '50' Portama) ; shuffle à 3 notes et plus : N événements
  répartis sur la grille 4 positions intra-case (0, 0,25, 0,5, 0,75) ;
- n = rang de l'événement (1-based) ; chaque entrée : {n, t, dan, case, page,
  section, token, nature, part}.

Les événements sont exclusivement des notes ou des silences : tenu (.) et
marqueurs purs (|: etc.) = 1 temps SANS événement ; gobu -/B = 1 seul
événement (B, à t+0,5).

CLI : --focus 0 = page de titre seule ; --focus n / n:<n> ; --focus t:<x>
(snap ±0,25 temps) ; toujours UN seul fichier (mono-page, pas de multi-page,
pas de suffixe -N) : <base>-focus-<n>.svg avec n = numéro de focus résolu
(ex. -F t:1.5 -> focus-3.svg), -o = nom exact ; aucune correspondance = aucun
fichier + ERROR + exit 1 ; n > dernier = INFO + page de fin
(ご清聴ありがとうございました, dernière page tuto) sans rectangle + exit 0 ;
layout non tuto = WARNING + rendu normal byte-identique + exit 0.

Usage :
    python3 tests/test_focus.py
"""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import kkml2svg as k

KKML2SVG = ROOT / "kkml2svg.py"
KAGI = ROOT / "samples" / "kkml" / "かぎやで風節.kkml"

# --------------------------------------------------------------------------- #
# 1. Carte d'événements (unitaire)
# --------------------------------------------------------------------------- #
SRC = ("@title t\n::tab\n"
       "中 五/尺 - ◯ 四+五 八:七 八:四:七 .\n"
       "::\n")
err = io.StringIO()
with contextlib.redirect_stderr(err):
    song = k.parse_kkml(SRC)
events = k.build_events_map(song)
assert "WARNING" not in err.getvalue(), err.getvalue()

by_n = {e["n"]: e for e in events}
assert [e["n"] for e in events] == list(range(1, len(events) + 1)), "tri par n"
# entrées complètes
for e in events:
    assert set(e) == {"n", "t", "dan", "case", "page", "section", "token", "nature", "part"}, e
# lecture tuto : 1 dan de 8 cases, page 2 (page 1 = titre)
assert all(e["dan"] == 1 and e["page"] == 2 for e in events)
# case vide '-' : aucun événement, aucun temps (◯ tombe à t=2, pas t=3)
assert by_n[1]["token"] == "中" and by_n[1]["t"] == 0 and by_n[1]["nature"] == "note"
assert by_n[4]["token"] == "◯" and by_n[4]["t"] == 2 and by_n[4]["nature"] == "repos"
# gobu (五分) A/B : 2 événements à t et t+0,5, 2 numéros distincts
gobu = [e for e in events if e["nature"] == "gobu"]
assert [(e["n"], e["t"], e["part"]) for e in gobu] == [(2, 1, "A"), (3, 1.5, "B")], gobu
assert gobu[0]["token"] == "五/尺"
# accord : 1 événement
acc = [e for e in events if e["nature"] == "accord"]
assert len(acc) == 1 and acc[0]["n"] == 5 and acc[0]["t"] == 3 and acc[0]["token"] == "四+五"
# hayabiki A:B : t et t+0,625 (shuffle 5:3)
hay = [e for e in events if e["nature"] == "hayabiki"]
assert [(e["n"], e["t"], e["part"]) for e in hay] == [(6, 4, "A"), (7, 4.625, "B")], hay
# shuffle 3 notes : 3 événements répartis sur la grille 4 positions
shu = [e for e in events if e["nature"] == "shuffle"]
assert [(e["n"], e["t"], e["part"]) for e in shu] == [(8, 5, "1"), (9, 5.5, "2"), (10, 5.75, "3")], shu
# tenu : 1 temps, mais PAS d'événement (événements = notes/silences seules)
assert len(events) == 10 and all(e["nature"] != "tenuto" for e in events)
# tenu et marqueur purs : 1 temps sans événement (n et t divergent)
with contextlib.redirect_stderr(io.StringIO()):
    ev_tm = k.build_events_map(k.parse_kkml("@title t\n::tab\n中 . |: 五\n::\n"))
assert [(e["n"], e["t"], e["token"]) for e in ev_tm] == [(1, 0, "中"), (2, 3, "五")], ev_tm
# gobu à partie vide (-/B) : seul B a un événement, à t+0,5
with contextlib.redirect_stderr(io.StringIO()):
    ev_g = k.build_events_map(k.parse_kkml("@title t\n::tab\n-/六 中\n::\n"))
assert [(e["n"], e["t"], e["part"], e["token"]) for e in ev_g] == [(1, 0.5, "B", "-/六"), (2, 1, None, "中")], ev_g
print("OK carte d'événements : gobu=t/t+0,5, accord=1, hayabiki=t/t+0,625, "
      "shuffle 3 notes sur la grille 4 positions, case vide hors temps, "
      "tenu/marqueur = temps sans événement, -/B = 1 seul événement (B)")

# Cases vides en fin de chanson et entre deux morceaux d'une compilation :
# aucun temps consommé.
SRC2 = ("@title c\n::song A\n::tab\n中 - -\n::\n::song B\n::tab\n- 五\n::\n")
with contextlib.redirect_stderr(io.StringIO()):
    ev2 = k.build_events_map(k.parse_kkml(SRC2))
assert [(e["n"], e["t"], e["section"], e["case"]) for e in ev2] == [(1, 0, "A", 1), (2, 1, "B", 2)], ev2
print("OK cases vides hors temps en fin de chanson et entre deux morceaux (compilation)")

# --------------------------------------------------------------------------- #
# 2. Résolution d'adresse n / t:
# --------------------------------------------------------------------------- #
assert k.resolve_focus_address("0", events) == ("title", None)
assert k.resolve_focus_address("n:0", events) == ("title", None)
kind, ev = k.resolve_focus_address("3", events)
assert kind == "event" and ev["n"] == 3 and ev["t"] == 1.5 and ev["part"] == "B"
kind, ev = k.resolve_focus_address("n:3", events)
assert kind == "event" and ev["n"] == 3
# t: snap à ±0,25 : t:1.5 exact (gobu B), t:1.6 snapé (dist 0,1), t:1.25 -> t=1 (dist 0,25)
for addr, n in (("t:1.5", 3), ("t:1.6", 3), ("t:1.25", 2), ("t:4.7", 7), ("t:4.9", 8)):
    kind, ev = k.resolve_focus_address(addr, events)
    assert kind == "event" and ev["n"] == n, (addr, ev)
# tolérance dépassée : t:2.6 (onsets 2 et 3 à 0,6/0,4) -> erreur
for bad in ("t:2.6", "t:0.3", "x:3", "t:abc", "-1", "n:x", ""):
    try:
        k.resolve_focus_address(bad, events)
        raise AssertionError(f"{bad!r} aurait dû échouer")
    except k.FocusAddressError:
        pass
# n strictement supérieur au dernier : position virtuelle page de fin
assert k.resolve_focus_address("11", events) == ("end", None)
assert k.resolve_focus_address("n:999", events) == ("end", None)
print("OK résolution d'adresses : n (défaut), n:, t: (snap ±0,25), 0=titre, "
      "n>dernier=fin virtuelle, adresses invalides = erreur")

# --------------------------------------------------------------------------- #
# 3. Rendu du rectangle de focus (render_svg, layout tuto)
# --------------------------------------------------------------------------- #
with contextlib.redirect_stderr(io.StringIO()):
    plain = k.render_svg(k.parse_kkml(SRC), layout="tuto")
assert len(plain) == 3 and all("e63946" not in s for s in plain)
# Page de fin virtuelle (A3) : dernière page de l'export tuto, ご清聴ありがとうございました
# centrée, seule sur la page, même fonte et fs que les métadonnées @choshi du titre
end = plain[-1]
assert end.count("<text") == 1 and "ご清聴ありがとうございました" in end
mE = re.search(r'<text x="([0-9.]+)" y="([0-9.]+)" text-anchor="middle" font-family="([^"]+)" '
               r'font-size="(\d+)" fill="#555">ご清聴ありがとうございました</text>', end)
assert mE, end
assert abs(float(mE.group(1)) - 1280 / 2) < 1e-9                       # centrée en x
assert abs(float(mE.group(2)) - (720 / 2 + 25 * 0.318)) < 1e-9          # centrée en y (baseline = centre + 0,318 fs)
assert mE.group(4) == "25"    # fs = max(10, int(720*0.035)) = fs de la ligne @choshi
# même fonte et même fs que la ligne @choshi de la page de titre
with contextlib.redirect_stderr(io.StringIO()):
    pages_c = k.render_svg(k.parse_kkml("@title t\n@choshi 本調子\n::tab\n中\n::\n"), layout="tuto")
mC = re.search(r'<text x="[0-9.]+" y="[0-9.]+" text-anchor="middle" font-family="([^"]+)" '
               r'font-size="(\d+)" fill="#555">本調子</text>', pages_c[0])
assert mC and mC.group(1) == mE.group(3) and mC.group(2) == mE.group(4), (mC and mC.groups(), mE.groups())
assert all("ご清聴ありがとうございました" not in s for s in pages_c[:-1]), "page de fin = dernière page seule"
# tuto uniquement : aucun autre layout ne rend la page de fin
with contextlib.redirect_stderr(io.StringIO()):
    for lay in ("vertical", "horizontal", "nomura", "chindami", "mega"):
        assert "ご清聴ありがとうございました" not in "".join(k.render_svg(k.parse_kkml(SRC), layout=lay)), lay
print("OK page de fin (A3) : dernière page tuto, centrée, seule, même fonte/fs que @choshi ; tuto uniquement")
with contextlib.redirect_stderr(io.StringIO()):
    svgs = k.render_svg(k.parse_kkml(SRC), layout="tuto",
                        focus={"page": 2, "dan": 1, "case": 2, "part": "B",
                               "token": "五/尺", "color": "#e63946"})
assert "e63946" not in svgs[0] and "e63946" in svgs[1]   # rectangle sur la page concernée seule
page = svgs[1]
m = re.search(r'<rect x="([0-9.]+)" y="([0-9.]+)" width="([0-9.]+)" height="([0-9.]+)" '
              r'fill="none" stroke="#e63946" stroke-width="([0-9.]+)" rx="([0-9.]+)"/>', page)
assert m, "rectangle de focus absent"
fx, fy, fw, fh = float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4))
# géométrie tuto : cell_w=(1280-32)/8,25 (inchangée), ml=(1280-8*cell_w)/2 (bloc centré,
# marges G=D depuis 2026-12-10), cell_h=(720-32)/7, fs=int(cell_h*0,38)
cell_w = (1280 - 32) / 8.25
ml = (1280 - 8 * cell_w) / 2                  # marges gauche/droite égales (bloc centré)
bord_droite_case2 = ml + 2 * cell_w          # gobu B centré sur la bordure droite
ss = int(int((720 - 32) / 7 * 0.38) * k.STRADDLE_RATIO)
pad = (k.FOCUS_MARGIN_RATIO + k.FOCUS_EXTEND_RATIO / 2) * ss   # marge uniforme 0,45 fs
assert abs(fx - (bord_droite_case2 - ss / 2 - pad)) < 1e-3, (fx, bord_droite_case2)
assert abs(fw - (ss + 2 * pad)) < 1e-3, fw                     # même taille qu'avant, mais centrée
# CENTRAGE : le centre du rectangle = le centre du glyphe (note à cheval B sur la bordure)
assert abs((fx + fw / 2) - bord_droite_case2) < 1e-3, (fx, fw, bord_droite_case2)
assert abs((fy + fh / 2) - (16 + (720 - 32) / 7 / 2 + ss * 0.318 - 0.38 * ss)) < 1e-3
assert fx + fw > bord_droite_case2, "le rectangle doit couvrir la note à cheval (bordure droite)"
# z-order : après la grille de la case, avant les textes (le texte reste au-dessus)
i_focus = page.find('stroke="#e63946"')
assert page.find('<rect x="%g" y="16"' % ml) < i_focus < page.find(">五<"), "z-order grille < rect < texte"
# partie A du gobu : rectangle autour de la note principale (centre de case), distinct de B
with contextlib.redirect_stderr(io.StringIO()):
    svgsA = k.render_svg(k.parse_kkml(SRC), layout="tuto",
                         focus={"page": 2, "dan": 1, "case": 2, "part": "A",
                                "token": "五/尺", "color": "#00ff00"})
mA = re.search(r'stroke="#00ff00" stroke-width="[^"]*" rx="[^"]*"', svgsA[1])
xA = float(re.search(r'<rect x="([0-9.]+)"[^>]*stroke="#00ff00"', svgsA[1]).group(1))
cx = ml + cell_w + cell_w / 2   # centre de la case 2
assert abs(xA - (cx - 37 / 2 - 0.45 * 37)) < 1e-3 and xA < fx, (xA, fx)
# partie A : rectangle centré sur la note principale (centre de case)
mA2 = re.search(r'<rect x="([0-9.]+)" y="([0-9.]+)" width="([0-9.]+)"[^>]*stroke="#00ff00"', svgsA[1])
assert abs(float(mA2.group(1)) + float(mA2.group(3)) / 2 - cx) < 1e-3, "centré sur la note A"
print("OK rectangle de focus : CENTRÉ sur le glyphe (marge uniforme 0,45 fs), "
      "gobu B sur la bordure droite / A au centre, z-order grille < rect < texte")

# Accord empilé : bbox de l'empilement ; hayabiki : bbox de la sous-note seule
with contextlib.redirect_stderr(io.StringIO()):
    svgsC = k.render_svg(k.parse_kkml(SRC), layout="tuto",
                         focus={"page": 2, "dan": 1, "case": 5, "part": None,
                                "token": "四+五", "color": "#123456"})
mC = re.search(r'<rect x="([0-9.]+)" y="([0-9.]+)" width="([0-9.]+)" height="([0-9.]+)"[^>]*stroke="#123456"', svgsC[1])
assert mC
cx5 = ml + 4 * cell_w + cell_w / 2
small = int(37 * k.CHORD_RATIO)
step = 37 * 0.82
top = (98.285714 - step / 2) + small / 3 - small     # membre haut (n=2), cy = 16 + cell_h/2
assert abs(float(mC.group(1)) - (cx5 - small / 2 - 0.45 * small)) < 1e-3
assert abs(float(mC.group(1)) + float(mC.group(3)) / 2 - cx5) < 1e-3, "accord : centré sur l'empilement"
assert float(mC.group(4)) > 2 * small, "bbox de tout l'empilement"
with contextlib.redirect_stderr(io.StringIO()):
    svgsH = k.render_svg(k.parse_kkml(SRC), layout="tuto",
                         focus={"page": 2, "dan": 1, "case": 6, "part": "B",
                                "token": "八:七", "color": "#123456"})
mH = re.search(r'<rect x="([0-9.]+)"[^>]*stroke="#123456"', svgsH[1])
sh = min(37 * k.SHUFFLE_RATIO, cell_w / 2.9)
x_left = ml + 5 * cell_w
x_lower = x_left + cell_w - (cell_w - 2 * sh) / 3 - sh / 2
assert abs(float(mH.group(1)) - (x_lower - sh / 2 - 0.45 * sh)) < 1e-3, mH.group(1)
assert abs(float(mH.group(1)) + sh / 2 + 0.45 * sh - x_lower) < 1e-3, "hayabiki B : centré sur la sous-note"
print("OK accord empilé (bbox de l'empilement) et hayabiki B (bbox de la sous-note seule)")

# Gobu à partie vide -/B en 1re case : événement ANTICIPÉ à t+0,5 (avant le temps 1)
# — le focus est supporté : rectangle sur la sous-note B (bordure droite de la case)
with contextlib.redirect_stderr(io.StringIO()):
    songG = k.parse_kkml("@title t\n::tab\n-/巭 合\n::\n")
    evG = k.build_events_map(songG)
assert [(e["n"], e["t"], e["part"], e["case"]) for e in evG] == [(1, 0.5, "B", 1), (2, 1, None, 2)], evG
assert k.resolve_focus_address("1", evG)[1]["n"] == 1
for a in ("t:0.5", "t:0.4", "t:0.6", "t:0.3", "t:0.75"):
    assert k.resolve_focus_address(a, evG)[1]["n"] == 1, a     # snap ±0,25 autour de t=0,5
for bad in ("t:0.2", "t:0"):
    try:
        k.resolve_focus_address(bad, evG)
        raise AssertionError(f"{bad!r} aurait dû échouer")
    except k.FocusAddressError:
        pass
with contextlib.redirect_stderr(io.StringIO()):
    svgsG = k.render_svg(songG, layout="tuto",
                         focus={"page": 2, "dan": 1, "case": 1, "part": "B",
                                "token": "-/巭", "color": "#e63946"})
mG = re.search(r'<rect x="([0-9.]+)" y="([0-9.]+)" width="([0-9.]+)" height="([0-9.]+)"[^>]*stroke="#e63946"', svgsG[1])
assert mG, "focus -/B : rectangle absent"
bord_droite_case1 = ml + cell_w   # bordure droite de la case 1 (ml = marge gauche)
assert abs(float(mG.group(1)) + float(mG.group(3)) / 2 - bord_droite_case1) < 1e-3, \
    "centré sur la bordure droite (sous-note B)"
print("OK focus anticipé -/B (t=0,5, avant le temps 1) : 1 seul événement (B), "
      "rect sur la bordure droite, t: snap ±0,25")

# Straddle de tête '/B' (tout 1er token du bloc ::tab) : anacrouse à t=-0,5 (AVANT le
# temps 1) — événement case 0 dans la carte + focus supporté (rectangle sur le bord
# GAUCHE de la 1re case en tuto) ; ne consomme pas de temps
with contextlib.redirect_stderr(io.StringIO()):
    songL = k.parse_kkml("@title t\n::tab\n/巭 合 五\n::\n")
    evL = k.build_events_map(songL)
assert [(e["n"], e["t"], e["case"], e["token"], e["part"]) for e in evL] == \
    [(1, -0.5, 0, "/巭", "B"), (2, 0, 1, "合", None), (3, 1, 2, "五", None)], evL
assert k.resolve_focus_address("1", evL)[1]["t"] == -0.5
assert k.resolve_focus_address("t:-0.5", evL)[1]["n"] == 1      # t: négatif accepté (anacrouse)
assert k.resolve_focus_address("t:-0.4", evL)[1]["n"] == 1
assert k.resolve_focus_address("t:0", evL)[1]["n"] == 2         # t:0 -> 1re case (t=0)
with contextlib.redirect_stderr(io.StringIO()):
    svgsL = k.render_svg(songL, layout="tuto",
                         focus={"page": 2, "dan": 1, "case": 0, "part": "B",
                                "token": "/巭", "color": "#e63946"})
mL = re.search(r'<rect x="(-?[0-9.]+)" y="(-?[0-9.]+)" width="([0-9.]+)" height="([0-9.]+)"[^>]*stroke="#e63946"', svgsL[1])
assert mL, "focus /B (anacrouse) : rectangle absent"
assert abs(float(mL.group(1)) + float(mL.group(3)) / 2 - ml) < 1e-3, "centré sur le bord gauche (ml)"
print("OK focus anticipé /B (straddle de tête, t=-0,5, case 0) : carte + t: négatif + rect bord gauche")

# Non-régression : render_svg sans focus inchangé (le focus ne touche que tuto)
with contextlib.redirect_stderr(io.StringIO()):
    for lay in ("vertical", "horizontal", "nomura", "chindami", "mega"):
        a = k.render_svg(k.parse_kkml(SRC), layout=lay)
        b = k.render_svg(k.parse_kkml(SRC), layout=lay, focus={"page": 2, "dan": 1, "case": 1,
                                                                "token": "中", "color": "#e63946"})
        assert a == b, lay
print("OK focus ignoré hors layout tuto (render_svg identique)")

# --------------------------------------------------------------------------- #
# 4. CLI (subprocess) : mono-page unique, nommage par n, erreurs, --events-map
# --------------------------------------------------------------------------- #
def run_cli(args, cwd):
    return subprocess.run([sys.executable, str(KKML2SVG)] + args,
                          capture_output=True, text=True, cwd=cwd)

with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    src = td / "morceau.kkml"
    src.write_text(SRC, encoding="utf-8")

    # --events-map : export complet trié par n
    r = run_cli([str(src), "-l", "tuto", "--events-map", str(td / "map.json")], td)
    assert r.returncode == 0 and "INFO" in r.stderr, r.stderr
    data = json.loads((td / "map.json").read_text(encoding="utf-8"))
    assert data["count"] == 10 and data["layout"] == "tuto" and data["cols"] == 8
    assert data["speed"] == 104   # B1 : tempo défaut 104 BPM (SRC sans @speed), t en beats
    evs = data["events"]
    assert [e["n"] for e in evs] == list(range(1, 11))
    assert all(set(e) == {"n", "t", "dan", "case", "page", "section", "token", "nature", "part"}
               for e in evs)
    assert any(e["nature"] == "gobu" and e["t"] == 1.5 for e in evs)
    print("OK --events-map : JSON complet trié par n, chaque n a son t")

    # mono-page par défaut : <base>-focus-<adresse>.svg, une seule page, rectangle
    before = set(td.glob("*.svg"))
    r = run_cli([str(src), "-l", "tuto", "-F", "3"], td)
    assert r.returncode == 0, r.stderr
    out = td / "morceau-focus-3.svg"
    assert out.exists() and set(td.glob("*.svg")) - before == {out}, list(td.glob("*.svg"))
    svg3 = out.read_text(encoding="utf-8")
    assert svg3.count('stroke="#e63946"') == 1
    # n: et t: désignent le même glyphe, et le nom sans -o utilise le n RÉSOLU
    out_t = td / "morceau-focus-3.svg"      # t:1.5 -> n=3 : seul le numéro compte
    out_t.unlink(missing_ok=True)
    before = set(td.glob("*.svg"))
    r = run_cli([str(src), "-l", "tuto", "-F", "t:1.5"], td)
    assert r.returncode == 0, r.stderr
    assert out_t.exists() and set(td.glob("*.svg")) - before == {out_t}, list(td.glob("*.svg"))
    svgt = out_t.read_text(encoding="utf-8")
    assert re.search(r'<rect [^>]*stroke="#e63946"[^>]*/>', svg3).group(0) == \
           re.search(r'<rect [^>]*stroke="#e63946"[^>]*/>', svgt).group(0), "n:3 et t:1.5 = même glyphe"
    # -o explicite = nom exact
    r = run_cli([str(src), "-l", "tuto", "-F", "n:3", "-o", str(td / "exact.svg")], td)
    assert r.returncode == 0 and (td / "exact.svg").exists()
    # --focus-color
    r = run_cli([str(src), "-l", "tuto", "-F", "1", "--focus-color", "#00ff00",
                 "-o", str(td / "vert.svg")], td)
    assert r.returncode == 0 and '#00ff00' in (td / "vert.svg").read_text(encoding="utf-8")
    # --focus 0 : page de titre seule, sans rectangle
    r = run_cli([str(src), "-l", "tuto", "-F", "0", "-o", str(td / "titre.svg")], td)
    assert r.returncode == 0 and "e63946" not in (td / "titre.svg").read_text(encoding="utf-8")
    with contextlib.redirect_stderr(io.StringIO()):
        ref = k.render_svg(k.parse_kkml(SRC), layout="tuto")
    assert (td / "titre.svg").read_text(encoding="utf-8") == ref[0], "page 1 = titre"
    # pas de multi-page en cas de focus : --all-pages n'existe plus (option supprimée)
    r = run_cli([str(src), "-l", "tuto", "-F", "3", "--all-pages"], td)
    assert r.returncode != 0 and "unrecognized arguments" in r.stderr
    print("OK CLI : toujours UN seul fichier en cas de focus (<base>-focus-<n>.svg, n résolu), "
          "-o exact, --focus-color, -F 0 = titre sans rectangle, --all-pages supprimé")

    # aucune correspondance : aucun fichier, ERROR, exit 1
    for bad in ("t:2.6", "x:3", "n:-1"):
        target = td / "nope.svg"
        if target.exists():
            target.unlink()
        r = run_cli([str(src), "-l", "tuto", "-F", bad, "-o", str(target)], td)
        assert r.returncode == 1 and "kkml2svg: ERROR:" in r.stderr and not target.exists(), (bad, r.stderr)
    # n > dernier événement : INFO + page de fin (ご清聴ありがとうございました) sans rectangle + exit 0
    r = run_cli([str(src), "-l", "tuto", "-F", "11", "-o", str(td / "fin.svg")], td)
    assert r.returncode == 0 and "kkml2svg: INFO:" in r.stderr and "page de fin" in r.stderr
    fin = (td / "fin.svg").read_text(encoding="utf-8")
    assert fin == ref[-1] and "e63946" not in fin and "ご清聴ありがとうございました" in fin
    print("OK aucune correspondance = exit 1 sans fichier (ERROR) ; n>dernier = INFO + exit 0, page de fin sans rectangle")

    # layout non supporté : WARNING + rendu normal byte-identique + exit 0
    r0 = run_cli([str(src), "-l", "vertical", "-o", str(td / "v0.svg")], td)
    r1 = run_cli([str(src), "-l", "vertical", "-F", "3", "-o", str(td / "v1.svg")], td)
    assert r1.returncode == 0 and "kkml2svg: WARNING: --focus non supporté pour ce layout" in r1.stderr
    assert (td / "v0.svg").read_bytes() == (td / "v1.svg").read_bytes(), "rendu byte-identique"
    # focus anticipé -/B en 1re case (t=0,5) via CLI : -F 1 et -F t:0.5 rendent le rectangle
    srcG = td / "anticipe.kkml"
    srcG.write_text("@title t\n::tab\n-/巭 合 五\n::\n", encoding="utf-8")
    r = run_cli([str(srcG), "-l", "tuto", "-F", "1"], td)
    assert r.returncode == 0 and 'stroke="#e63946"' in (td / "anticipe-focus-1.svg").read_text(encoding="utf-8")
    r = run_cli([str(srcG), "-l", "tuto", "-F", "t:0.5", "-o", str(td / "anticipe-t05.svg")], td)
    assert r.returncode == 0 and 'stroke="#e63946"' in (td / "anticipe-t05.svg").read_text(encoding="utf-8")
    # straddle de tête /B (anacrouse t=-0,5) via CLI
    srcL = td / "lead.kkml"
    srcL.write_text("@title t\n::tab\n/巭 合 五\n::\n", encoding="utf-8")
    r = run_cli([str(srcL), "-l", "tuto", "-F", "1"], td)
    assert r.returncode == 0 and 'stroke="#e63946"' in (td / "lead-focus-1.svg").read_text(encoding="utf-8")
    r = run_cli([str(srcL), "-l", "tuto", "-F", "t:-0.5", "-o", str(td / "lead-t.svg")], td)
    assert r.returncode == 0 and 'stroke="#e63946"' in (td / "lead-t.svg").read_text(encoding="utf-8")
    print("OK CLI focus anticipé /B (straddle de tête, t=-0,5) : -F 1 et -F t:-0.5 = rectangle bord gauche")
    print("OK CLI focus anticipé -/B en 1re case : -F 1 et -F t:0.5 = rectangle sur la sous-note B")
    print("OK --focus sur layout non tuto : WARNING + rendu byte-identique + exit 0")

# --------------------------------------------------------------------------- #
# 5. Échantillon réel avec gobu (かぎやで風節, tuto) : n et t = même glyphe
# --------------------------------------------------------------------------- #
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    shutil.copy(KAGI, td / "kagi.kkml")
    r = run_cli([str(td / "kagi.kkml"), "-l", "tuto", "--events-map", str(td / "m.json")], td)
    assert r.returncode == 0
    evs = json.loads((td / "m.json").read_text(encoding="utf-8"))["events"]
    gobu = [e for e in evs if e["nature"] == "gobu" and e["token"] == "合/尺:|"]
    assert [(e["n"], e["t"], e["part"]) for e in gobu] == [(8, 7, "A"), (9, 7.5, "B")], gobu
    r = run_cli([str(td / "kagi.kkml"), "-l", "tuto", "-F", "9", "-o", str(td / "n9.svg")], td)
    r = run_cli([str(td / "kagi.kkml"), "-l", "tuto", "-F", "t:7.5", "-o", str(td / "t75.svg")], td)
    assert r.returncode == 0
    rn = re.search(r'<rect [^>]*stroke="#e63946"[^>]*/>', (td / "n9.svg").read_text(encoding="utf-8")).group(0)
    rt = re.search(r'<rect [^>]*stroke="#e63946"[^>]*/>', (td / "t75.svg").read_text(encoding="utf-8")).group(0)
    assert rn == rt, "n=9 et t=7.5 doivent désigner le même glyphe (合/尺:|, partie B)"
    # le rectangle encadre la note à cheval B (bordure droite de la case 8 du dan 1)
    cell_w = (1280 - 32) / 8.25
    ml = (1280 - 8 * cell_w) / 2
    bord = ml + 8 * cell_w
    fx = float(re.search(r'x="([0-9.]+)"', rn).group(1))
    fw = float(re.search(r'width="([0-9.]+)"', rn).group(1))
    assert fx + fw > bord and fx < bord, (fx, fw, bord)
    print("OK échantillon réel (かぎやで風節) : gobu 合/尺:| = n=8 (t=7, A) / n=9 (t=7,5, B) ; "
          "-F 9 et -F t:7.5 rendent le même rectangle autour de la note à cheval")

print("\nTous les tests focus passent.")
