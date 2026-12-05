# -*- coding: utf-8 -*-
"""Tests de kkml_timewarp.py / kkml_doubler.py / kkml_halver.py (déformation
temporelle KKML : durées x2 ou /2 en temps, ::vocal réaligné, @speed x2 ou /2
pour conserver la durée absolue).

Règles testées (voir docstring de kkml_timewarp.py) :
- doubler : chaque case temporelle émet 2 cases (A -> A . ; A/B -> A B ;
  A:B -> A -/B ; A:B:C -> A B/C ; ⚪︎ -> ⚪︎ . ; |: :| -> |: :| .) ;
- halver : appariement des cases temporelles (A B -> A/B ; A . -> A ;
  . B -> -/B ; A/B C/D -> A:B:C:D) ; non représentable (hayabiki A:B ->
  0,375 hors EVENT_GRID, ou A/B + C -> {0, 0,25, 0,5} non canonique) ->
  WARNING + paire laissée telle quelle ; case orpheline -> WARNING ;
- case vide `-` : 0 temps, passe telle quelle (vocal accroché conservé) ;
- straddle de tête /B (anacrise t-0,5) : WARNING + conservé tel quel ;
- ::vocal réaligné (doubler : syllabes distribuées aux sous-parties ;
  halver : concaténation des tokens de la paire) ;
- @speed : x2 / /2 ; absent -> inséré (DEFAULT_SPEED x facteur) ; illisible
  -> WARNING + inchangé ;
- sémantique : carte d'événements du parser — doubler : t' = 2t, n identique,
  durée absolue t*60/speed conservée ; halver : t' = t/2 ; round-trip
  halver(doubler(x)) = x sur la carte ;
- CLI : -n (stdout), -o, réécriture en place, préfixe stderr <outil>:.

Usage :
    python3 tests/test_timewarp.py
"""
import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import kkml2svg as k
import kkml_timewarp as tw

DOUBLER = ROOT / "kkml_doubler.py"
HALVER = ROOT / "kkml_halver.py"
ANBA = ROOT / "samples" / "kkml" / "安波節.kkml"

GAP = "合"   # 合
SHI = "四"   # 四
KOU = "工"   # 工
GO = "五"    # 五
REST = "⚪"   # repos
EMPTY = "-"
SUS = "."


def warp(text, factor):
    warns, infos = [], []
    out = tw.warp_text(text, factor, warn=warns.append, info=infos.append)
    return out, warns, infos


def evmap(text):
    song = k.parse_kkml(text)
    return song, [(e["n"], e["t"]) for e in k.build_events_map(song)]


def tab_lines(text, marker="::tab"):
    """Lignes de tokens du 1er bloc ::tab d'un texte KKML."""
    lines, cur = [], None
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("::"):
            cur = s[2:].strip().split(None, 1)[0] if s != "::" else None
            if cur == "tab":
                cur = "tab"
            continue
        if cur == "tab" and s and not s.startswith("#") and not s.startswith("@"):
            lines.append(s.split())
    return lines


def voc_lines(text):
    lines, cur = [], None
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("::"):
            cur = s[2:].strip().split(None, 1)[0] if s != "::" else None
            continue
        if cur == "vocal" and s and not s.startswith("#") and not s.startswith("@"):
            lines.append(s.split())
    return lines


# --------------------------------------------------------------------------- #
# 1. Doubler : règles par nature de case
# --------------------------------------------------------------------------- #
SRC1 = f"""@format KKML
@title T
@speed 100

::tab
|:{GAP} {SHI} {KOU}/{GO} {GAP}:{KOU} {EMPTY} {REST} {SUS} {GAP}+{SHI}:|
{GAP} {SHI} {KOU} {GO}
::

::vocal
あ い う え お か - き
く け こ さ し す せ そ
::
"""
dbl, warns, infos = warp(SRC1, 2)
assert warns == [] and "@speed 200" in dbl
tl = tab_lines(dbl)
# flux aplati attendu : chaque case temporelle x2, `-` inchangée
flat = [t for ln in tl for t in ln]
assert flat == ["|:" + GAP, SUS, SHI, SUS, KOU, GO, GAP, "-/" + KOU, EMPTY,
                REST, SUS, SUS, SUS, GAP + "+" + SHI, ".:|", GAP, SUS, SHI, SUS,
                KOU, SUS, GO, SUS], flat
# repli à la largeur de la 1re ligne (8)
assert [len(ln) for ln in tl] == [8, 8, 7], tl
# vocal réaligné : meme longueur que le tab, `-` accroché conservé
vl = voc_lines(dbl)
vflat = [t for ln in vl for t in ln]
assert len(vflat) == len(flat), (vflat, flat)
assert vflat[:9] == ["あ", "-", "い", "-", "う", "-", "え", "-", "お"], vflat
print("OK 1a doubler : tokens par nature, repli, @speed x2, vocal réaligné")

# doubler : sémantique carte d'événements (t' = 2t, n identique, durée absolue)
s0, ev0 = evmap(SRC1)
s1, ev1 = evmap(dbl)
assert k.speed_bpm(s1) == 200
assert len(ev1) == len(ev0)
assert all((n, t * 2) == e or abs(t * 2 - e[1]) <= 0.25 for (n, t), e in zip(ev0, ev1)), (ev0, ev1)   # hayabiki B : 0,625x2=1,25 arrondi à 1,5 (-/B)
d0 = max(t for _, t in ev0) * 60 / k.speed_bpm(s0)
d1 = max(t for _, t in ev1) * 60 / k.speed_bpm(s1)
assert abs(d0 - d1) < 1e-9
print("OK 1b doubler : carte d'événements t'=2t, n identique, durée absolue conservée")

# --------------------------------------------------------------------------- #
# 2. Halver : appariement des cases, WARNING hors grille
# --------------------------------------------------------------------------- #
SRC2 = f"""@format KKML
@title T
@speed 100

::tab
{GAP} {SHI} {GAP} {SUS} {SUS} {KOU} {KOU}/{GO} {SHI}/{GAP} {KOU}:{SHI} {GO}
::
"""
hlf, warns, infos = warp(SRC2, 0.5)
assert "@speed 50" in hlf
flat = [t for ln in tab_lines(hlf) for t in ln]
# paires : (合,四)->合/四 ; (合,.)->合 ; (.,工)->-/工 ; (工/五,四/合)->工:五:四:合 ;
# (合:四,五) -> 0,375 hors grille -> WARNING + paire inchangée
assert flat == [GAP + "/" + SHI, GAP, "-/" + KOU, KOU + ":" + GO + ":" + SHI + ":" + GAP,
                KOU + ":" + SHI, GO], flat
assert any("non représentable" in w and KOU + ":" + SHI in w for w in warns), warns
s0, ev0 = evmap(SRC2)
s2, ev2 = evmap(hlf)
assert k.speed_bpm(s2) == 50
print("OK 2a halver : paires A B -> A/B, A . -> A, . B -> -/B, A/B C/D -> A:B:C:D")
print("OK 2b halver : hayabiki A:B + C -> 0,375 hors EVENT_GRID -> WARNING + paire inchangée")

# A/B + C -> {0, 0,25, 0,5} non canonique -> WARNING
hlf2, warns2, _ = warp(f"::tab\n{KOU}/{GO} {SHI}\n::\n", 0.5)
assert any("non représentable" in w for w in warns2), warns2
assert [t for ln in tab_lines(hlf2) for t in ln] == [KOU + "/" + GO, SHI]
# nombre impair de cases temporelles -> case orpheline WARNING
hlf3, warns3, _ = warp(f"::tab\n{GAP} {SHI} {KOU}\n::\n", 0.5)
assert any("orpheline" in w for w in warns3), warns3
assert [t for ln in tab_lines(hlf3) for t in ln] == [GAP + "/" + SHI, KOU]
# halver : sémantique t' = t/2 sur un fichier régulier
SRC2B = f"::tab\n{GAP} {SHI} {KOU} {GO}\n::\n"
hlfb, _, _ = warp(SRC2B, 0.5)
s0, ev0 = evmap(SRC2B)
s2, ev2 = evmap(hlfb)
assert all((n, t * 0.5) == e for (n, t), e in zip(ev0, ev2)), (ev0, ev2)
d0 = max(t for _, t in ev0) * 60 / k.speed_bpm(s0)
d2 = max(t for _, t in ev2) * 60 / k.speed_bpm(s2)
assert abs(d0 - d2) < 1e-9
print("OK 2c halver : t'=t/2, durée absolue conservée, WARNING paire non canonique + orpheline")

# --------------------------------------------------------------------------- #
# 3. Vocal : concaténation (halver) et distribution (doubler)
# --------------------------------------------------------------------------- #
SRC3 = f"""@speed 120

::tab
{GAP} {SHI} {KOU}/{GO}
::

::vocal
あ い うえ
::
"""
hlf, _, _ = warp(SRC3, 0.5)
assert voc_lines(hlf)[0] == ["あい", "うえ"], voc_lines(hlf)
dbl, _, _ = warp(SRC3, 2)
# 合 -> あ - ; 四 -> い - ; 工/五 : 2 sous-parties, "うえ" = 2 syllabes -> う / え
dflat = [t for ln in voc_lines(dbl) for t in ln]
assert dflat == ["あ", "-", "い", "-", "う", "え"], dflat  # うえ = 2 syllabes -> 2 notes du gobu
# parenthèses koedashi/koekiri : token entier sur la 1re case (doubler)
SRC3B = f"::tab\n{GAP} {SHI}\n::\n\n::vocal\n(あ い)\n::\n"
dbl, _, _ = warp(SRC3B, 2)
assert [t for ln in voc_lines(dbl) for t in ln] == ["(あ", "-", "い)", "-"], voc_lines(dbl)
print("OK 3 vocal : halver concaténation, doubler distribution, parenthèses conservées")

# --------------------------------------------------------------------------- #
# 4. @speed : absent -> inséré ; illisible -> WARNING ; tab implicite
# --------------------------------------------------------------------------- #
out, _, infos = warp("@title X\n\n::tab\n合 四\n::\n", 2)
assert "@speed 208" in out and "@title X\n@speed 208" in out, out
out, _, infos = warp("@title X\n\n::tab\n合 四\n::\n", 0.5)
assert "@speed 52" in out, out
out, warns, _ = warp("@speed abc\n::tab\n合\n::\n", 2)
assert any("illisible" in w for w in warns) and "@speed abc" in out
# tab implicite (pas de marqueur ::) : repli à la largeur de la 1re ligne (3)
out, _, _ = warp("合 四 工\n", 2)
assert " ".join([GAP, SUS, SHI, SUS, KOU, SUS]) == " ".join(
    t for ln in out.splitlines() if ln and not ln.startswith("@") for t in ln.split()), out
# @speed collé à sa valeur (@speed120, saisie IME)
out, _, _ = warp("@speed120\n::tab\n合\n::\n", 2)
assert "@speed 240" in out, out
print("OK 4 @speed : x2//2, insertion si absent, WARNING si illisible, tab implicite, @speed120")

# --------------------------------------------------------------------------- #
# 5. Straddle de tête /B : WARNING + conservé ; marqueurs purs ; ::lyrics intact
# --------------------------------------------------------------------------- #
SRC5 = f"::tab\n/{SHI} {GAP} {KOU}\n::\n\n::lyrics\n一、テスト|\n::\n"
out, warns, _ = warp(SRC5, 2)
assert any("straddle de tête" in w for w in warns), warns
assert tab_lines(out)[0][0] == "/" + SHI
assert "一、テスト|" in out  # ::lyrics inchangé
out, warns, _ = warp(SRC5, 0.5)
assert any("straddle de tête" in w for w in warns)
assert tab_lines(out)[0][0] == "/" + SHI
print("OK 5 straddle de tête /B conservé (WARNING), ::lyrics intact")

# --------------------------------------------------------------------------- #
# 6. Sample réel du dépôt (安波節) : doubler/halver sémantiques + rendu OK
# --------------------------------------------------------------------------- #
orig = ANBA.read_text(encoding="utf-8")
warns = []
dbl = tw.warp_text(orig, 2, warn=warns.append, info=lambda m: None)
hlf = tw.warp_text(orig, 0.5, warn=warns.append, info=lambda m: None)
s0, ev0 = evmap(orig)
s1, ev1 = evmap(dbl)
s2, ev2 = evmap(hlf)
assert k.speed_bpm(s0) == 100 and k.speed_bpm(s1) == 200 and k.speed_bpm(s2) == 50
assert len(ev0) == len(ev1) == len(ev2) == 57
assert all((n, t * 2) == e for (n, t), e in zip(ev0, ev1))
assert all((n, t * 0.5) == e for (n, t), e in zip(ev0, ev2))
# rendu tuto des fichiers déformés fonctionne
for txt in (dbl, hlf):
    song = k.parse_kkml(txt)
    pages = k.render_svg(song, layout="tuto")
    assert len(pages) >= 2
# round-trip halver(doubler(x)) : carte identique à l'original
rt = tw.warp_text(dbl, 0.5, warn=lambda m: None, info=lambda m: None)
srt, evrt = evmap(rt)
assert [(n, t) for n, t in evrt] == [(n, t) for n, t in ev0]
assert k.speed_bpm(srt) == 100
print("OK 6 sample 安波節 : t x2 / /2 sur 57 événements, @speed 200/50, round-trip carte OK, rendu tuto OK")

# --------------------------------------------------------------------------- #
# 7. CLI : -n (stdout), -o, en place, préfixe stderr
# --------------------------------------------------------------------------- #
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    src = td / "m.kkml"
    src.write_text(SRC1, encoding="utf-8")
    r = subprocess.run([sys.executable, str(DOUBLER), "-n", str(src)],
                       capture_output=True, text=True, cwd=td)
    assert r.returncode == 0 and "@speed 200" in r.stdout and "::vocal" in r.stdout
    assert src.read_text(encoding="utf-8") == SRC1  # -n ne touche pas l'original
    r = subprocess.run([sys.executable, str(HALVER), "-n", "-o", str(td / "h.kkml"), str(src)],
                       capture_output=True, text=True, cwd=td)
    assert r.returncode == 0 and "@speed 50" in (td / "h.kkml").read_text(encoding="utf-8")
    assert "kkml_halver: INFO:" in r.stderr, r.stderr
    # en place
    r = subprocess.run([sys.executable, str(DOUBLER), str(src)],
                       capture_output=True, text=True, cwd=td)
    assert r.returncode == 0 and "@speed 200" in src.read_text(encoding="utf-8")
    assert "kkml_doubler: INFO:" in r.stderr
    # entrée illisible -> ERROR exit 1
    r = subprocess.run([sys.executable, str(DOUBLER), str(td / "nope.kkml")],
                       capture_output=True, text=True, cwd=td)
    assert r.returncode == 1 and "kkml_doubler: ERROR:" in r.stderr
print("OK 7 CLI : -n stdout, -n -o, réécriture en place, ERROR exit 1, préfixes stderr")

print("\nTous les tests timewarp (doubler/halver) passent.")
