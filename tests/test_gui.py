# -*- coding: utf-8 -*-
"""Tests de kkml_gui.py : construction de la ligne de commande kkml2svg.py
(fonction construire_commande, utilisable sans tkinter), répertoire des
scripts (mode dépôt vs version portable embarquée) et génération de
dist/kunkunshi_gui_portable.py par build_portable.py.

Usage :
    python3 tests/test_gui.py
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import kkml_gui as gui

ANBA = ROOT / "samples" / "kkml" / "安波節.kkml"

# 1. commande minimale : entrée seule, scripts_dir explicite
cmd = gui.construire_commande(str(ANBA), scripts_dir="/tmp/scripts")
assert cmd == [sys.executable, "/tmp/scripts/kkml2svg.py", str(ANBA)], cmd
print("OK 1 commande minimale (entrée seule)")

# 2. toutes les options, dans l'ordre documenté
cmd = gui.construire_commande(
    str(ANBA), sortie="out.svg", layout="nomura", cols=8, kinsoku="strict",
    focus="3", focus_color="#ff0000", events_map="ev.json",
    player=True, samples="/tmp/samples", scripts_dir="/tmp/scripts")
assert cmd == [sys.executable, "/tmp/scripts/kkml2svg.py", str(ANBA),
               "-o", "out.svg", "-c", "8", "-l", "nomura", "--kinsoku", "strict",
               "-F", "3", "--focus-color", "#ff0000",
               "--events-map", "ev.json", "--player", "--samples", "/tmp/samples"], cmd
print("OK 2 commande complète (toutes les options kkml2svg)")

# 3. options vides/None -> absentes de la commande
cmd = gui.construire_commande(str(ANBA), sortie=None, layout=None, cols=None,
                              kinsoku=None, focus=None, focus_color=None,
                              events_map=None, player=False, samples=None,
                              scripts_dir="/tmp/scripts")
assert cmd == [sys.executable, "/tmp/scripts/kkml2svg.py", str(ANBA)], cmd
print("OK 3 options vides -> absentes (noms dérivés par kkml2svg)")

# 3b. changer_extension : .svg <-> .html selon --player, cas limites
assert gui.changer_extension("a.svg", True) == "a.html"
assert gui.changer_extension("a.html", False) == "a.svg"
assert gui.changer_extension("", True) == ""
assert gui.changer_extension("a.svg", False) == "a.svg"
assert gui.changer_extension("a.html", True) == "a.html"
assert gui.changer_extension("a.txt", True) == "a.txt"
assert gui.changer_extension("a.SVG", True) == "a.html"
print("OK 3b changer_extension : .svg<->.html, vide et extensions autres inchangées")

# 4. mode dépôt : repertoire_scripts() = racine du dépôt, kkml2svg.py présent
rep = gui.repertoire_scripts()
assert rep == str(ROOT) and os.path.isfile(os.path.join(rep, "kkml2svg.py"))
assert gui._DIR_SCRIPTS == str(ROOT)  # mis en cache
print("OK 4 repertoire_scripts() mode dépôt (kkml2svg.py à côté de kkml_gui.py)")

# 5. marqueur présent dans kkml_gui.py et build_portable.py génère un fichier valide
src = (ROOT / "kkml_gui.py").read_text(encoding="utf-8")
assert "SCRIPTS_EMBEDDED = {}" in src
with tempfile.TemporaryDirectory() as td:
    sortie = Path(td) / "portable.py"
    r = subprocess.run([sys.executable, str(ROOT / "build_portable.py"),
                        "--output", str(sortie)], capture_output=True, text=True)
    assert r.returncode == 0 and sortie.is_file(), r.stderr
    gen = sortie.read_text(encoding="utf-8")
    assert "SCRIPTS_EMBEDDED = {}" not in gen
    assert "SCRIPTS_EMBEDDED = {'kkml2svg.py':" in gen
    assert "'kkml_clean.py':" in gen
    assert "def main():" in gen  # sources des scripts embarquées
    r = subprocess.run([sys.executable, "-m", "py_compile", str(sortie)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
print("OK 5 build_portable.py -> fichier portable valide (marqueur remplacé, compile)")

# 5b. commande kkml_clean (onglet clean) : -n, -o, en place
cmd = gui.construire_commande_clean(str(ANBA), scripts_dir="/tmp/scripts")
assert cmd == [sys.executable, "/tmp/scripts/kkml_clean.py", str(ANBA)], cmd
cmd = gui.construire_commande_clean(str(ANBA), sortie="out.kkml", dry_run=True,
                                     scripts_dir="/tmp/scripts")
assert cmd == [sys.executable, "/tmp/scripts/kkml_clean.py", str(ANBA),
               "-n", "-o", "out.kkml"], cmd
print("OK 5b commande kkml_clean : -n, -o, sans option")

# 6. fumée : la commande construite lance bien kkml2svg sur un échantillon
with tempfile.TemporaryDirectory() as td:
    out = Path(td) / "anba.svg"
    cmd = gui.construire_commande(str(ANBA), sortie=str(out), layout="vertical")
    r = subprocess.run(cmd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert out.is_file() and "<svg" in out.read_text(encoding="utf-8")
print("OK 6 fumée : construire_commande + kkml2svg -> SVG produit")

# 7. fumée : commande kkml_clean en mode test (-n) sur un échantillon
cmd = gui.construire_commande_clean(str(ANBA), dry_run=True)
r = subprocess.run(cmd, capture_output=True, text=True)
assert r.returncode == 0 and "::tab" in r.stdout, r.stderr
print("OK 7 fumée : construire_commande_clean + kkml_clean -n -> KKML sur stdout")

print("\nTous les tests kkml_gui passent.")
