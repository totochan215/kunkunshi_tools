#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kkml_split.py — sépare un medley KKML en un fichier KKML par chanson (::song).

Un fichier KKML peut contenir plusieurs morceaux (medley) déclarés par des
marqueurs `::song <titre>` / `::song` / `::section` (alias). Portama (et d'autres
outils mono-morceau) ne gère pas les medleys : ce séparateur produit **N fichiers
KKML, un par chanson**.

Règles :
- un "morceau" = les blocs de contenu (::tab/::vocal/::lyrics et fermetures `::`)
  qui suivent un marqueur ::song, jusqu'au prochain ::song ; le contenu avant le
  1er ::song forme un morceau sans titre (label None) ;
- les lignes de métadonnées (@…), quel que soit leur emplacement, sont copiées
  EN HAUT de chaque fichier produit (ordre conservé) ;
- si le morceau a un label ::song, il devient le `@title` du fichier produit
  (le @title global est remplacé ; sans label, le @title global est conservé) ;
- tout le reste (sections, commentaires, lignes vides) est conservé tel quel, SAUF les lignes vides de fin de morceau (supprimées : forme canonique, round-trip split/merge byte-identique sur fichiers canoniques) ;
- un fichier sans aucun ::song retourne un seul morceau (texte inchangé).

Utilisé par kkml2portama.py (qui produit alors un JSON Portama par chanson).

Usage :
    python3 kkml_split.py medley.kkml                     # -> medley-1.kkml, medley-2.kkml, ...
    python3 kkml_split.py medley.kkml -o out/base         # -> out/base-1.kkml, ...
    python3 kkml_split.py -n medley.kkml                  # mode test : affiche les morceaux sur stdout
    python3 kkml_split.py -n -o out/base medley.kkml      # écrit les fichiers sans écraser... (avec -n : écrit quand même)

Diagnostics sur stderr : kkml_split: INFO/WARNING/ERROR.
"""

import argparse
import os
import re
import sys

import kkml2svg as k

_SONG_KINDS = {"song"}   # kind canonique ; ::part = sous-section de ::song = contenu, PAS un marqueur de scission


def _section_kind(stripped):
    """kind canonique d'une ligne `::...` (miroir de parse_kkml), ou None."""
    if not stripped.startswith("::"):
        return None
    if stripped == "::":
        return "::"   # fermeture
    rest = stripped[2:].strip()
    parts = rest.split(None, 1)
    kind = parts[0] if parts else "tab"
    if kind in ("tab-lyrics", "tab-vocals"):
        return "vocal"
    if kind in k.LYRICS_VARIANTS:
        return "lyrics"
    if kind in k.SECTION_ALIASES:
        return k.SECTION_ALIASES[kind]
    return kind


def split_text(text, tool="kkml_split", warn=None, info=None):
    """Sépare un texte KKML (medley) en liste de (label, texte KKML d'un morceau).
    label = titre du ::song (None si contenu avant le 1er ::song)."""
    if warn is None:
        warn = lambda m: print(f"{tool}: WARNING: {m}", file=sys.stderr)
    if info is None:
        info = lambda m: print(f"{tool}: INFO: {m}", file=sys.stderr)
    lines = text.splitlines()
    meta_lines = []          # lignes @… globales (hors bloc ::song), ordre conservé
    songs = []               # [(label, [lignes de contenu], [lignes @ locales du ::song])]
    cur_label = None
    cur_lines = None
    cur_local = None
    in_song = False          # dans un bloc ::song ouvert : les lignes @… sont LOCALES au morceau
    for ln in lines:
        s = ln.strip()
        kind = _section_kind(s)
        if s == "::":
            in_song = False
        if s.startswith("@") and not s.startswith("::"):
            if in_song and cur_lines is not None:
                cur_local.append(ln)      # métadonnée locale du ::song : reste dans le morceau
            else:
                meta_lines.append(ln)
            continue
        if kind in _SONG_KINDS:
            in_song = True
            label = s[2:].strip().split(None, 1)[1].strip() if len(s[2:].strip().split(None, 1)) > 1 else ""
            songs.append((label or None, [], []))
            cur_label, cur_lines, cur_local = songs[-1]
            continue
        if cur_lines is None:
            if not s:
                continue          # lignes vides avant le 1er contenu/::song : ignorées
            # contenu avant le 1er ::song : morceau sans label
            songs.append((None, [], []))
            cur_label, cur_lines, cur_local = None, songs[-1][1], songs[-1][2]
        cur_lines.append(ln)
    if not songs:
        return [(None, text)]

    out = []
    has_title = any(re.match(r"\s*@title\b", m) for m in meta_lines)
    for label, content, local in songs:
        # forme canonique : pas de lignes vides de fin de morceau (la s\u00e9paration entre
        # morceaux est rajout\u00e9e par kkml_merge) -> round-trip split/merge byte-identique
        while content and not content[-1].strip():
            content.pop()
        # métas local-only (@page_break_before/@block_break_before, 2026-12-12) :
        # un saut avant le seul morceau d'un fichier splitté n'a pas de sens ->
        # non promues en globales (sinon WARNING « localisable uniquement dans
        # un bloc ::song/::part » au re-parsing)
        local = [m for m in local
                 if not re.match(r"\s*@(\w+)", m) or
                 re.match(r"\s*@(\w+)", m).group(1) not in k.LOCAL_META_ONLY]
        metas = list(meta_lines) + list(local)
        if label is not None:
            # le label ::song devient le @title du morceau (remplac\u00e9 EN PLACE,
            # ordre des m\u00e9tadonn\u00e9es conserv\u00e9 ; sinon ins\u00e9r\u00e9 en t\u00eate)
            if has_title:
                metas = [f"@title {label}" if re.match(r"\s*@title\b", m) else m
                         for m in metas]
            else:
                metas.insert(0, f"@title {label}")
            has_title = True
        body = metas + ([""] if metas and any(l.strip() for l in content) else []) + content
        out.append((label, "\n".join(body) + ("\n" if text.endswith("\n") else "")))
    if len(out) == 1:
        return [(out[0][0], text)]   # pas de ::song : texte inchangé
    info(f"medley séparé en {len(out)} morceaux")
    return out


def _ensure_parent(path):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)


def main():
    ap = argparse.ArgumentParser(
        description="Sépare un medley KKML en un fichier KKML par chanson (::song).")
    ap.add_argument("input", help="fichier KKML d'entrée (medley ou morceau simple)")
    ap.add_argument("-n", "--dry-run", action="store_true",
                    help="mode test : affiche le(s) morceau(x) sur stdout")
    ap.add_argument("-o", "--output", help="base de sortie : <base>-<n>.kkml (défaut : base de l'entrée)")
    args = ap.parse_args()

    try:
        with open(args.input, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print(f"kkml_split: ERROR: lecture impossible : {e}", file=sys.stderr)
        sys.exit(1)

    songs = split_text(text)

    if args.dry_run:
        for i, (label, t) in enumerate(songs):
            if len(songs) > 1:
                print(f"# ===== morceau {i + 1}" + (f" : {label}" if label else "") + " =====")
            sys.stdout.write(t)
        return

    if len(songs) == 1:
        if not args.output:
            print("kkml_split: INFO: un seul morceau (pas de ::song) : rien à séparer, "
                  "fichier inchangé", file=sys.stderr)
            return
        _ensure_parent(args.output)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(songs[0][1])
        print(f"kkml_split: INFO: morceau écrit dans {args.output}", file=sys.stderr)
        return
    base = args.output or os.path.splitext(args.input)[0]
    for i, (label, t) in enumerate(songs):
        target = f"{base}-{i + 1}.kkml"
        _ensure_parent(target)
        with open(target, "w", encoding="utf-8") as f:
            f.write(t)
        print(f"kkml_split: INFO: morceau {i + 1}" + (f" ({label})" if label else "") +
              f" -> {target}", file=sys.stderr)


if __name__ == "__main__":
    main()
