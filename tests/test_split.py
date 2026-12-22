# -*- coding: utf-8 -*-
"""Tests de kkml_split.py : séparation d'un medley KKML en un fichier par ::song.

Usage :
    python3 tests/test_split.py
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
import kkml_split as sp

SPLIT = ROOT / "kkml_split.py"
MEDLEY = ROOT / "samples" / "kkml" / "園田エイサーメドレー（PSC版）.kkml"

MED = """@format KKML
@title Medley
@speed 120

::song ｛南風｝《なんだき》

::tab
合 四
::

::lyrics
一、あ
::

::song Sans titre 2

::tab
工 五
::
"""

# --------------------------------------------------------------------------- #
# 1. split_text : un morceau par ::song, @title = label, métas copiées
# --------------------------------------------------------------------------- #
parts = sp.split_text(MED, info=lambda m: None, warn=lambda m: None)
assert len(parts) == 2, parts
(l1, t1), (l2, t2) = parts
assert l1 == "｛南風｝《なんだき》" and l2 == "Sans titre 2"
assert t1.startswith("@format KKML\n@title ｛南風｝《なんだき》\n@speed 120"), t1
assert "::tab\n合 四\n::" in t1 and "一、あ" in t1
assert t2.startswith("@format KKML\n@title Sans titre 2\n@speed 120"), t2
assert "::tab\n工 五\n::" in t2 and "合" not in t2
# chaque morceau est parsable et rendable
for _l, t in parts:
    with contextlib.redirect_stderr(io.StringIO()):
        song = k.parse_kkml(t)
        assert k.render_svg(song, layout="vertical")
print("OK 1 split_text : 2 morceaux, @title = label ::song, métas copiées, parsables")

# sans ::song : identité
SIMPLE = "@title T\n\n::tab\n合 四\n::\n"
assert sp.split_text(SIMPLE, info=lambda m: None, warn=lambda m: None) == [(None, SIMPLE)]
print("OK 1b pas de ::song -> texte inchangé")

# medley réel du dépôt : 10 morceaux (10 ::song), chacun avec un @title
parts = sp.split_text(MEDLEY.read_text(encoding="utf-8"), info=lambda m: None, warn=lambda m: None)
assert len(parts) == 10, len(parts)
assert all(l is not None or i == 0 for i, (l, _t) in enumerate(parts))
assert all("@title" in t.splitlines()[0] or any(l.startswith("@title") for l in t.splitlines()[:3]) for _l, t in parts)
print("OK 1c medley PSC-eisa : 10 morceaux, @title présent partout")

# --------------------------------------------------------------------------- #
# 2. CLI : -n stdout, écriture <base>-<n>.kkml, morceau simple
# --------------------------------------------------------------------------- #
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    src = td / "med.kkml"
    src.write_text(MED, encoding="utf-8")
    r = subprocess.run([sys.executable, str(SPLIT), "-n", str(src)], capture_output=True, text=True, cwd=td)
    assert r.returncode == 0 and r.stdout.count("# ===== morceau") == 2 and "@title" in r.stdout
    r = subprocess.run([sys.executable, str(SPLIT), str(src)], capture_output=True, text=True, cwd=td)
    assert r.returncode == 0
    assert (td / "med-1.kkml").exists() and (td / "med-2.kkml").exists()
    assert "@title ｛南風｝《なんだき》" in (td / "med-1.kkml").read_text(encoding="utf-8")
    assert "kkml_split: INFO:" in r.stderr
    # -o base
    r = subprocess.run([sys.executable, str(SPLIT), "-o", str(td / "out/x"), str(src)],
                       capture_output=True, text=True, cwd=td)
    assert r.returncode == 0 and (td / "out" / "x-1.kkml").exists()
    # morceau simple sans -o : rien écrit, INFO
    simple = td / "s.kkml"
    simple.write_text(SIMPLE, encoding="utf-8")
    r = subprocess.run([sys.executable, str(SPLIT), str(simple)], capture_output=True, text=True, cwd=td)
    assert r.returncode == 0 and "rien à séparer" in r.stderr and not (td / "s-1.kkml").exists()
    # entrée absente -> ERROR exit 1
    r = subprocess.run([sys.executable, str(SPLIT), str(td / "nope.kkml")], capture_output=True, text=True, cwd=td)
    assert r.returncode == 1 and "kkml_split: ERROR:" in r.stderr
print("OK 2 CLI kkml_split : -n, <base>-<n>.kkml, -o base, simple inchangé, ERROR exit 1")

print("\nTous les tests kkml_split passent.")
