# -*- coding: utf-8 -*-
"""Tests B3 : lecteur HTML (--player) + moteur de navigation expand_playback.

- expand_playback(events, controls) : séquence de lecture expansée {n, t} —
  boucle [t_start, t_end] de passes p jouée p fois EN TOUT, puis on continue ;
  t = onset absolu en beats dans la lecture expansée. Export JSON --events-map
  (champ "sequence").
- build_player_html / --player [FICHIER.html] (layout tuto) : HTML autonome
  embarquant pages SVG + carte + contrôles + séquence + rectangles de focus ;
  position 0 = page de titre, n > dernier = page de fin ; clavier <-/->, molette,
  lecture au tempo (@speed BPM, t en beats). Layout non tuto = WARNING + rendu
  SVG normal, exit 0.

Usage :
    python3 tests/test_player.py
"""
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import kkml2svg as k

KKML2SVG = ROOT / "kkml2svg.py"
GO = "合"


def seq_of(src):
    with contextlib.redirect_stderr(io.StringIO()):
        s = k.parse_kkml(src)
        return k.expand_playback(k.build_events_map(s), k.build_control_map(s))


# --------------------------------------------------------------------------- #
# 1. expand_playback (moteur de navigation B2)
# --------------------------------------------------------------------------- #
# pas de boucle : identité
assert seq_of("@title t\n::tab\n合 五 中\n::\n") == \
    [{"n": 1, "t": 0}, {"n": 2, "t": 1}, {"n": 3, "t": 2}]
# boucle instrumentale t=0..2, passes=2 : corps x2 puis le reste (t absolus)
assert seq_of("@title t\n::tab\n|:合 合 合:| 合\n::\n") == \
    [{"n": 1, "t": 0}, {"n": 2, "t": 1}, {"n": 3, "t": 2},
     {"n": 1, "t": 3}, {"n": 2, "t": 4}, {"n": 3, "t": 5}, {"n": 4, "t": 6}]
# boucle sur tout le morceau : morceau x2 en tout
s = seq_of("@title t\n::tab\n|:合 合:|\n::\n")
assert [x["n"] for x in s] == [1, 2, 1, 2] and [x["t"] for x in s] == [0, 1, 2, 3], s
# boucle vocale : passes = nb de couplets (2 ici)
assert seq_of("@title t\n::tab\n中 (:合 合:) 合\n::\n::lyrics\n一、あ\n\n二、い\n::\n") == \
    [{"n": 1, "t": 0}, {"n": 2, "t": 1}, {"n": 3, "t": 2},
     {"n": 2, "t": 3}, {"n": 3, "t": 4}, {"n": 4, "t": 5}]
# surcharge @track_count 3
s = seq_of("@track_count 3\n::tab\n|:合 合:|\n::\n")
assert [x["n"] for x in s] == [1, 2, 1, 2, 1, 2], s
# gobu dans la boucle : A et B répétés (2 événements distincts)
s = seq_of("@title t\n::tab\n|:合/尻 合:|\n::\n")
assert [(x["n"], x["t"]) for x in s] == [(1, 0), (2, 0.5), (3, 1), (1, 2), (2, 2.5), (3, 3)], s
print("OK expand_playback : identité, boucle x2, boucle globale x2, vocal x couplets, "
      "@track_count, gobu A/B dans la boucle")

# --------------------------------------------------------------------------- #
# 2. build_player_html : données embarquées
# --------------------------------------------------------------------------- #
SRC = ("@title c\n@speed 120\n::tab\n"
       "中 五/尻 - ◯ 四+五 八:七 八:七:六 .\n"
       "::\n")
with contextlib.redirect_stderr(io.StringIO()):
    song = k.parse_kkml(SRC)
    html = k.build_player_html(song)
m = re.search(r"const DATA = (\{.*?\});\n", html, re.S)
assert m, "DATA embarqué absent"
data = json.loads(m.group(1))
assert data["title"] == "c" and data["speed"] == 120 and data["W"] == 1280 and data["H"] == 720
assert len(data["pages"]) == 3                      # titre + tab + page de fin
assert all(pg.startswith("<?xml") and pg.rstrip().endswith("</svg>") for pg in data["pages"])
assert len(data["events"]) == 10 and len(data["rects"]) == 10
assert data["sequence"] == [{"n": i, "t": t} for i, t in
                            zip(range(1, 11), [0, 1, 1.5, 2, 3, 4, 4.75, 5, 5.5, 5.75])], data["sequence"]
assert data["controls"][-1]["kind"] == "song_end"
# JS : navigation clavier/molette, position 0 = titre, page de fin, lecture au tempo
for needle in ("ArrowRight", "ArrowLeft", "wheel", "SEQ.length + 1", "60000 / SPEED", "page de fin"):
    assert needle in html, needle
# les rectangles du player = géométrie du rectangle de focus (render_svg --focus)
with contextlib.redirect_stderr(io.StringIO()):
    focused = k.render_svg(k.parse_kkml(SRC), layout="tuto",
                           focus={"page": 2, "dan": 1, "case": 2, "part": "B",
                                  "token": "五/尻", "color": "#e63946"})
mfr = re.search(r'<rect x="([0-9.]+)" y="([0-9.]+)" width="([0-9.]+)" height="([0-9.]+)" '
                r'fill="none" stroke="#e63946"', focused[1])
assert mfr, "rect focus absent"
fx, fy, fw, fh = (float(mfr.group(i)) for i in range(1, 5))
r = data["rects"]["3"]                              # n=3 = gobu B (t=1,5)
assert abs(r[0] - fx) < 1e-3 and abs(r[1] - fy) < 1e-3, (r, (fx, fy, fw, fh))
assert abs(r[2] - fw) < 1e-3 and abs(r[3] - fh) < 1e-3, (r, (fx, fy, fw, fh))
print("OK build_player_html : pages+carte+séquence+rects embarquées, speed=120, "
      "rect player = rect focus (gobu B), JS <-/->/molette/lecture au tempo")

# --------------------------------------------------------------------------- #
# 3. CLI : --player (défaut <base>-player.html, -o non requis), non-tuto = WARNING
# --------------------------------------------------------------------------- #
def run_cli(args, cwd):
    return subprocess.run([sys.executable, str(KKML2SVG)] + args,
                          capture_output=True, text=True, cwd=cwd)

with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    src = td / "morceau.kkml"
    src.write_text(SRC, encoding="utf-8")
    r = run_cli([str(src), "-l", "tuto", "--player"], td)
    assert r.returncode == 0 and "OK:" in r.stderr, r.stderr
    out = td / "morceau-player.html"
    assert out.exists() and "const DATA =" in out.read_text(encoding="utf-8")
    # --events-map exporte aussi la séquence expansée
    r = run_cli([str(src), "-l", "tuto", "--events-map", str(td / "map.json")], td)
    data = json.loads((td / "map.json").read_text(encoding="utf-8"))
    assert len(data["sequence"]) == 10 and data["sequence"][2] == {"n": 3, "t": 1.5}
    # nom explicite
    r = run_cli([str(src), "-l", "tuto", "--player", str(td / "lecteur.html")], td)
    assert r.returncode == 0 and (td / "lecteur.html").exists()
    # layout non tuto : WARNING + rendu SVG normal, exit 0, pas de HTML
    r = run_cli([str(src), "-l", "vertical", "--player", str(td / "p.html"), "-o", str(td / "v.svg")], td)
    assert r.returncode == 0 and "kkml2svg: WARNING: --player non supporté pour ce layout" in r.stderr
    assert (td / "v.svg").exists() and not (td / "p.html").exists()
print("OK CLI : --player (défaut <base>-player.html / nom explicite), --events-map "
      '+ champ "sequence", non-tuto = WARNING + SVG normal + exit 0')

print("\nTous les tests B3 (player) passent.")
