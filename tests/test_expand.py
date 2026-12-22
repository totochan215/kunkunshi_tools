# -*- coding: utf-8 -*-
"""Tests de kkml_expand.py (B5) : développement d'un KKML en KKML linéaire
(boucles |: :| / (: :) déroulées comme dans le player, ::vocal déroulé en même
temps, marqueurs de boucle retirés, structure du fichier conservée).

- boucle instrumentale : corps (cases t_start..t_end inclus) x `passes`
  (défaut 2, @track_count) puis on continue ; boucle vocale : passes = nb de
  couplets de la section hors hayashi (défaut 1, @vocal_track_count) ;
- expansion au niveau des CASES (expand_playback sur pseudo-événements d'index
  de case) : les cases vides `-` suivent leur case précédente ; pur marqueur
  de boucle -> tenu `.` (garde le temps) ; `|:合` -> `合` ;
- cohérence avec le player : une sous-partie à cheval (gobu B) de la case de FIN
  de boucle est jouée à chaque passage dans les deux moteurs (niveau case ici,
  niveau événements dans expand_playback : la case de fin [t_end, t_end+1[ est
  incluse en entier dans chaque passage, onsets fractionnaires compris) ;
- sémantique : carte d'événements du fichier développé == séquence déroulée
  expand_playback de l'original (t et tokens) ;
- le reste du fichier (métadonnées dont @speed, ::lyrics, ::song, commentaires)
  est conservé tel quel ; lignes repliées à la largeur de la 1re ligne du bloc.

Usage :
    python3 tests/test_expand.py
"""
import contextlib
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
import kkml_expand as ex

EXPAND = ROOT / "kkml_expand.py"
ANBA = ROOT / "samples" / "kkml" / "安波節.kkml"
MEDLEY = ROOT / "samples" / "kkml" / "園田エイサーメドレー（PSC版）.kkml"

GO = "合"
SHI = "四"
KOU = "工"
GO5 = "五"
CHU = "中"


def expand(src):
    warns, infos = [], []
    out = ex.expand_text(src, warn=warns.append, info=infos.append)
    return out, warns, infos


def block_lines(text, kind):
    lines, cur = [], None
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("::"):
            cur = s[2:].strip().split(None, 1)[0] if s != "::" else None
            continue
        if cur == kind and s and not s.startswith("#") and not s.startswith("@"):
            lines.append(s.split())
    return lines


def flat_of(text, kind):
    return [t for ln in block_lines(text, kind) for t in ln]


def parse(src):
    with contextlib.redirect_stderr(io.StringIO()):
        return k.parse_kkml(src)


# --------------------------------------------------------------------------- #
# 1. Boucle instrumentale : corps x passes, marqueurs retirés, `-`/`.`/⚪ conservés
# --------------------------------------------------------------------------- #
SRC1 = f"""@format KKML
@title T
@speed 100

::tab
|:{GO} {SHI} {KOU}:| {GO5} - ⚪ .
::
"""
out, warns, infos = expand(SRC1)
assert "@speed 100" in out                      # méta inchangée (durée absolue croît)
tab = flat_of(out, "tab")
assert tab == [GO, SHI, KOU, GO, SHI, KOU, GO5, "-", k.REST_TOKEN, "."], tab   # passes=2, `-` rattaché à 五
assert "|:" not in out and ":|" not in out     # marqueurs de boucle retirés
assert any("1 boucle" in m for m in infos), infos
print("OK 1 boucle instrumentale x2, marqueurs retirés, `-` rattaché, méta/@speed inchangés")

# pur marqueur de boucle compact `|::|` (1 temps, start+end) -> boucle x2 de tenu `.` ;
# marqueurs attachés |:合 / :| retirés (cf. test 1)
SRC1B = f"::tab\n|::| {KOU}\n::\n"
out, _, _ = expand(SRC1B)
assert flat_of(out, "tab") == [".", ".", KOU], flat_of(out, "tab")
print("OK 1b pur marqueur |::| -> tenu `.` x passes, marques attachées retirées")

# --------------------------------------------------------------------------- #
# 2. Boucle vocale : passes = nb de couplets ; ::vocal déroulé en même temps
# --------------------------------------------------------------------------- #
SRC2 = f"""@title T
::tab
{CHU} (:{GO} {SHI}:) {GO5}
::

::vocal
く あ い お
::

::lyrics
一、ああ
二、いい
::
"""
out, _, _ = expand(SRC2)
# 2 couplets -> boucle vocale x2 : 中 (合 四) x2 五
assert flat_of(out, "tab") == [CHU, GO, SHI, GO, SHI, GO5], flat_of(out, "tab")
# vocal déroulé en même temps (mêmes cases) : く (あ い) x2 お
assert flat_of(out, "vocal") == ["く", "あ", "い", "あ", "い", "お"], flat_of(out, "vocal")
assert "(:" not in out and ":)" not in out
# ::lyrics inchangé
assert "一、ああ" in out and "二、いい" in out
print("OK 2 boucle vocale x nb couplets (2), ::vocal déroulé en même temps, ::lyrics inchangé")

# surcharges @track_count / @vocal_track_count
out, _, _ = expand("@track_count 3\n::tab\n|:合 合:|\n::\n")
assert flat_of(out, "tab") == ["合", "合"] * 3
out, _, _ = expand("@vocal_track_count 4\n::tab\n(:合 合:) 合\n::\n::lyrics\n一、x\n::\n")
assert flat_of(out, "tab") == ["合", "合"] * 4 + ["合"], flat_of(out, "tab")
print("OK 2b @track_count 3 / @vocal_track_count 4")

# --------------------------------------------------------------------------- #
# 3. Sémantique : carte du développé == séquence déroulée du player (expand_playback)
# --------------------------------------------------------------------------- #
def check_semantic(src, label):
    s0 = parse(src)
    with contextlib.redirect_stderr(io.StringIO()):
        ev0 = k.build_events_map(s0)
        ctl0 = k.build_control_map(s0)
        seq0 = k.expand_playback(ev0, ctl0)
    out, _, _ = expand(src)
    s1 = parse(out)
    with contextlib.redirect_stderr(io.StringIO()):
        ev1 = k.build_events_map(s1)
        ctl1 = k.build_control_map(s1)
        pages = k.render_svg(s1, layout="tuto")
    assert [e["t"] for e in ev1] == [e["t"] for e in seq0], label
    # tokens (marks de boucle retirées côté développé)
    strip = lambda t: k._strip_repeat_marks(t)[1] or "."
    assert [strip(e["token"]) for e in ev1] == [strip(ev0[e["n"] - 1]["token"]) for e in seq0], label
    assert not any(c["kind"] in ("loop_start", "loop_end", "vocal_loop_start", "vocal_loop_end")
                   for c in ctl1), label
    assert len(pages) >= 2
    print(f"OK 3 {label} : t/tokens == expand_playback, plus de boucles, rendu tuto OK ({len(ev1)} ev)")

check_semantic(SRC2, "fixture boucle vocale")
check_semantic(ANBA.read_text(encoding="utf-8"), "安波節 (57 ev -> 301)")

# cohérence : gobu sur la case de FIN de boucle — la partie B (onset 1,5)
# est jouée à chaque passage dans les deux moteurs (case et événement)
SRCQ = f"::tab\n|:{GO} {GO}/{SHI}:| {GO5}\n::\n"
with contextlib.redirect_stderr(io.StringIO()):
    s0 = k.parse_kkml(SRCQ)
    seq0 = k.expand_playback(k.build_events_map(s0), k.build_control_map(s0))
assert [(e["n"], e["t"]) for e in seq0] == \
    [(1, 0), (2, 1), (3, 1.5), (1, 2), (2, 3), (3, 3.5), (4, 4)], seq0
out, _, _ = expand(SRCQ)
assert flat_of(out, "tab") == [GO, f"{GO}/{SHI}", GO, f"{GO}/{SHI}", GO5], flat_of(out, "tab")
print("OK 3b cohérence : gobu de la case de fin de boucle joué complet (A+B) à chaque passage, niveau case == niveau événement")

# medley multi-::song : structure conservée, plus de boucles, rendu OK
out, _, _ = expand(MEDLEY.read_text(encoding="utf-8"))
assert out.count("::song") == MEDLEY.read_text(encoding="utf-8").count("::song")
s1 = parse(out)
with contextlib.redirect_stderr(io.StringIO()):
    ctl1 = k.build_control_map(s1)
    pages = k.render_svg(s1, layout="tuto")
assert not any(c["kind"] in ("loop_start", "loop_end", "vocal_loop_start", "vocal_loop_end")
               for c in ctl1)
assert len(pages) > 10
# alignement tab/vocal conservé bloc par bloc
secs = [s for s in k._build_sections(s1, k.TUTO) if s[2] == "tab"]
assert all(len(s[1]) == len(s[3] or []) for s in secs)
print("OK 3c medley : ::song conservés, boucles déroulées, alignement tab/vocal, rendu OK")

# --------------------------------------------------------------------------- #
# 4. Sans boucle : texte inchangé ; straddle de tête /B conservé ; commentaires conservés
# --------------------------------------------------------------------------- #
SRC4 = f"# commentaire\n@title T\n\n::tab\n/{SHI} {GO} {KOU}\n::\n"
out, _, infos = expand(SRC4)
assert out == SRC4 and any("aucune boucle" in m for m in infos), (out, infos)
SRC4B = f"::tab\n/{SHI} |:{GO} {GO}:| {KOU}\n::\n"
out, _, _ = expand(SRC4B)
assert flat_of(out, "tab") == ["/" + SHI, GO, GO, GO, GO, KOU], flat_of(out, "tab")  # /B en tête, boucle x2
print("OK 4 pas de boucle -> inchangé (INFO) ; straddle de tête /B conservé ; # conservé")

# --------------------------------------------------------------------------- #
# 5. CLI : -n (stdout, original intact), -n -o, en place, ERROR entrée absente
# --------------------------------------------------------------------------- #
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    src = td / "m.kkml"
    src.write_text(SRC1, encoding="utf-8")
    r = subprocess.run([sys.executable, str(EXPAND), "-n", str(src)],
                       capture_output=True, text=True, cwd=td)
    assert r.returncode == 0 and GO in r.stdout and "|:" not in r.stdout
    assert "kkml_expand: INFO:" in r.stderr
    assert src.read_text(encoding="utf-8") == SRC1
    r = subprocess.run([sys.executable, str(EXPAND), "-n", "-o", str(td / "dev.kkml"), str(src)],
                       capture_output=True, text=True, cwd=td)
    assert r.returncode == 0 and (td / "dev.kkml").exists()
    r = subprocess.run([sys.executable, str(EXPAND), str(src)], capture_output=True, text=True, cwd=td)
    assert r.returncode == 0 and "|:" not in src.read_text(encoding="utf-8")
    r = subprocess.run([sys.executable, str(EXPAND), str(td / "nope.kkml")],
                       capture_output=True, text=True, cwd=td)
    assert r.returncode == 1 and "kkml_expand: ERROR:" in r.stderr
print("OK 5 CLI : -n stdout, -n -o, en place, ERROR exit 1, préfixe stderr")

print("\nTous les tests kkml_expand passent.")
