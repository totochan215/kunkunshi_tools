#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kkml_halver.py — divise par deux les durées d'un fichier KKML (noires -> croches).

Toutes les durées sont ÷2 en temps (2 cases temporelles fusionnent en 1),
le bloc ::vocal est réaligné, et `@speed` est ÷2 pour conserver la durée
absolue de l'interprétation (moteur : kkml_timewarp.py, voir sa docstring
pour les règles détaillées). PAS toujours possible : si la fusion conduit à
une granularité non supportée (offsets hors de la grille intra-case
EVENT_GRID = 0, 0,25, 0,5, 0,75, ex. hayabiki `A:B` 0,75 -> 0,375), WARNING
+ la paire concernée est laissée telle quelle (abandon partiel).

Exemples (une case = 1 temps) :
    A B       ->  A/B       (2 noires -> gobu)
    A .       ->  A         (tenu absorbé, aucun événement)
    . B       ->  -/B
    A/B C/D   ->  A:B:C:D   (shuffle 4 notes)
    A/B C     ->  non représentable ({0, 0,25, 0,5}) : WARNING, paire inchangée
    A:B C     ->  0,375 hors grille : WARNING, paire inchangée

Usage :
    python3 kkml_halver.py morceau.kkml                # réécrit le fichier en place
    python3 kkml_halver.py -n morceau.kkml             # mode test (dry run, stdout)
    python3 kkml_halver.py -n -o mita.kkml m.kkml      # écrit dans un autre fichier

Diagnostics sur stderr : kkml_halver: INFO/WARNING/ERROR.
"""

import argparse
import sys

import kkml_timewarp as tw

TOOL = "kkml_halver"


def main():
    ap = argparse.ArgumentParser(
        description="Divise par deux les durées d'un fichier KKML (noires -> croches, "
                    "@speed /2, ::vocal réaligné ; durée absolue conservée).")
    ap.add_argument("input", help="fichier KKML d'entrée")
    ap.add_argument("-n", "--dry-run", action="store_true",
                    help="mode test : affiche le résultat sans écraser l'original")
    ap.add_argument("-o", "--output", help="fichier de sortie (avec -n, ou à la place de l'entrée)")
    args = ap.parse_args()

    try:
        with open(args.input, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print(f"{TOOL}: ERROR: lecture impossible : {e}", file=sys.stderr)
        sys.exit(1)

    out = tw.warp_text(text, 0.5, tool=TOOL)

    if args.dry_run:
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(out)
            print(f"{TOOL}: INFO: résultat écrit dans {args.output} (original intact)",
                  file=sys.stderr)
        else:
            sys.stdout.write(out)
    else:
        target = args.output or args.input
        with open(target, "w", encoding="utf-8") as f:
            f.write(out)
        print(f"{TOOL}: INFO: fichier halvé (durées /2, @speed /2) : {target}",
              file=sys.stderr)


if __name__ == "__main__":
    main()
