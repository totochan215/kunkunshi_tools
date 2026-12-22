# -*- coding: utf-8 -*-
"""Tests de kkml_merge.py : fusion de morceaux KKML en une compilation (inverse de kkml_split).

Usage :
    python3 tests/test_merge.py
"""
import contextlib
import io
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
import kkml_clean as kc
import kkml_merge as mg
import kkml_split as sp

MERGE = ROOT / "kkml_merge.py"
SPLIT = ROOT / "kkml_split.py"
MEDLEY = ROOT / "samples" / "kkml" / "園田エイサーメドレー（PSC版）.kkml"

SILENT = dict(warn=lambda m: None, info=lambda m: None)

S1 = "@format KKML\n@title ｛南風｝《なんだき》\n@speed 120\n\n::tab\n合 四\n::\n\n::lyrics\n一、あ\n::\n"
S2 = "@format KKML\n@title Sans titre 2\n@speed 120\n\n::tab\n工 五\n::\n"


def norm(text):
    """Comparaison à lignes vides près."""
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


# --------------------------------------------------------------------------- #
# 1. merge_texts : structure de la compilation (en-tête commun, parts labelées)
# --------------------------------------------------------------------------- #
out = mg.merge_texts([S1, S2], **SILENT)
lines = out.splitlines()
assert lines[0] == "@format KKML" and "@title" not in [l.split()[0] for l in lines if l.startswith("@")], lines[:6]
assert "@speed 120" in lines
assert lines.index("::song ｛南風｝《なんだき》") < lines.index("::tab") < lines.index("::song Sans titre 2")
i2 = lines.index("::song Sans titre 2")
assert lines[i2 + 1:i2 + 3] == ["::tab", "工 五"], lines[i2:i2 + 4]
assert "::lyrics\n一、あ\n::" in out
# parsable + rendable
with contextlib.redirect_stderr(io.StringIO()):
    song = k.parse_kkml(out)
    assert k.render_svg(song, layout="vertical")
print("OK 1 merge_texts : en-tête commun (sans @title), ::song <label>, corps conservés, parsable")

# --------------------------------------------------------------------------- #
# 2. Round-trip medley du dépôt : merge(split(x)) == x (à lignes vides près, -t = @title)
# --------------------------------------------------------------------------- #
orig = MEDLEY.read_text(encoding="utf-8")
m = re.search(r"^\s*@title\s+(.+)$", orig, re.M)
comp_title = m.group(1).strip()
parts = sp.split_text(orig, **SILENT)
assert len(parts) == 10
merged = mg.merge_texts([t for _l, t in parts],
                        labels=[l if l else f"part{i+1}" for i, (l, _t) in enumerate(parts)],
                        title=comp_title, **SILENT)
assert norm(merged) == norm(orig), [x for x in zip(norm(merged), norm(orig)) if x[0] != x[1]][:3]
# et split(merge(...)) redonne les parts
reparts = sp.split_text(merged, **SILENT)
assert len(reparts) == len(parts)
for (l0, t0), (l1, t1) in zip(parts, reparts):
    assert l0 == l1 and norm(t0) == norm(t1), (l0, l1)
with contextlib.redirect_stderr(io.StringIO()):
    song = k.parse_kkml(merged)
    assert k.render_svg(song, layout="mega")
print("OK 2 round-trip : merge(split(PSC-eisa)) == original (10 parts), split(merge) == parts, rendable")

# --------------------------------------------------------------------------- #
# 2b. Round-trip BYTE-IDENTIQUE sur fichiers canoniques (kkml_clean)
# --------------------------------------------------------------------------- #
with contextlib.redirect_stderr(io.StringIO()):
    c = kc.clean(orig)                      # compilation canonique
assert kc.clean(c) == c                     # clean idempotent
title_c = re.search(r"^\s*@title\s+(.+)$", c, re.M).group(1).strip()
parts_c = sp.split_text(c, **SILENT)
merged_c = mg.merge_texts([t for _l, t in parts_c],
                          labels=[l if l else f"part{i+1}" for i, (l, _t) in enumerate(parts_c)],
                          title=title_c, **SILENT)
assert merged_c == c, "merge(split(clean(x))) doit etre BYTE-IDENTIQUE a clean(x)"
# sens inverse : parts canoniques -> merge -> split == parts, byte-identique
with contextlib.redirect_stderr(io.StringIO()):
    parts_clean = [(l, kc.clean(t)) for l, t in parts_c]
merged2 = mg.merge_texts([t for _l, t in parts_clean],
                         labels=[l if l else f"part{i+1}" for i, (l, _t) in enumerate(parts_clean)],
                         title=title_c, **SILENT)
reparts2 = sp.split_text(merged2, **SILENT)
assert reparts2 == parts_clean, "split(merge(parts clean)) doit etre BYTE-IDENTIQUE aux parts"
# morceaux simples canoniques (métadonnées communes hors @title)
with contextlib.redirect_stderr(io.StringIO()):
    c1, c2 = kc.clean(S1), kc.clean(S2)
m3 = mg.merge_texts([c1, c2], title="Medley", **SILENT)
r3 = sp.split_text(m3, **SILENT)
assert r3 == [("｛南風｝《なんだき》", c1), ("Sans titre 2", c2)]
print("OK 2b round-trip BYTE-IDENTIQUE sur canonique : merge(split(clean(x))) == clean(x), "
      "split(merge(parts clean)) == parts clean (PSC-eisa 10 parts + 2 morceaux simples)")

# --------------------------------------------------------------------------- #
# 3. Conflits de métadonnées : 1er fichier fait foi (WARNING) ; méta tardive (INFO)
warns, infos = [], []
A = "@format KKML\n@title A\n@speed 120\n::tab\n\u5408\n::\n"
B = "@format KKML\n@title B\n@speed 90\n@source test\n::tab\n\u56db\n::\n"
out = mg.merge_texts([A, B], warn=warns.append, info=infos.append)
# cl\u00e9s non communes -> m\u00e9ta locale du ::song de chaque morceau (WARNING), en-t\u00eate = cl\u00e9s communes (@format)
assert any("@speed" in w and "120" in w for w in warns), warns
assert any("@speed" in w and "90" in w for w in warns), warns
assert any("@source" in w and "test" in w for w in warns), warns
import re as _re
assert _re.search(r"::song A\n@speed 120\n", out), out
assert _re.search(r"::song B\n@speed 90\n@source test\n", out), out
assert "@format KKML" in out.splitlines()[0]
assert "::song A" in out and "::song B" in out
# m\u00e9ta effective par morceau pr\u00e9serv\u00e9e (parse du r\u00e9sultat)
import contextlib as _cl, io as _io
with _cl.redirect_stderr(_io.StringIO()):
    import kkml2svg as _k
    secs = dict(_k.effective_section_meta(_k.parse_kkml(out)))
assert secs["A"].get("speed") == "120" and secs["B"].get("speed") == "90", secs
print("OK 3 m\u00e9tas non communes -> locales du ::song (WARNING, effective pr\u00e9serv\u00e9e) ; communes -> en-t\u00eate")

# sans @title -> label fourni (nom de fichier en CLI)
C = "@format KKML\n::tab\n合\n::\n"
out = mg.merge_texts([C], labels=["monfichier"], **SILENT)
assert "::song monfichier" in out
out = mg.merge_texts([C], **SILENT)
assert "::song morceau 1" in out
print("OK 3b pas de @title -> label = nom de fichier (ou \"morceau N\")")

# --------------------------------------------------------------------------- #
# 4. Fichier déjà compilation -> WARNING aplati ; @format ajouté si absent
# --------------------------------------------------------------------------- #
warns = []
out = mg.merge_texts([orig], warn=warns.append, info=lambda m: None)
assert any("::song" in w and "aplati" in w for w in warns), warns
assert out.count("::song") >= 10
warns, infos = [], []
D = "@title D\n::tab\n合\n::\n"
out = mg.merge_texts([D], warn=warns.append, info=infos.append)
assert out.splitlines()[0] == "@format KKML" and any("@format" in i for i in infos), (out.splitlines()[:2], infos)
print("OK 4 entrée déjà compilation -> WARNING aplati ; @format KKML ajouté si absent (INFO)")

# --------------------------------------------------------------------------- #
# 5. CLI : stdout par défaut, -o fichier, -t titre, ERROR fichier absent, round-trip CLI
# --------------------------------------------------------------------------- #
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    (td / "a.kkml").write_text(S1, encoding="utf-8")
    (td / "b.kkml").write_text(S2, encoding="utf-8")
    r = subprocess.run([sys.executable, str(MERGE), str(td / "a.kkml"), str(td / "b.kkml")],
                       capture_output=True, text=True)
    assert r.returncode == 0 and "::song ｛南風｝《なんだき》" in r.stdout and "::song Sans titre 2" in r.stdout
    assert "kkml_merge: INFO:" in r.stderr
    # -o + -t
    r = subprocess.run([sys.executable, str(MERGE), "-t", "Mon medley", "-o", str(td / "out" / "m.kkml"),
                        str(td / "a.kkml"), str(td / "b.kkml")], capture_output=True, text=True)
    assert r.returncode == 0 and (td / "out" / "m.kkml").exists()
    txt = (td / "out" / "m.kkml").read_text(encoding="utf-8")
    assert txt.splitlines()[1] == "@title Mon medley", txt.splitlines()[:3]
    # round-trip CLI : split -> fichiers, merge -> compilation == original (normalisé)
    r = subprocess.run([sys.executable, str(SPLIT), str(MEDLEY), "-o", str(td / "p")],
                       capture_output=True, text=True)
    assert r.returncode == 0 and (td / "p-1.kkml").exists() and (td / "p-10.kkml").exists()
    inputs = [str(td / f"p-{i}.kkml") for i in range(1, 11)]
    r = subprocess.run([sys.executable, str(MERGE), "-t", comp_title, "-o", str(td / "back.kkml")] + inputs,
                       capture_output=True, text=True)
    assert r.returncode == 0
    assert norm((td / "back.kkml").read_text(encoding="utf-8")) == norm(orig)
    # round-trip BYTE-IDENTIQUE en CLI sur fichier canonique : clean -> split -> merge -t
    with contextlib.redirect_stderr(io.StringIO()):
        cc = kc.clean(orig)
    (td / "clean.kkml").write_text(cc, encoding="utf-8")
    title_cc = re.search(r"^\s*@title\s+(.+)$", cc, re.M).group(1).strip()
    r = subprocess.run([sys.executable, str(SPLIT), str(td / "clean.kkml"), "-o", str(td / "cp")],
                       capture_output=True, text=True)
    assert r.returncode == 0
    inputs = [str(td / f"cp-{i}.kkml") for i in range(1, 11)]
    r = subprocess.run([sys.executable, str(MERGE), "-t", title_cc, "-o", str(td / "back2.kkml")] + inputs,
                       capture_output=True, text=True)
    assert r.returncode == 0
    assert (td / "back2.kkml").read_bytes() == (td / "clean.kkml").read_bytes(), "CLI: byte-identique attendu" 
    # un seul entrée -> INFO, marche
    r = subprocess.run([sys.executable, str(MERGE), str(td / "a.kkml")], capture_output=True, text=True)
    assert r.returncode == 0 and "un seul morceau" in r.stderr and "::song" in r.stdout
    # entrée absente -> ERROR exit 1
    r = subprocess.run([sys.executable, str(MERGE), str(td / "nope.kkml")], capture_output=True, text=True)
    assert r.returncode == 1 and "kkml_merge: ERROR:" in r.stderr
print("OK 5 CLI kkml_merge : stdout, -o (répertoires créés), -t, 1 entrée (INFO), ERROR exit 1, round-trip CLI split->merge")

print("\nTous les tests kkml_merge passent.")
