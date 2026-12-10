"""Tests des m\u00e9tadonn\u00e9es locales ::song/::part (port\u00e9e \u00ab \u00e9tat courant \u00bb, roadmap 2026-12-09)
et de l'agogic @rhythm/@rhythm_mode appliqu\u00e9 par le player.

- parsing : les lignes @\u2026 dans un bloc ::song/::part vont dans Block.meta (PAS
  song.meta) ; @choshi local = WARNING + ignor\u00e9 (global au fichier) ; m\u00e9ta de mise
  en page dans un bloc = WARNING + ignor\u00e9e ; conflit @choshi global = WARNING.
- effective_section_meta() : m\u00e9ta effective par morceau, surcharge jusqu'\u00e0 la
  d\u00e9claration suivante (h\u00e9ritage compris).
- exports : --events-map (champ "sections") et player (DATA.sections).
- player : agT() remap agogic des onsets audio \u2014 mode '50' = long/court 5:3 dans
  chaque temps (L = 0,5 + 0,25*rhythm/100), '100' = sur 2 temps, '0'/absent = identit\u00e9 ;
  test fonctionnel sous node + node --check. Les visuels restent sur la grille t.
- outils : kkml_clean r\u00e9\u00e9met les m\u00e9tas locales dans le bloc ; kkml_split les garde
  dans le morceau ; kkml_merge remet une m\u00e9ta divergente en local du ::song.

Usage :
    python3 tests/test_section_meta.py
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
import kkml_clean as cl
import kkml_split as sp
import kkml_merge as mg

GO = chr(0x5408)
SHI4 = chr(0x56DB)
GO5 = chr(0x4E94)


def parse(src, err=None):
    buf = err if err is not None else io.StringIO()
    with contextlib.redirect_stderr(buf):
        return k.parse_kkml(src)


# --------------------------------------------------------------------------- #
# 1. Parsing : m\u00e9ta locale dans ::song/::part
# --------------------------------------------------------------------------- #
src = ("@title Compil\n@speed 104\n"
       f"::song A\n@rhythm 50\n@rhythm_mode 50\n@track_count 3\n::tab\n{GO} {SHI4}\n::\n"
       f"::song B\n@rhythm 0\n::tab\n{GO}\n::\n")
s = parse(src)
assert s.meta.get("speed") == "104" and "rhythm" not in s.meta and "rhythm_mode" not in s.meta
assert s.blocks[0].meta == {"rhythm": "50", "rhythm_mode": "50", "track_count": "3"}, s.blocks[0].meta
assert s.blocks[2].meta == {"rhythm": "0"}, s.blocks[2].meta
# @track_count/@vocal_track_count = portée hiérarchique (PAS exclus des blocs, comme @rhythm)
eff = dict(k.effective_section_meta(s))
assert eff["A"].get("track_count") == "3" and "track_count" not in eff["B"], eff
print("OK 1 parsing : m\u00e9ta locale dans Block.meta, globale inchang\u00e9e")

# @choshi local = WARNING + ignor\u00e9 (global au fichier) ; conflit global = WARNING
err = io.StringIO()
s = parse("@choshi " + chr(0x672C) + chr(0x8ABF) + chr(0x5B50) + "\n::song A\n@choshi " + chr(0x4E8C) + chr(0x63DA) + "\n::tab\n" + GO + "\n::\n", err)
assert "@choshi" in err.getvalue() and "WARNING" in err.getvalue()
assert s.blocks[0].meta == {} and s.meta["choshi"] == chr(0x672C) + chr(0x8ABF) + chr(0x5B50)
err = io.StringIO()
parse("@choshi " + chr(0x672C) + chr(0x8ABF) + chr(0x5B50) + "\n@choshi " + chr(0x4E8C) + chr(0x63DA) + "\n::tab\n" + GO + "\n::\n", err)
assert "plusieurs @choshi" in err.getvalue()
# m\u00e9ta de mise en page dans un bloc = WARNING + ignor\u00e9e
err = io.StringIO()
s = parse("::song A\n@marker off\n::tab\n" + GO + "\n::\n", err)
assert "@marker" in err.getvalue() and "WARNING" in err.getvalue()
assert s.blocks[0].meta == {} and "marker" not in s.meta
print("OK 1b @choshi local / conflit global / mise en page locale -> WARNING + ignor\u00e9")

# --------------------------------------------------------------------------- #
# 2. effective_section_meta : \u00e9tat courant + h\u00e9ritage
# --------------------------------------------------------------------------- #
secs = k.effective_section_meta(s)
# s du bloc 1 (dernier parse) : pas de m\u00e9ta locale -> h\u00e9rite le global
s = parse(src)
secs = k.effective_section_meta(s)
assert [(l, k.meta_rhythm(m)) for l, m in secs] == [("A", ("50", "50")), ("B", ("0", None))], secs
# port\u00e9e hi\u00e9rarchique : sans m\u00e9ta locale, retour au GLOBAL (pas d'h\u00e9ritage entre morceaux)
s = parse(src + f"::song C\n::tab\n{GO}\n::\n")
secs = k.effective_section_meta(s)
assert k.meta_rhythm(secs[2][1]) == (None, None), secs[2]   # rhythm 0 h\u00e9rit\u00e9 de B, mode 50 h\u00e9rit\u00e9 de A
assert secs[0][1]["speed"] == "104" and secs[2][1]["speed"] == "104"
print("OK 2 effective_section_meta : surcharge locale, retour au global (hierarchique)")

# --------------------------------------------------------------------------- #
# 3. Exports : events-map "sections" + player DATA.sections
# --------------------------------------------------------------------------- #
with contextlib.redirect_stderr(io.StringIO()):
    song = k.parse_kkml(src)
    ev = k.build_events_map(song)
with tempfile.TemporaryDirectory() as d:
    data = k.write_events_map(os.path.join(d, "m.json"), ev, song)
assert [(s["label"], k.meta_rhythm(s["meta"])) for s in data["sections"]] == [("A", ("50", "50")), ("B", ("0", None))]
with contextlib.redirect_stderr(io.StringIO()):
    html = k.build_player_html(song)
assert '"sections"' in html and "function agT" in html
m = re.search(r"<script>([\s\S]*)</script>", html)
with tempfile.TemporaryDirectory() as d:
    jp = os.path.join(d, "p.js")
    open(jp, "w", encoding="utf-8").write(m.group(1))
    r = subprocess.run(["node", "--check", jp], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
print("OK 3 exports : events-map.sections + player DATA.sections + node --check")

# 3b. fichier individuel (split, sans ::song) : la méta GLOBALE alimente DATA.sections (label "")
with contextlib.redirect_stderr(io.StringIO()):
    songG = k.parse_kkml("@rhythm 50\n@rhythm_mode 50\n::tab\n" + GO + "/" + GO5 + " " + SHI4 + "\n::\n")
    secsG = k.effective_section_meta(songG)
    htmlG = k.build_player_html(songG)
assert secsG == [("", {"rhythm": "50", "rhythm_mode": "50"})], secsG
assert '\"label\": \"\"' in htmlG and '\"rhythm\": \"50\"' in htmlG
print("OK 3b fichier sans ::song : méta globale -> DATA.sections (label \"\"), agogic appliqué")


# --------------------------------------------------------------------------- #
# 4. agT fonctionnel sous node : agogic par mode
# --------------------------------------------------------------------------- #
js = m.group(1)
start = js.index("const SECMETA")
end = js.index("function agEvT")
end = js.index("}", js.index("return agT", end)) + 1
harness = ("const DATA = {sections: [], events: []}; const SEQ = [];\n" + js[start:end] + """
SECMETA["A"] = {rhythm: "50", rhythm_mode: "50"};
SECMETA["B"] = {rhythm: "100", rhythm_mode: "100"};
SECMETA["C"] = {rhythm_mode: "0"};
SEC0["A"] = 0; SEC0["B"] = 10; SEC0["C"] = 0;
console.log(JSON.stringify({a05: agT(0.5,"A"), a1: agT(1,"A"), a15: agT(1.5,"A"),
  b11: agT(11,"B"), b105: agT(10.5,"B"), b12: agT(12,"B"), c05: agT(0.5,"C"), none: agT(0.5,"ZZ")}));
""")
with tempfile.TemporaryDirectory() as d:
    jp = os.path.join(d, "ag.js")
    open(jp, "w", encoding="utf-8").write(harness)
    r = subprocess.run(["node", jp], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
out = json.loads(r.stdout)
assert abs(out["a05"] - 0.625) < 1e-9 and out["a1"] == 1 and abs(out["a15"] - 1.625) < 1e-9
assert abs(out["b11"] - 11.5) < 1e-9 and abs(out["b105"] - 10.75) < 1e-9 and out["b12"] == 12
assert out["c05"] == 0.5 and out["none"] == 0.5
print("OK 4 agT : '50' -> 0.625/1.625 (5:3 par temps), '100' -> 10.75/11.5 (sur 2 temps), '0'/absent = identit\u00e9")

# 4b. régression anacrouse : 1er événement à t=-0,5 (straddle de tête '/B') ne décale PAS
#     la phase agogic (ancrage sur la grille de temps, pas sur le 1er événement)
with contextlib.redirect_stderr(io.StringIO()):
    songA = k.parse_kkml("::song A\n@rhythm 50\n@rhythm_mode 50\n::tab\n/" + GO5 + " " + GO + "/" + GO5 + " " + SHI4 + "\n::\n")
    htmlA = k.build_player_html(songA)
jsA = re.search(r"<script>([\s\S]*)</script>", htmlA).group(1)
start = jsA.index("const SECMETA"); end = jsA.index("function agEvT")
end = jsA.index("}", jsA.index("return agT", end)) + 1
harnessA = ("const DATA = {sections: [], events: []}; const SEQ = [];\n" + jsA[start:end] + """
SECMETA["A"] = {rhythm: "50", rhythm_mode: "50"};
SEC0["A"] = -0.5;   // anacrouse
console.log(JSON.stringify({z: agT(0,"A"), h: agT(0.5,"A"), one: agT(1,"A"), oneh: agT(1.5,"A")}));
""")
with tempfile.TemporaryDirectory() as d:
    jp = os.path.join(d, "ag.js")
    open(jp, "w", encoding="utf-8").write(harnessA)
    r = subprocess.run(["node", jp], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
outA = json.loads(r.stdout)
assert outA["z"] == 0 and outA["one"] == 1, outA            # temps entiers sur la grille
assert abs(outA["h"] - 0.625) < 1e-9 and abs(outA["oneh"] - 1.625) < 1e-9, outA
print("OK 4b agT anacrouse : phase align\u00e9e sur la grille (t=-0,5 ne d\u00e9cale pas long/court)")


# --------------------------------------------------------------------------- #
# 5. Outils : clean / split / merge pr\u00e9servent les m\u00e9tas locales
# --------------------------------------------------------------------------- #
out = cl.clean(src)
assert re.search(r"::song A\n@rhythm 50\n@rhythm_mode 50\n", out), out[:200]
assert re.search(r"::song B\n@rhythm 0\n", out), out[:300]
assert "@speed 104" in out.split("::song")[0]
print("OK 5a kkml_clean : m\u00e9tas locales r\u00e9\u00e9mises dans le bloc")

parts = sp.split_text(src)
assert len(parts) == 2
body0 = parts[0][1]
assert "@rhythm 50" in body0 and "@rhythm_mode 50" in body0, body0[:200]
assert "@rhythm 50" not in parts[1][1]
print("OK 5b kkml_split : m\u00e9ta locale reste dans son morceau")

merged = mg.merge_texts([p[1] for p in parts], title="Compil")
assert re.search(r"::song B\n@rhythm 0\n", merged), merged[:400]     # m\u00e9ta divergente -> locale du ::song B
# le m\u00e9ta du 1er morceau part dans l'en-t\u00eate commun (effet identique)
assert re.search(r"^@rhythm 50$", merged, re.M), merged[:200]
# invariant : m\u00e9ta effective par morceau identique apr\u00e8s round-trip split/merge
with contextlib.redirect_stderr(io.StringIO()):
    before = [(l, k.meta_rhythm(m)) for l, m in k.effective_section_meta(k.parse_kkml(src))]
    after = [(l, k.meta_rhythm(m)) for l, m in k.effective_section_meta(k.parse_kkml(merged))]
assert before == after, (before, after)
print("OK 5c kkml_merge : m\u00e9ta divergente en locale du ::song, m\u00e9ta effective pr\u00e9serv\u00e9e (round-trip)")

print("\nTous les tests m\u00e9ta-locales + agogic passent.")
