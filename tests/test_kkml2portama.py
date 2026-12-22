# -*- coding: utf-8 -*-
"""Tests de kkml2portama.py (KKML -> JSON Portama, v1) + kkml_split (medley ->
N JSON, un par chanson ::song).

- une case KKML = une paire de cellules (principale/à cheval) : A -> main seule ;
  A/B -> main + straddle isSmall ; A:B -> main isSmall + straddle ; As -> main
  isSmall seule ; -/B -> straddle seule ; -/. -> paire vide ; ⚪ -> U+E030 ;
  A+B -> note + note2 ; marques |: :| (: :) -> repeat/vocalRep flags sur la cellule ;
- suffixes : ' * -> orn u, " -> nu, ^ -> k (v < = -> WARNING) ; ♯/♭ -> acc ;
  ①-④ -> yubii ; position hors carte PUA -> WARNING + cellule vide ;
- ::vocal -> allRubyData (3 caractères/paire) + vocalPosMarkers (mid par défaut) ;
- ::lyrics -> allLyricsData {"1": [frame par couplet]} ; sans paroles -> placeholder ;
- métas : @title ruby -> base[lecture] ; @choshi -> 5 codes ; @speed/@rhythm/
  @rhythm_mode/@musicno/@chogen (ou @base_note) -> champs ; trackCount =
  @vocal_track_count ou nb de couplets si boucle vocale, sinon 1 ;
  @track_count -> WARNING (non représentable) ; cellsPerDan = @cells_per_dan x2 ;
- round-trip : samples/portama-json/*.json + fixtures -> portama2kkml -> kkml2portama
  -> score + métas identiques (après normalisation des artefacts documentés :
  paires/cellules vides terminales, orn sur cellule sans note perdu par portama2kkml,
  dans vides terminaux) ; samples/kkml/*.kkml -> JSON -> portama2kkml -> tokens
  (normalisés : `-` terminaux, ⚪/○, `s:` de portama2kkml sur main isSmall) ;
- medley -> un JSON par ::song (via kkml_split).

Usage :
    python3 tests/test_kkml2portama.py
"""
import contextlib
import glob
import io
import json
import re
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
import kkml_split as sp
import kkml2portama as c2p

K2P = ROOT / "kkml2portama.py"
GO = "合"
SHI = "四"
KOU = "工"
GO5 = "五"


def conv(text):
    with contextlib.redirect_stderr(io.StringIO()):
        return c2p.convert_kkml_to_portama(text)


# --------------------------------------------------------------------------- #
# 1. Cases -> paires de cellules
# --------------------------------------------------------------------------- #
SRC = f"""@title T
@speed 120
@cells_per_dan 4

::tab
{GO} {SHI}/{KOU} {GO}:{GO5} {GO}s -/工 ⚪ . {GO}+{KOU}
::
"""
d = conv(SRC)[0]
E = lambda cp: chr(cp)
sc = d["score"][0]
pairs = [(sc[i], sc[i + 1]) for i in range(0, len(sc), 2)]
# A -> main seule, straddle vide isSmall
assert pairs[0] == ({"note": E(0xE000)}, {"note": "", "isSmall": True}), pairs[0]
# A/B gobu -> main + straddle isSmall
assert pairs[1] == ({"note": E(0xE010)}, {"note": E(0xE020), "isSmall": True}), pairs[1]
# A:B hayabiki -> main isSmall + straddle isSmall
assert pairs[2] == ({"note": E(0xE000), "isSmall": True}, {"note": E(0xE021), "isSmall": True}), pairs[2]  # 五 = U+E021
# As kuubanchi -> main isSmall seule
assert pairs[3] == ({"note": E(0xE000), "isSmall": True}, {"note": "", "isSmall": True}), pairs[3]
# -/B -> straddle seule
assert pairs[4] == ({"note": ""}, {"note": E(0xE020), "isSmall": True}), pairs[4]
# ⚪ -> U+E030 ; . -> paire vide ; 合+工 -> note + note2
assert pairs[5][0]["note"] == E(0xE030), pairs[5]
assert pairs[6] == ({"note": ""}, {"note": "", "isSmall": True}), pairs[6]
assert pairs[7][0] == {"note": E(0xE000), "note2": E(0xE020)}, pairs[7]
print("OK 1 cases -> paires (A, A/B, A:B, As, -/B, ⚪, ., accord) ; cellsPerDan:", d["cellsPerDan"], "numDans:", d["numDans"])

# accord kanji + suffixes + ornements + yubii + altération + marques de boucle
SRC2 = f"""@title T
::tab
|:{GO}' {SHI}♯ {KOU}^ {GO5}㊀:| (:{GO} {SHI}:)
::
"""
d = conv(SRC2)[0]
sc = d["score"][0]
pairs = [(sc[i], sc[i + 1]) for i in range(0, len(sc), 2)]
assert pairs[0][0] == {"note": E(0xE000), "orn": "u", "repeatStart": True}, pairs[0]
assert pairs[1][0] == {"note": E(0xE010), "acc": "sharp"}, pairs[1]
assert pairs[2][0] == {"note": E(0xE020), "orn": "k"}, pairs[2]                          # 工^ -> orn k
assert pairs[3][0] == {"note": E(0xE021), "yubii": 1, "repeatEnd": True}, pairs[3]       # 五⑀ :| -> yubii + repeatEnd
assert pairs[4][0] == {"note": E(0xE000), "vocalRepStart": True}, pairs[4]                # (:合
assert pairs[5][0] == {"note": E(0xE010), "vocalRepEnd": True}, pairs[5]                  # 四:)
assert pairs[4][1] == {"note": "", "isSmall": True}, pairs[4]
print("OK 1b suffixes (orn u/k, acc sharp, yubii), marques |: :| (: :) sur les cellules")

# position hors carte PUA -> WARNING + cellule vide
warns = []
with contextlib.redirect_stderr(io.StringIO()) as err:
    d = c2p.convert_kkml_to_portama("::tab\nイ六 合\n::\n")
assert "hors carte PUA" in err.getvalue()
assert d[0]["score"][0][0] == {"note": ""}, d[0]["score"][0][:2]
print("OK 1c position hors carte PUA -> WARNING + cellule vide")

# --------------------------------------------------------------------------- #
# 2. Métadonnées
# --------------------------------------------------------------------------- #
SRC3 = ("@title ｛安波節｝《あはぶし》\n@choshi 二揚げ\n@speed 173\n@rhythm 100\n@rhythm_mode 100\n"
        "@musicno 5170\n@base_note C3\n@cells_per_dan 12\n::tab\n合\n::\n")
d = conv(SRC3)[0]
assert d["title"] == "安波節[あはぶし]" and d["findname"] == "安波節", (d["title"], d["findname"])
assert d["choshi"] == "niage" and d["speed"] == "173" and d["rhythm"] == "100" and d["rhythmMode"] == "100"
assert d["musicno"] == 5170 and d["chogen"] == "5" and d["cellsPerDan"] == 24
assert d["version"] == "2.2" and d["orientation"] == "landscape" and d["trackCount"] == 1 and d["currentTrack"] == 1
# défauts sans métas
d = conv("::tab\n合\n::\n")[0]
assert d["speed"] == "104" and d["chogen"] == "5" and d["rhythm"] == "0" and d["rhythmMode"] == "0" and d["cellsPerDan"] == 24
# @base_note -> chogen esclave (C3=60 -> chogen 5 ; A3=69 -> chogen 14? non : midi-55)
d = conv("@base_note A3\n::tab\n合\n::\n")[0]
assert d["chogen"] == str(69 - 55), d["chogen"]
# @vocal_track_count -> trackCount ; boucle vocale + couplets -> trackCount = nb couplets
d = conv("@vocal_track_count 6\n::tab\n(:合 合:) 合\n::\n")[0]
assert d["trackCount"] == 6
d = conv("::tab\n(:合 合:) 合\n::\n::lyrics\n一、あ\n二、い\n三、う\n::\n")[0]
assert d["trackCount"] == 3, d["trackCount"]
# @track_count (instrumental) -> WARNING, trackCount inchangé
with contextlib.redirect_stderr(io.StringIO()) as err:
    d = c2p.convert_kkml_to_portama("@track_count 3\n::tab\n|:合 合:|\n::\n")
assert "pas de champ Portama" in err.getvalue() and d[0]["trackCount"] == 1
print("OK 2 métas : title ruby, choshi, speed/rythm/rhythmMode, musicno, chogen<->base_note, trackCount, défauts")

# métas LOCALES d'un ::song (portée hiérarchique) : exportées aussi quand le fichier
# n'a qu'UN seul ::song (pas re-découpé) — via effective_section_meta
with contextlib.redirect_stderr(io.StringIO()):
    d = conv(f"::song A\n@rhythm 0\n@vocal_track_count 7\n::tab\n|:\u5408 \u5408:|\n::\n")[0]
assert d["rhythm"] == "0" and d["trackCount"] == 7, (d["rhythm"], d["trackCount"])
# et en compilation (re-découpage kkml_split) : chaque morceau garde SA méta
with contextlib.redirect_stderr(io.StringIO()):
    ds = conv(f"@rhythm 50\n::song A\n@rhythm 0\n::tab\n\u5408\n::\n::song B\n::tab\n\u5408\n::\n")
assert [x["rhythm"] for x in ds] == ["0", "50"], [x["rhythm"] for x in ds]
print("OK 2b métas locales ::song hiérarchiques exportées (rhythm/trackCount), mono-::song compris")

# --------------------------------------------------------------------------- #
# 3. ::vocal -> allRubyData + vocalPosMarkers ; ::lyrics -> allLyricsData frames
# --------------------------------------------------------------------------- #
SRC4 = f"""@title T
::tab
{GO} {SHI} {KOU}
::

::vocal
あ (い う)
::
"""
d = conv(SRC4)[0]
ard = d["allRubyData"]["1"][0]
# forme exacte : 3 caractères par paire, texte sans parenthèses, complété d'espaces pleine chasse
assert ard == "あ　　" + "い　　" + "う　　", repr(ard)
vpm = [c.get("vocalPosMarkers") for dan in d["score"] for c in dan if c.get("vocalPosMarkers")]
assert vpm == [{"mid": "vocalStart"}, {"mid": "vocalEnd"}], vpm
# lyrics -> frames par couplet
d = conv(SRC4 + "\n::lyrics\n一、ああ|うう\n\n二、いい\n::\n")[0]
frames = d["allLyricsData"]["1"]
assert len(frames) == 2 and frames[0]["content"] == "一、ああ\nうう" and frames[1]["content"] == "二、いい", frames
# sans lyrics -> placeholder
d = conv("::tab\n合\n::\n")[0]
assert d["allLyricsData"]["1"][0]["content"] == "歌詞を入力"
print("OK 3 ::vocal -> allRubyData (3 car/paire) + vocalPosMarkers ; ::lyrics -> frames/couplet ; placeholder")

# --------------------------------------------------------------------------- #
# 4. Round-trip Portama -> KKML -> Portama sur tous les samples/fixtures
# --------------------------------------------------------------------------- #
def norm_cell(c):
    keys = ("note", "acc", "orn", "yubii", "isSmall", "repeatStart", "repeatEnd",
            "vocalRepStart", "vocalRepEnd", "note2")
    out = {kk: c.get(kk) for kk in keys if kk in c}
    if not out.get("note"):
        out.pop("orn", None)     # orn sur cellule sans note : perdu par portama2kkml (documenté)
    return out

def norm_score(score):
    dans = []
    for dan in score:
        dan = [norm_cell(c) for c in dan]
        while dan and not dan[-1].get("note") and not dan[-1].get("note2") and \
                not any(f in dan[-1] for f in ("repeatStart", "repeatEnd", "vocalRepStart", "vocalRepEnd")):
            dan.pop()
        dans.append(dan)
    while dans and not dans[-1]:
        dans.pop()
    return dans

paths = [p for p in sorted(glob.glob("samples/portama-json/*.json")) + sorted(glob.glob("tests/fixtures/portama/*.json"))
         if "puaAudioMap" not in p]
assert len(paths) >= 12
for path in paths:
    d0 = json.load(io.open(path, encoding="utf-8"))
    with contextlib.redirect_stderr(io.StringIO()):
        kkml = p2k.convert_portama_to_kkml(d0)
        d1 = c2p.convert_kkml_to_portama(kkml)[0]
    assert norm_score(d0["score"]) == norm_score(d1["score"]), path
    for f in ("speed", "chogen", "choshi", "rhythm", "rhythmMode", "trackCount", "cellsPerDan", "version"):
        assert d0.get(f) == d1.get(f), (path, f, d0.get(f), d1.get(f))
print(f"OK 4 round-trip portama2kkml->kkml2portama : score+metas identiques sur {len(paths)} fichiers")

# --------------------------------------------------------------------------- #
# 5. Round-trip KKML -> Portama -> KKML sur les samples/kkml (tokens ::tab)
# --------------------------------------------------------------------------- #
def tab_flat(text):
    out, cur = [], None
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("::"):
            cur = s[2:].strip().split(None, 1)[0] if s != "::" else None
            continue
        if cur == "tab" and s and not s.startswith("@") and not s.startswith("#"):
            out.extend(s.split())
    while out and out[-1] == "-":
        out.pop()
    return out

def ntok(t):
    t = t.replace("︎", "").replace("⚪", "○").replace("◯", "○")
    t = t.replace("s:", ":")      # portama2kkml émet As:B pour main isSmall + straddle
    # gobu A/B vs shuffle A:B à 2 parties : indiscernables après round-trip Portama
    # (rhythmMode='50' désormais exporté -> portama2kkml réémet A:B) -> normalisé en A/B.
    # Les ':' de marqueurs (|: :| (: :)) sont exclus (précédé de | ou (, suivi de | ou )).
    return re.sub(r"(?<![|(\[]):(?![|)])", "/", t)

for path in sorted(glob.glob("samples/kkml/*.kkml")):
    text = io.open(path, encoding="utf-8").read()
    with contextlib.redirect_stderr(io.StringIO()):
        datas = c2p.convert_kkml_to_portama(text)
        back = "\n".join(p2k.convert_portama_to_kkml(d) for d in datas)
    def tab_lines(t):
        out, cur = [], None
        for ln in t.splitlines():
            s = ln.strip()
            if s.startswith("::"):
                cur = s[2:].strip().split(None, 1)[0] if s != "::" else None
                continue
            if cur == "tab" and s and not s.startswith("@") and not s.startswith("#"):
                out.append(s.split())
        return out
    def norm_lines(lines):
        out = []
        for ln in lines:
            ln = [ntok(x) for x in ln]
            if ln and ln[0].startswith("/"):  # straddle de tête /X : non représentable en Portama (WARNING)
                ln.pop(0)
            while ln and ln[-1] == "-":     # portama2kkml lâche les `-` terminaux
                ln.pop()
            out.append(ln)
        return out
    l0n = norm_lines(tab_lines(text))
    l1n = norm_lines(tab_lines(back))
    assert l0n == l1n, (path, [(a, b) for a, b in zip(l0n, l1n) if a != b][:2])
print(f"OK 5 round-trip kkml->portama->kkml : tokens ::tab identiques sur {len(glob.glob('samples/kkml/*.kkml'))} samples (normalisés)")

# --------------------------------------------------------------------------- #
# 6. Medley -> un JSON par ::song ; CLI
# --------------------------------------------------------------------------- #
med = MEDLEY = ROOT / "samples" / "kkml" / "園田エイサーメドレー（PSC版）.kkml"
with contextlib.redirect_stderr(io.StringIO()):
    datas = c2p.convert_kkml_to_portama(med.read_text(encoding="utf-8"))
assert len(datas) == 10, len(datas)     # 10 blocs ::tab (11 parts dont 1 sans tab)
assert all("score" in d and "title" in d for d in datas)
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    src = td / "m.kkml"
    src.write_text(MEDLEY.read_text(encoding="utf-8"), encoding="utf-8")
    r = subprocess.run([sys.executable, str(K2P), str(src)], capture_output=True, text=True, cwd=td)
    assert r.returncode == 0 and len(list(td.glob("m-*.json"))) == 10, r.stderr
    d = json.loads((td / "m-1.json").read_text(encoding="utf-8"))
    assert d["title"] and d["score"]
    # morceau simple : <base>.json ; -o ; stdin -> stdout
    simple = td / "s.kkml"
    simple.write_text("@title T\n@speed 90\n::tab\n合 四\n::\n", encoding="utf-8")
    r = subprocess.run([sys.executable, str(K2P), str(simple)], capture_output=True, text=True, cwd=td)
    assert r.returncode == 0 and (td / "s.json").exists()
    d = json.loads((td / "s.json").read_text(encoding="utf-8"))
    assert d["speed"] == "90" and d["score"][0][0]["note"] == ""
    r = subprocess.run([sys.executable, str(K2P), "-o", str(td / "o.json"), str(simple)], capture_output=True, text=True, cwd=td)
    assert r.returncode == 0 and (td / "o.json").exists()
    r = subprocess.run([sys.executable, str(K2P), "-"], input="@title T\n::tab\n合\n::\n",
                       capture_output=True, text=True, cwd=td)
    assert r.returncode == 0 and json.loads(r.stdout)["score"][0][0]["note"] == ""
    # entrée absente -> ERROR exit 1
    r = subprocess.run([sys.executable, str(K2P), str(td / "nope.kkml")], capture_output=True, text=True, cwd=td)
    assert r.returncode == 1 and "kkml2portama: ERROR:" in r.stderr
print("OK 6 medley -> 10 JSON (un par ::song) ; CLI <base>.json / -o / stdin->stdout / ERROR exit 1")

print("\nTous les tests kkml2portama passent.")
