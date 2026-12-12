# -*- coding: utf-8 -*-
"""Tests B2 : événements de contrôle dans la carte (build_control_map, --events-map).

La carte reste LINÉAIRE : les contrôles (boucles |: :| et (: :), fins de morceau)
sont exportés à part, sans n (les événements = notes/silences seules, cf.
tests/test_focus.py). Un moteur de navigation (B3/C1/D1) expansionne les
boucles à partir de ces marques, comme Portama (trackCount/currentTrack).

passes par défaut (arbitrage 2026-12-01) : boucle instrumentale |: :| = 2
passages en tout, puis le reste de la chanson et arrêt ; boucle vocale (: :)
= nombre de couplets de la section (hors hayashi = ligne ::lyrics entièrement
entre parenthèses), repli 2 si la section n'a pas de paroles.

Usage :
    python3 tests/test_controls.py
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import kkml2svg as k
import portama2kkml as p2k

KKML2SVG = ROOT / "kkml2svg.py"
PORTAMA_DJ = ROOT / "tests" / "fixtures" / "portama" / "danjukari-yushi.json"
PORTAMA_TJ = ROOT / "tests" / "fixtures" / "portama" / "tenyo-bushi.json"

GO = "合"   # 合

# --------------------------------------------------------------------------- #
# 1. Boucles attachées aux notes, marqueurs purs, boucle vocale, couplets/hayashi
# --------------------------------------------------------------------------- #
SRC = ("@title t\n::tab\n"
       "|:" + GO + " " + GO + " " + GO + ":| (:中 " + GO + ":) |: :|\n"
       "::\n"
       "::lyrics\n"
       "一、あいうえお\nかきくけこ\n"
       "\n"
       "(はやし)\n"
       "\n"
       "さしすせそ\n"
       "::\n")
with contextlib.redirect_stderr(io.StringIO()):
    song = k.parse_kkml(SRC)
    controls = k.build_control_map(song)
    events = k.build_events_map(song)
got = [(c["kind"], c["t"], c["case"], c.get("passes")) for c in controls]
assert got == [
    ("loop_start", 0, 1, 2),        # |:合 — boucle instrumentale, 2 passages en tout
    ("loop_end", 2, 3, None),       # 合:|
    ("vocal_loop_start", 3, 4, 2),  # (:中 — boucle vocale = 2 couplets (hayashi exclu)
    ("vocal_loop_end", 4, 5, None), # 合:)
    ("loop_start", 5, 6, 2),        # |: pur : 1 temps, contrôle, pas d'événement
    ("loop_end", 6, 7, None),       # :| pur
    ("song_end", 7, 7, None),       # fin de morceau (section unique, titre None)
], got
# les contrôles ne créent PAS d'événements : n reste réservé aux notes/silences
assert [e["n"] for e in events] == [1, 2, 3, 4, 5], events
assert [e["t"] for e in events] == [0, 1, 2, 3, 4], events   # marqueurs purs t=5,6 sans n
# champs complets
for c in controls:
    assert set(c) - {"passes"} == {"kind", "t", "dan", "case", "page", "section", "token"}, c
    assert c["dan"] == 1 and c["page"] == 2, c
assert controls[0]["token"] == "|:" + GO and controls[-1]["token"] is None
print("OK contrôles : boucles sur notes + marqueurs purs, passes=2 (instr.) / "
      "2 couplets hors hayashi (vocal), song_end, temps consommés, pas de n")

# --------------------------------------------------------------------------- #
# 2. Medley : fin de morceau par section ::song ; cases vides hors temps
# --------------------------------------------------------------------------- #
SRC2 = "@title m\n::song A\n::tab\n" + GO + " " + GO + "\n::\n::song B\n::tab\n- 五\n::\n"
with contextlib.redirect_stderr(io.StringIO()):
    song2 = k.parse_kkml(SRC2)
    c2 = k.build_control_map(song2)
    e2 = k.build_events_map(song2)
assert [(c["kind"], c["t"], c["dan"], c["case"], c["section"]) for c in c2] == [
    ("song_end", 2, 1, 2, "A"),     # fin du morceau A (après ses 2 temps)
    ("song_end", 3, 2, 2, "B"),     # B : case vide '-' hors temps, 五 à t=2, fin à t=3
], c2
assert [(e["n"], e["t"], e["section"]) for e in e2] == [(1, 0, "A"), (2, 1, "A"), (3, 2, "B")], e2
print("OK medley : song_end par section ::song, case vide entre morceaux hors temps")

# 2b. Boucle vocale sans couplet renseigné (ex. 仲順流[ちゅんじゅんなが]り :
#     allLyricsData = placeholder "歌詞を入力" seul) : 1 seul passage (lecture simple)
with contextlib.redirect_stderr(io.StringIO()):
    c3 = k.build_control_map(k.parse_kkml("@title t\n::tab\n(:合 合:)\n::\n"))
assert [(c["kind"], c.get("passes")) for c in c3 if "vocal" in c["kind"]] == \
    [("vocal_loop_start", 1), ("vocal_loop_end", None)], c3
print("OK boucle vocale sans couplet renseigné : passes=1 (lecture simple)")

# 2d. Surcharge des passes par métadonnées inspirées de Portama (champ JSON trackCount)
with contextlib.redirect_stderr(io.StringIO()):
    s5 = k.parse_kkml("@track_count 3\n@vocal_track_count 4\n::tab\n|:合 合:| (:合 合:)\n::\n"
                      "::lyrics\n一、あ\n\n二、い\n::\n")
    assert s5.meta["track_count"] == "3" and s5.meta["vocal_track_count"] == "4"
    c5 = k.build_control_map(s5)
assert [(c["kind"], c.get("passes")) for c in c5 if c["kind"].endswith("start")] == \
    [("loop_start", 3), ("vocal_loop_start", 4)], c5   # @vocal_track_count prime sur les 2 couplets
# alias Portama @trackCount SUPPRIMÉ (2026-12-11) : ignoré, passes = défaut 2
with contextlib.redirect_stderr(io.StringIO()):
    s6 = k.parse_kkml("@trackCount 5\n::tab\n|:合 合:|\n::\n")
    assert "track_count" not in s6.meta
    c6 = k.build_control_map(s6)
assert [c["passes"] for c in c6 if c["kind"] == "loop_start"] == [2], c6
# invalides -> WARNING + défaut (2 / 1 sans paroles)
err = io.StringIO()
with contextlib.redirect_stderr(err):
    c7 = k.build_control_map(k.parse_kkml("@track_count 0\n@vocal_track_count abc\n::tab\n|:合 (:合 合:) 合:|\n::\n"))
assert [(c["kind"], c.get("passes")) for c in c7 if c["kind"].endswith("start")] == \
    [("loop_start", 2), ("vocal_loop_start", 1)], c7
assert err.getvalue().count("kkml2svg: WARNING:") == 2, err.getvalue()
assert "@track_count" in err.getvalue() and "@vocal_track_count" in err.getvalue(), err.getvalue()
print("OK surcharge des passes : @track_count / @vocal_track_count (alias @trackCount supprimé), "
      "invalides = WARNING + défaut")

# 2e. Portée HIÉRARCHIQUE (comme @rhythm, PR #158) : @track_count/@vocal_track_count locaux
#     à un bloc ::song surchargent la méta globale pour CE morceau (effective_section_meta)
with contextlib.redirect_stderr(io.StringIO()):
    s8 = k.parse_kkml("@track_count 4\n@vocal_track_count 5\n"
                      "::song A\n@track_count 3\n@vocal_track_count 2\n::tab\n|:\u5408 \u5408:| (:\u5408 \u5408:) \u5408\n::\n"
                      "::lyrics\n\u4e00\u3001a\n\n\u4e8c\u3001b\n::\n"
                      "::song B\n::tab\n|:\u5408 \u5408:| (:\u5408 \u5408:) \u5408\n::\n"
                      "::lyrics\n\u4e00\u3001a\n::\n")
    assert s8.blocks[0].meta == {"track_count": "3", "vocal_track_count": "2"}, s8.blocks[0].meta
    c8 = k.build_control_map(s8)
    e8 = k.expand_playback(k.build_events_map(s8), c8)
assert [(c["section"], c["kind"], c.get("passes")) for c in c8 if c["kind"].endswith("start")] == \
    [("A", "loop_start", 3), ("A", "vocal_loop_start", 2),
     ("B", "loop_start", 4), ("B", "vocal_loop_start", 5)], c8   # B hérite du global (4 / 5)
assert [x["n"] for x in e8] == [1, 2, 1, 2, 1, 2, 3, 4, 3, 4, 5,      # A : instr x3, vocal x2
                               6, 7, 6, 7, 6, 7, 6, 7, 8, 9, 8, 9, 8, 9, 8, 9, 8, 9, 10], e8  # B : instr x4, vocal x5
print("OK 2e passes hiérarchiques : @track_count/@vocal_track_count par ::song (local > global > défaut)")

# 2f. Les anciens marqueurs |( )| (vocalRep legacy) sont supprimés (2026-12-10) :
#     plus de vocal_loop_start/end, token non reconnu ; (: :) inchangé
err = io.StringIO()
with contextlib.redirect_stderr(err):
    s9 = k.parse_kkml("@title t\n::tab\n|(\u5408 )| (:\u4e2d \u4e2d:) \u5408\n::\n")
    c9 = k.build_control_map(s9)
assert not any("vocal" in c["kind"] for c in c9 if "|(" in (c.get("token") or "")), c9
assert [(c["kind"]) for c in c9 if "vocal" in c["kind"]] == ["vocal_loop_start", "vocal_loop_end"], c9  # (: :) seul
assert k._strip_repeat_marks("|(")[3] is False and k._strip_repeat_marks("\u5408)|")[4] is False
assert "non reconnu" in err.getvalue() or "ignoré" in err.getvalue(), err.getvalue()
print("OK 2f : |( )| supprimés (non reconnus, plus de boucle vocale), (: :) intact")

# 2c. Accordage exotique (ex. @choshi ichiniage, vu sur てぃんさぐぬ花) : simple
#     métadonnée, AUCUN effet sur la carte de contrôle (fixture non conservée)
with contextlib.redirect_stderr(io.StringIO()):
    c4 = k.build_control_map(k.parse_kkml("@choshi ichiniage\n::tab\n|:合 合 合:| 合\n::\n"))
assert [(c["kind"], c["t"], c.get("passes")) for c in c4] == [
    ("loop_start", 0, 2), ("loop_end", 2, None), ("song_end", 4, None)], c4
print("OK accordage exotique (@choshi quelconque) : sans effet sur la carte")

# --------------------------------------------------------------------------- #
# 3. Exemple réel Portama (だんじゅかりゆし) : portama2kkml -> KKML -> carte
#    boucle instrumentale |:中 … 巭:| (dan 1, cases 1..8) : 2 passages en tout,
#    puis le reste de la chanson (73 temps) et arrêt (song_end à t=73)
# --------------------------------------------------------------------------- #
data = json.loads(PORTAMA_DJ.read_text(encoding="utf-8"))
with contextlib.redirect_stderr(io.StringIO()):
    kkml_text = p2k.convert_portama_to_kkml(data)
    song_dj = k.parse_kkml(kkml_text)
    c_dj = k.build_control_map(song_dj)
loops = [c for c in c_dj if c["kind"].startswith("loop")]
assert [(c["kind"], c["t"], c["dan"], c["case"], c.get("passes")) for c in loops] == \
    [("loop_start", 0, 1, 1, 2), ("loop_end", 7, 1, 8, None)], loops
assert c_dj[-1]["kind"] == "song_end" and c_dj[-1]["t"] == 73, c_dj[-1]
with contextlib.redirect_stderr(io.StringIO()):
    ev_dj = k.build_events_map(song_dj)
assert len(ev_dj) == 73 and ev_dj[0]["token"] == "|:中"
assert ev_dj[7]["token"].endswith(":|") and ev_dj[7]["t"] == 7, ev_dj[7]
print("OK fixture Portama だんじゅかりゆし : loop_start t=0 case 1 (passes=2), "
      "loop_end t=7 case 8, song_end t=73 — 2 passages de la boucle puis le reste")

# 3b. テンヨー節 : |: :| couvre TOUT le morceau -> rendu intégralement 2 fois
#     (repeatStart 1re cellule, repeatEnd dernière cellule ; 64 temps)
data_tj = json.loads(PORTAMA_TJ.read_text(encoding="utf-8"))
with contextlib.redirect_stderr(io.StringIO()):
    song_tj = k.parse_kkml(p2k.convert_portama_to_kkml(data_tj))
    c_tj = k.build_control_map(song_tj)
    ev_tj = k.build_events_map(song_tj)
loops_tj = [c for c in c_tj if c["kind"].startswith("loop")]
assert [(c["kind"], c["t"], c["dan"], c["case"], c.get("passes")) for c in loops_tj] == \
    [("loop_start", 0, 1, 1, 2), ("loop_end", 63, 8, 8, None)], loops_tj
assert c_tj[-1]["kind"] == "song_end" and c_tj[-1]["t"] == 64, c_tj[-1]
assert len(ev_tj) == 64 and ev_tj[-1]["t"] == 63 and ev_tj[-1]["token"].endswith(":|")
# la boucle embrasse tout le morceau : loop_end = dernière case non vide
assert loops_tj[1]["t"] == ev_tj[-1]["t"] and (loops_tj[1]["dan"], loops_tj[1]["case"]) == \
    (ev_tj[-1]["dan"], ev_tj[-1]["case"])
print("OK fixture Portama テンヨー節 : boucle sur tout le morceau (t=0..63, 64 temps) "
      "-> morceau rendu intégralement 2 fois (passes=2), song_end t=64")

# 3c. 安波節 (échantillon du dépôt) : boucle instrumentale |:…:| t=0..7 (passes=2)
#     puis boucle vocale (:…:) — 6 couplets 一、…六、 dans ::lyrics -> passes=6,
#     et NON le trackCount=1 de l'export Portama (qui ne lit la boucle vocale qu'1 fois)
with contextlib.redirect_stderr(io.StringIO()):
    song_ah = k.parse_kkml((ROOT / "samples" / "kkml" / "安波節.kkml").read_text(encoding="utf-8"))
    assert k._verse_counts(song_ah) == {None: 6}, k._verse_counts(song_ah)
    c_ah = k.build_control_map(song_ah)
assert [(c["kind"], c["t"], c.get("passes")) for c in c_ah if c["kind"] == "loop_start"] == \
    [("loop_start", 0, 2)], c_ah
voc = [c for c in c_ah if "vocal" in c["kind"]]
assert [(c["kind"], c["t"], c.get("passes")) for c in voc] == \
    [("vocal_loop_start", 9, 6), ("vocal_loop_end", 52, None)], voc
assert c_ah[-1]["kind"] == "song_end" and c_ah[-1]["t"] == 53
print("OK 安波節 : boucle instrumentale passes=2 (t=0..7, puis on continue), "
      "boucle vocale passes=6 (6 couplets 一、…六、 hors hayashi) — et non trackCount=1")

# --------------------------------------------------------------------------- #
# 4. CLI : --events-map exporte aussi "controls"
# --------------------------------------------------------------------------- #
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    src = td / "m.kkml"
    src.write_text(SRC, encoding="utf-8")
    r = subprocess.run([sys.executable, str(KKML2SVG), str(src), "-l", "tuto",
                        "--events-map", str(td / "map.json")],
                       capture_output=True, text=True, cwd=td)
    assert r.returncode == 0 and "contrôle(s)" in r.stderr, r.stderr
    data = json.loads((td / "map.json").read_text(encoding="utf-8"))
    assert data["count"] == 5 and len(data["controls"]) == 7
    assert data["controls"][0]["kind"] == "loop_start" and data["controls"][0]["passes"] == 2
    assert data["controls"][2]["kind"] == "vocal_loop_start" and data["controls"][2]["passes"] == 2
    assert data["controls"][-1]["kind"] == "song_end"
print("OK CLI --events-map : champ \"controls\" (7 contrôles, passes par défaut)")

print("\nTous les tests B2 (contrôles) passent.")
