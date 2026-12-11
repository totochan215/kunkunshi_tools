#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_portable.py — Génère une version portable de la GUI en un seul fichier.

Lit kkml_gui.py et les scripts du dépôt embarqués dans la GUI (onglets
kkml2svg, KKML->KKML, split/merge, kkml2pdf, kkml2mid, Portama), et produit
dist/kunkunshi_gui_portable.py : au lancement, ce fichier écrit les scripts
embarqués dans %TEMP%\\kunkunshi_tools_<pid>\\ (supprimé à la fermeture) et
les exécute en sous-processus (kkml2pdf.py y importe kkml2svg.py depuis ce
même dossier). Les scripts restent séparés dans le dépôt (CLI utilisable).

Usage :
    python3 build_portable.py [--output dist/kunkunshi_gui_portable.py]

Le fichier généré n'est pas destiné à être versionné.
"""

import argparse
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))

SCRIPTS = ["kkml2svg.py", "kkml_clean.py", "kkml_beautify.py", "kkml_double.py",
           "kkml_halve.py", "kkml_expand.py", "kkml_split.py", "kkml_merge.py",
           "kkml2pdf.py", "kkml2mid.py", "kkml2portama.py", "portama2kkml.py"]

MARQUEUR = "SCRIPTS_EMBEDDED = {}"


def main():
    parse = argparse.ArgumentParser(
        description="Génère dist/kunkunshi_gui_portable.py (GUI + scripts embarqués).")
    parse.add_argument("--output",
                       default=os.path.join(ICI, "dist", "kunkunshi_gui_portable.py"),
                       help="chemin du fichier généré "
                            "(défaut : dist/kunkunshi_gui_portable.py)")
    args = parse.parse_args()

    with open(os.path.join(ICI, "kkml_gui.py"), encoding="utf-8") as f:
        gui = f.read()
    if MARQUEUR not in gui:
        sys.exit(f"Erreur : marqueur {MARQUEUR!r} introuvable dans kkml_gui.py.")

    embarques = {nom: open(os.path.join(ICI, nom), encoding="utf-8").read()
                 for nom in SCRIPTS}
    bloc = "SCRIPTS_EMBEDDED = " + repr(embarques)
    portable = gui.replace(MARQUEUR, bloc, 1)

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(portable)
    taille = os.path.getsize(args.output)
    print(f"OK : {args.output} ({taille / 1024:.0f} Ko, "
          f"{len(embarques)} scripts embarqués)")


if __name__ == "__main__":
    main()
