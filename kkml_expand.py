#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kkml_expand.py — développe un fichier KKML en KKML LINÉAIRE (boucles déroulées).

Même moteur que le player (B3) : `expand_playback` appliqué aux CASES de chaque
bloc ::tab (pas seulement aux notes) avec la carte des contrôles B2
(`build_control_map`) :
- boucle instrumentale `|: ... :|` : le corps (cases t_start..t_end inclus) est
  émis `passes` fois EN TOUT (défaut 2, surcharge `@track_count`), puis on continue ;
- boucle vocale `(: ... :)` : idem, `passes` = nombre de couplets de la section
  hors hayashi (défaut 1 si aucun couplet renseigné, surcharge `@vocal_track_count`) ;
- boucles imbriquées gérées (pile, comme expand_playback).

Le bloc ::vocal attenant est déroulé EN MÊME TEMPS (mêmes cases, mêmes passes) —
comme le player le joue/chante (B11) ; les couplets eux-mêmes restent dans
`::lyrics` (inchangé). Les marqueurs de boucle (`|:`, `:|`, `(:`, `:)`) sont
retirés des tokens émis — un pur marqueur de boucle (case = 1 temps sans note)
devient un tenu `.` pour conserver le temps. Case vide `-` : 0 temps, rattachée
à la case précédente (répétée avec elle). Straddle de tête `/B` : conservé tel
quel en tête de bloc. Le reste du fichier (métadonnées — `@speed` inchangé, la
durée absolue croît c'est le but — `::lyrics`, `::song`, commentaires, lignes
vides) est conservé tel quel, ligne par ligne ; les lignes des blocs ::tab/::vocal
sont repliées à la largeur de la 1re ligne d'origine.

Limitation connue : le ::vocal source ne contient qu'une passe de syllabes —
à chaque passage de la boucle vocale, c'est le MÊME texte vocal qui est répété
(les couplets complets sont dans ::lyrics).

Usage :
    python3 kkml_expand.py morceau.kkml                # réécrit le fichier en place
    python3 kkml_expand.py -n morceau.kkml             # mode test (dry run, stdout)
    python3 kkml_expand.py -n -o développé.kkml m.kkml

Diagnostics sur stderr : kkml_expand: INFO/WARNING/ERROR.
"""

import argparse
import re
import sys

import kkml2svg as k


def _strip_loop_marks_tab(tok):
    """Token ::tab sans marqueurs de boucle : base seule ; pur marqueur de boucle
    (base vide) -> tenu `.` (conserve le temps de la case) ; case vide `-`
    inchangée (0 temps)."""
    _rs, base, _re_, _vs, _ve, _koe = k._strip_repeat_marks(tok)
    if base == "":
        return k.SUSTAIN_TOKEN
    return base


def _strip_loop_marks_vocal(vtok):
    """Token ::vocal sans marqueurs de boucle vocale `(:` / `:)` (les parenthèses
    koedashi/koekiri `(` / `)` seules sont conservées)."""
    if vtok.startswith("(:"):
        vtok = vtok[2:]
    if vtok.endswith(":)"):
        vtok = vtok[:-2]
    return vtok


def _expand_sections(song):
    """Cases de tous les blocs ::tab aplaties (ordre global, t continu comme
    build_control_map) + expansion par expand_playback sur des pseudo-événements
    (une par case consommant du temps). Retourne (flat, expanded) :
    flat = liste de dicts {si, li, tok, vtok, t, case} par position aplatie
    (cases ET cases vides `-`), expanded = liste des index globaux de `flat`
    dans l'ordre de lecture DÉROULÉE."""
    sections = k._build_sections(song, k.TUTO)
    controls = k.build_control_map(song)
    flat = []          # {si, li, tok, vtok, t|None, case(bool)}
    pseudo = []        # {"n": index dans flat, "t": t} pour chaque case temporisable
    t = 0.0
    for si, (_title, content, kind, vocal, _lead, _mel) in enumerate(sections):
        if kind != "tab":
            continue
        voc = vocal or []
        for li, tok in enumerate(content):
            vtok = voc[li] if li < len(voc) else "-"
            nature, _parts = k._classify_token(tok)
            if nature is None:
                flat.append({"si": si, "li": li, "tok": tok, "vtok": vtok,
                             "t": None, "case": False})
            else:
                flat.append({"si": si, "li": li, "tok": tok, "vtok": vtok,
                             "t": t, "case": True})
                pseudo.append({"n": len(flat) - 1, "t": t})
                t += 1.0
    if not pseudo:
        return flat, []
    expanded = [e["n"] for e in k.expand_playback(pseudo, controls)]
    return flat, expanded


def _emit_section(flat, expanded, si, strip_vocal):
    """Tokens (tab, vocal) du bloc ::tab d'index de section `si`, dans l'ordre
    déroulé `expanded`. Les cases vides `-` suivent leur case précédente
    (répétées avec elle) ; les vides de TÊTE de section sont émis en tête.
    Retourne (tab_tokens, voc_tokens)."""
    pos = [i for i, f in enumerate(flat) if f["si"] == si]
    casepos = [i for i in pos if flat[i]["case"]]
    if not casepos:
        return ([f["tok"] for f in (flat[i] for i in pos)],
                [f["vtok"] for f in (flat[i] for i in pos)])
    # chaque case vide est rattachée à la dernière case <= sa position
    # (les vides avant la 1re case = tête de section)
    trailing = {}
    lead_empties = []
    for i in pos:
        if flat[i]["case"]:
            continue
        prev = [p for p in casepos if p <= i]
        if prev:
            trailing.setdefault(prev[-1], []).append(i)
        else:
            lead_empties.append(i)
    tab, voc = [], []
    emitted = False
    for gi in expanded:
        f = flat[gi]
        if f["si"] != si:
            continue
        if not emitted and lead_empties:
            for ei in lead_empties:
                tab.append(_strip_loop_marks_tab(flat[ei]["tok"]))
                voc.append(flat[ei]["vtok"])
            emitted = True
        emitted = True
        tab.append(_strip_loop_marks_tab(f["tok"]))
        voc.append(_strip_loop_marks_vocal(f["vtok"]) if strip_vocal else f["vtok"])
        for ei in trailing.get(gi, []):
            tab.append(_strip_loop_marks_tab(flat[ei]["tok"]))
            voc.append(_strip_loop_marks_vocal(flat[ei]["vtok"]) if strip_vocal else flat[ei]["vtok"])
    return tab, voc


def _norm_kind(kind):
    if kind in ("tab-lyrics", "tab-vocals"):
        return "vocal"
    if kind in k.LYRICS_VARIANTS:
        return "lyrics"
    if kind in k.SECTION_ALIASES:
        return k.SECTION_ALIASES[kind]
    return kind


def expand_text(text, tool="kkml_expand", warn=None, info=None):
    """Développe les boucles d'un texte KKML. Retourne le nouveau texte."""
    if warn is None:
        warn = lambda m: print(f"{tool}: WARNING: {m}", file=sys.stderr)
    if info is None:
        info = lambda m: print(f"{tool}: INFO: {m}", file=sys.stderr)
    if not text.strip():
        print(f"{tool}: ERROR: fichier vide", file=sys.stderr)
        sys.exit(1)
    try:
        song = k.parse_kkml(text)
    except Exception as e:
        print(f"{tool}: ERROR: KKML illisible par le parser : {e}", file=sys.stderr)
        sys.exit(1)
    flat, expanded = _expand_sections(song)
    n_loops = sum(1 for c in k.build_control_map(song)
                  if c["kind"] in ("loop_start", "vocal_loop_start"))
    if not expanded or n_loops == 0:
        info("aucune boucle à dérouler (texte inchangé)")
        return text
    info(f"{n_loops} boucle(s) déroulée(s) : {len(flat)} cases -> {len(expanded)} cases émises")

    out = text.splitlines()

    def collect(start):
        content, extras, j = [], [], start
        while j < len(out) and not out[j].strip().startswith("::"):
            t = out[j].strip()
            if t and not t.startswith("#") and not t.startswith("@"):
                content.append(out[j].split())
            elif t:
                extras.append(out[j])
            j += 1
        return content, extras, j

    def blank_or_comment(x):
        t = out[x].strip()
        return (not t) or t.startswith("#") or t == "::"

    n = len(out)
    pending = None   # (start, content, extras, end, sec_index)
    sec_i = 0

    def emit_pending(vocal=None):
        nonlocal n, pending
        start, content, extras, j, si = pending
        lead = None
        lines = [list(ln) for ln in content]
        if lines and lines[0] and lines[0][0].startswith("/"):
            lead = lines[0][0]
            lines[0] = lines[0][1:]
        W = len(lines[0]) if lines and lines[0] else 8
        tab, voc = _emit_section(flat, expanded, si, strip_vocal=vocal is not None)
        # on reconstruit les lignes aplaties d'origine pour préserver les `-`
        # de tête de section : _emit_section gère déjà lead_empties ; ici on
        # replie simplement les tokens émis
        new_tab = [tab[i:i + W] for i in range(0, len(tab), W)]
        if lead is not None and new_tab:
            new_tab[0].insert(0, lead)
        repl = [" ".join(ln) for ln in new_tab] + extras
        voc_end = j
        if vocal is not None:
            v0, vcontent, vextras, vend = vocal
            new_voc = [voc[i:i + W] for i in range(0, len(voc), W)]
            repl += out[j:v0] + [out[v0]] + [" ".join(ln) for ln in new_voc] + vextras
            voc_end = vend
            if vextras:
                info("lignes vides/commentaires à l'intérieur du bloc ::vocal : déplacés en fin de bloc")
        if extras and vocal is None:
            info("lignes vides/commentaires à l'intérieur du bloc ::tab : déplacés en fin de bloc")
        out[start:voc_end] = repl
        n = len(out)
        end = start + len(repl)
        pending = None
        return end

    i = 0
    saw_marker = False
    while i < n:
        s = out[i].strip()
        if s.startswith("::"):
            saw_marker = True
            if s == "::":
                i += 1
                continue
            parts = s[2:].strip().split(None, 1)
            kind = _norm_kind(parts[0]) if parts else "tab"
            if kind == "tab":
                if pending is not None:
                    emit_pending()
                content, extras, j = collect(i + 1)
                pending = (i + 1, content, extras, j, sec_i)
                sec_i += 1
                i = j
                continue
            if kind == "vocal" and pending is not None and \
                    all(blank_or_comment(x) for x in range(pending[3], i)):
                vcontent, vextras, k2 = collect(i + 1)
                i = emit_pending(vocal=(i, vcontent, vextras, k2))
                continue
            if pending is not None:
                emit_pending()
            i += 1
            continue
        if pending is None and not saw_marker and s and \
                not s.startswith("#") and not s.startswith("@"):
            content, extras, j = collect(i)
            pending = (i, content, extras, j, sec_i)
            sec_i += 1
            i = j
            continue
        i += 1
    if pending is not None:
        emit_pending()

    res = "\n".join(out)
    if text.endswith("\n"):
        res += "\n"
    return res


def main():
    ap = argparse.ArgumentParser(
        description="Développe un fichier KKML en KKML linéaire (boucles |: :| / (: :) "
                    "déroulées comme dans le player, ::vocal déroulé en même temps).")
    ap.add_argument("input", help="fichier KKML d'entrée")
    ap.add_argument("-n", "--dry-run", action="store_true",
                    help="mode test : affiche le résultat sans écraser l'original")
    ap.add_argument("-o", "--output", help="fichier de sortie (avec -n, ou à la place de l'entrée)")
    args = ap.parse_args()

    try:
        with open(args.input, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print(f"kkml_expand: ERROR: lecture impossible : {e}", file=sys.stderr)
        sys.exit(1)

    out = expand_text(text)

    if args.dry_run:
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(out)
            print(f"kkml_expand: INFO: résultat écrit dans {args.output} (original intact)",
                  file=sys.stderr)
        else:
            sys.stdout.write(out)
    else:
        target = args.output or args.input
        with open(target, "w", encoding="utf-8") as f:
            f.write(out)
        print(f"kkml_expand: INFO: fichier développé (boucles déroulées) : {target}",
              file=sys.stderr)


if __name__ == "__main__":
    main()
