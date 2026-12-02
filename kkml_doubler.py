#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kkml_doubler.py — double les durées d'un fichier KKML (croches -> noires).

Toutes les durées sont ×2 en temps (1 case = 1 temps -> 2 cases), le bloc
::vocal est réaligné sur les cases émises, et `@speed` est ×2 pour conserver
la durée absolue de l'interprétation (moteur : kkml_timewarp.py, voir sa
docstring pour les règles détaillées par nature de case).

Exemples (une case = 1 temps) :
    A       ->  A .        (noire -> noire + tenu)
    A/B     ->  A B        (gobu -> 2 cases)
    A:B     ->  A -/B      (hayabiki 0, 0,75 -> 0, 1,5)
    A:B:C   ->  A B/C
    ⚪︎       ->  ⚪︎ .       |: :|  ->  |: :| .

Usage :
    python3 kkml_doubler.py morceau.kkml                # réécrit le fichier en place
    python3 kkml_doubler.py -n morceau.kkml             # mode test (dry run, stdout)
    python3 kkml_doubler.py -n -o double.kkml m.kkml    # écrit dans un autre fichier

Diagnostics sur stderr : kkml_doubler: INFO/WARNING/ERROR.
"""

import argparse
import sys

import kkml_timewarp as tw

TOOL = "kkml_doubler"


def main():
    ap = argparse.ArgumentParser(
        description="Double les durées d'un fichier KKML (croches -> noires, "
                    "@speed x2, ::vocal réaligné ; durée absolue conservée).")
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

    out = tw.warp_text(text, 2, tool=TOOL)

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
        print(f"{TOOL}: INFO: fichier doublé (durées x2, @speed x2) : {target}",
              file=sys.stderr)


if __name__ == "__main__":
    main()
