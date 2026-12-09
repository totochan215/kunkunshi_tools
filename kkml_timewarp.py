#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kkml_timewarp.py — moteur de déformation temporelle d'un fichier KKML.

Deux outils en ligne de commande l'utilisent :
- `kkml_double.py` (facteur 2)   : croches -> noires, toutes les durées ×2
  (en temps), `::vocal` réaligné, `@speed` ×2 pour conserver la durée absolue ;
- `kkml_halve.py`  (facteur 1/2) : noires -> croches, durées ÷2, `::vocal`
  réaligné, `@speed` ÷2. PAS toujours possible : si la subdivision conduit à
  une granularité hors EVENT_GRID (ex. hayabiki `A:B` 0,625 -> 0,3125), WARNING
  + la paire concernée est laissée telle quelle (abandon partiel).

Règles de transformation (par bloc ::tab, sur le flux de cases aplati ;
les lignes du bloc sont ensuite repliées à la largeur de la 1re ligne) :
- case vide `-` : aucun temps, inchangée (passe telle quelle) ;
- doubler : chaque case temporelle émet 2 cases. Une sous-partie à l'offset o
  part à 2o : partie entière = n° de case émise, reste = sous-offset
  (0 -> note principale, 0,5 -> straddle). Ex. `A/B` -> `A` `B` ;
  `A:B` (0, 0,625) -> `A` `-/B` (approx. : 0,625×2=1,25, B posé à 1,5) ; `A:B:C` -> `A` `B/C` ; note seule `A` ->
  `A` `.` (tenu) ; repos `⚪︎` -> `⚪︎` `.` ; marqueur `|: :|` -> `|: :|` `.` ;
- halver : les cases temporelles sont appairées dans l'ordre du flux (les `-`
  passent telles quelles) ; la paire (c1, c2) fusionne en UNE case :
  sous-parties de c1 à o/2, de c2 à 0,5+o/2. Représentable si les offsets
  obtenus forment un ensemble canonique (1 sous-partie : 0 ou 0,5 ; 2 :
  {0, 0,5} gobu ou {0, 0,625} hayabiki ; 3 : {0, 0,5, 0,75} ; 4 : EVENT_GRID
  complet), sinon WARNING + paire laissée telle quelle. Ex. `A` `B` ->
  `A/B` ; `A` `.` -> `A` ; `.` `B` -> `-/B` ; `A/B` `C/D` -> `A:B:C:D` ;
  `A/B` `C` -> {0, 0,25, 0,5} non canonique -> WARNING ; `A:B` `C` ->
  0,3125 hors grille -> WARNING ;
- marques de boucle (|: :| (: :) attachées aux tokens : début sur la 1re case
  émise, fin sur la dernière (doubler) ; reprises sur la case fusionnée
  (halver) ;
- straddle de tête `/B` (anacrouse t-0,5) : NON déformable (t-1 ou t-0,25 hors
  grille) -> WARNING + token conservé tel quel ;
- ::vocal : réaligné sur les cases émises (même appariement que ::tab).
  Doubler : les éléments du token (cf. _vocal_elements) sont distribués aux
  sous-parties jouées dans l'ordre, puis regroupés par case émise (token
  entier sur la 1re case si le token contient des parenthèses
  koedashi/koekiri). Halver : concaténation des deux tokens (`-` = aucun) ;
- @speed : valeur ×facteur ; absent -> inséré avec DEFAULT_SPEED ×facteur,
  pour conserver la durée absolue ; valeur illisible -> WARNING + inchangé ;
- tout le reste du fichier (autres métadonnées, ::lyrics, ::song, ::, commentaires)
  est conservé tel quel, ligne par ligne.

`warp_text(text, factor, tool, warn, info)` retourne le nouveau texte.
factor = 2 (doubler) ou 0.5 (halver).
"""

import re
import sys

import kkml2svg as k

_GRID = tuple(round(g, 6) for g in k.EVENT_GRID)   # (0, 0.25, 0.5, 0.75)


def _norm_kind(kind):
    """Normalisation légère du kind de section (miroir de parse_kkml)."""
    if kind in ("tab-lyrics", "tab-vocals"):
        return "vocal"
    if kind in k.LYRICS_VARIANTS:
        return "lyrics"
    if kind in k.SECTION_ALIASES:
        return k.SECTION_ALIASES[kind]
    return kind


def _with_marks(base, rs=False, re_=False, vs=False, ve=False):
    """Recompose un token de case à partir de sa base et des marques de boucle
    détachées par _strip_repeat_marks (ordre de re-découpe compatible)."""
    pre = ("(:" if vs else "") + ("|:" if rs else "")
    suf = (":|" if re_ else "") + (":)" if ve else "")
    return pre + base + suf


def _case_parts(tok):
    """Analyse un token de case ::tab. Retourne None pour une case vide (`-`),
    sinon un dict {nature, rs, re_, vs, ve, ev} où ev = liste triée
    (offset, note) des sous-parties JOUÉES (tenu/marqueur n'en ont aucune)."""
    rs, _base, re_, vs, ve, _koe = k._strip_repeat_marks(tok)
    nature, parts = k._classify_token(tok)
    if nature is None:
        return None
    offs = k._event_offsets(nature, [p for p, _ in parts])
    ev = []
    if nature not in ("tenuto", "marqueur"):
        for lbl, note in parts:
            if note not in ("", k.EMPTY_TOKEN):
                ev.append((float(offs[lbl]), note))
    ev.sort(key=lambda x: x[0])
    return {"nature": nature, "rs": rs, "re_": re_, "vs": vs, "ve": ve, "ev": ev}


def _bucket(off, factor):
    """Case émise (0/1) et sous-offset pour une sous-partie à `off` après
    multiplication par le facteur (doubler : facteur 2)."""
    no = off * factor
    c = 1 if no >= 1 else 0
    return c, no - c


def _representable(offs):
    """Ensemble d'offsets obtenable dans UNE case (canonique, cf. _classify_token
    + _event_offsets) : 0 sous-partie ; 1 : {0} ou {0,5} (straddle seul `-/B`) ;
    2 : {0, 0,5} gobu ou {0, 0,625} hayabiki ; 3 : {0, 0,5, 0,75} shuffle ;
    4 : EVENT_GRID complet."""
    s = sorted(offs)
    n = len(s)
    if n == 0:
        return True
    if n == 1:
        return s[0] in (0.0, 0.5)
    if n == 2:
        return s in ([0.0, 0.5], [0.0, 0.625])
    if n == 3:
        return s == [0.0, 0.5, 0.75]
    if n == 4:
        return s == [0.0, 0.25, 0.5, 0.75]
    return False


def _build_case(ev, rs, re_, vs, ve):
    """Construit le token d'une case fusionnée à partir de ses sous-parties
    jouées ev = [(offset, note)] triées (offsets supposés représentables)."""
    s = [o for o, _ in ev]
    if not ev:
        base = "" if (rs or re_ or vs or ve) else k.SUSTAIN_TOKEN
    elif len(ev) == 1:
        base = ev[0][1] if s[0] == 0.0 else "-/" + ev[0][1]
    elif len(ev) == 2:
        if s == [0.0, 0.5]:
            base = ev[0][1] + "/" + ev[1][1]          # gobu A/B
        else:
            base = ev[0][1] + ":" + ev[1][1]          # hayabiki A:B {0, 0,75}
    else:
        base = ":".join(nt for _, nt in ev)            # shuffle 3/4 notes
    return _with_marks(base, rs, re_, vs, ve)


def _double_token(tok):
    """Doubler : une case temporelle -> 2 cases (durées ×2 en temps)."""
    info = _case_parts(tok)
    if info is None:
        return [tok]                                   # case vide : 0 temps
    if info["nature"] == "marqueur":
        return [tok, k.SUSTAIN_TOKEN]                  # |: :| -> |: :|  .
    buckets = {0: [], 1: []}
    for off, note in info["ev"]:
        c, sub = _bucket(off, 2)
        buckets[c].append((sub, note))
    out = []
    for c in (0, 1):
        ps = sorted(buckets[c])
        mains = [nt for s, nt in ps if s == 0]
        strads = [nt for s, nt in ps if s > 0]
        if mains and strads:
            b = mains[0] + "/" + strads[0]
        elif strads:
            b = "-/" + strads[0]
        elif mains:
            b = mains[0]
        else:
            b = k.SUSTAIN_TOKEN                        # tenu
        out.append(_with_marks(b,
                               info["rs"] if c == 0 else False,
                               info["re_"] if c == 1 else False,
                               info["vs"] if c == 0 else False,
                               info["ve"] if c == 1 else False))
    return out


def _double_vocal(vtok, tok):
    """Doubler ::vocal : le token de la case d'origine -> 2 tokens (un par case
    émise). Les éléments (syllabes/points) sont distribués aux sous-parties
    jouées dans l'ordre, puis regroupés par case émise."""
    if vtok in ("", k.EMPTY_TOKEN):
        return ["-", "-"]
    if "(" in vtok or ")" in vtok:
        # parenthèses koedashi/koekiri : token entier sur la 1re case
        return [vtok, "-"]
    info = _case_parts(tok)
    ev = info["ev"] if info else []
    elems = k._vocal_elements(vtok)
    groups = {0: [], 1: []}
    for ei, e in enumerate(elems):
        pi = ei if ei < len(ev) else len(ev) - 1
        c, _sub = _bucket(ev[pi][0], 2) if ev else (0, 0.0)
        groups[c].append(e)
    out = []
    for c in (0, 1):
        s = "".join(e if e else "." for e in groups[c])
        out.append(s if s else "-")
    return out


def _half_pair(tok1, tok2):
    """Halver : fusionne 2 cases temporelles en UNE (durées ÷2).
    Retourne le token fusionné, ou None si non représentable (offsets hors
    ensemble canonique -> l'appelant émet WARNING + paire inchangée)."""
    i1, i2 = _case_parts(tok1), _case_parts(tok2)
    ev = [(round(o * 0.5, 6), nt) for o, nt in i1["ev"]] + \
         [(round(0.5 + o * 0.5, 6), nt) for o, nt in i2["ev"]]
    ev.sort(key=lambda x: x[0])
    if not _representable([o for o, _ in ev]):
        return None
    rs = i1["rs"] or i2["rs"]
    vs = i1["vs"] or i2["vs"]
    re_ = i1["re_"] or i2["re_"]
    ve = i1["ve"] or i2["ve"]
    return _build_case(ev, rs, re_, vs, ve)


def _half_vocal(v1, v2):
    """Halver ::vocal : concaténation des deux tokens de la paire
    (`-` = aucun). Les parenthèses éventuelles restent équilibrées."""
    e1 = v1 not in ("", k.EMPTY_TOKEN)
    e2 = v2 not in ("", k.EMPTY_TOKEN)
    if not e1 and not e2:
        return "-"
    if not e2:
        return v1
    if not e1:
        return v2
    return v1 + v2


def _warp_flats(tab_flat, voc_flat, factor, warn):
    """Transforme les flux aplatis d'un bloc ::tab (et ::vocal apparié).
    Retourne (new_tab, new_voc) — new_voc = None si pas de bloc vocal."""
    new_tab = []
    new_voc = [] if voc_flat is not None else None

    def v(i):
        return voc_flat[i] if voc_flat is not None and i < len(voc_flat) else "-"

    if factor == 2:
        for i, tok in enumerate(tab_flat):
            if _case_parts(tok) is None:
                # case vide `-` : 0 temps -> 1 case, le token vocal reste accroché
                new_tab.append(tok)
                if voc_flat is not None:
                    new_voc.append(v(i))
            else:
                new_tab.extend(_double_token(tok))
                if voc_flat is not None:
                    new_voc.extend(_double_vocal(v(i), tok))
        return new_tab, new_voc

    # halver : appariement des cases temporelles dans l'ordre du flux
    pending = None

    def flush_single(idx):
        warn(f"case orpheline '{tab_flat[idx]}' (nombre impair de cases "
             f"temporelles en fin de bloc) : laissée telle quelle")
        new_tab.append(tab_flat[idx])
        if voc_flat is not None:
            new_voc.append(v(idx))

    for i, tok in enumerate(tab_flat):
        if _case_parts(tok) is None:                   # case vide `-` : passe telle quelle
            if pending is not None:
                flush_single(pending)
                pending = None
            new_tab.append(tok)
            if voc_flat is not None:
                new_voc.append(v(i))
        elif pending is None:
            pending = i
        else:
            merged = _half_pair(tab_flat[pending], tok)
            if merged is None:
                warn(f"paire '{tab_flat[pending]}' + '{tok}' non représentable à la "
                     f"demi-granularité (offsets hors grille canonique {list(k.EVENT_GRID)}) : "
                     f"laissée telle quelle")
                new_tab.extend([tab_flat[pending], tok])
                if voc_flat is not None:
                    new_voc.extend([v(pending), v(i)])
            else:
                new_tab.append(merged)
                if voc_flat is not None:
                    new_voc.append(_half_vocal(v(pending), v(i)))
            pending = None
    if pending is not None:
        flush_single(pending)
    return new_tab, new_voc


def _warp_block(tab_lines, voc_lines, factor, warn, info):
    """Transforme un bloc ::tab (liste de lignes de tokens) et son bloc ::vocal
    apparié (liste de lignes, ou None). Retourne (new_tab_lines, new_voc_lines
    ou None) : les flux aplatis sont repliés à la largeur de la 1re ligne."""
    tab_lines = [list(ln) for ln in tab_lines]
    lead = None
    if tab_lines and tab_lines[0] and tab_lines[0][0].startswith("/"):
        lead = tab_lines[0][0]
        tab_lines[0] = tab_lines[0][1:]
        warn(f"straddle de tête '{lead}' (anacrouse t-0,5) non déformable "
             f"(t-1 ou t-0,25 hors grille) : conservé tel quel")
    if not any(tab_lines):
        # bloc vide : on conserve tel quel (y compris le vocal s'il existe)
        return ([" ".join(ln) for ln in tab_lines if ln],
                [" ".join(ln) for ln in voc_lines] if voc_lines is not None else None)
    tab_flat = [t for ln in tab_lines for t in ln]
    voc_flat = None
    if voc_lines is not None:
        voc_flat = []
        for li, ln in enumerate(tab_lines):
            vv = voc_lines[li] if li < len(voc_lines) else []
            voc_flat.extend(list(vv[:len(ln)]) + ["-"] * max(0, len(ln) - len(vv)))
    W = len(tab_lines[0]) if tab_lines[0] else 8
    new_tab, new_voc = _warp_flats(tab_flat, voc_flat, factor, warn)
    new_tab_lines = [new_tab[i:i + W] for i in range(0, len(new_tab), W)]
    if lead is not None and new_tab_lines:
        new_tab_lines[0].insert(0, lead)
    voc_out = None
    if voc_lines is not None:
        voc_out = [new_voc[i:i + W] for i in range(0, len(new_voc), W)]
    return (new_tab_lines, voc_out)


def warp_text(text, factor, tool="kkml_timewarp", warn=None, info=None):
    """Déforme temporellement un texte KKML (factor = 2 doubler, 0.5 halver).
    Retourne le nouveau texte. `warn`/`info` : callbacks de diagnostic
    (défaut : stderr '<tool>: WARNING/INFO: message')."""
    if warn is None:
        warn = lambda m: print(f"{tool}: WARNING: {m}", file=sys.stderr)
    if info is None:
        info = lambda m: print(f"{tool}: INFO: {m}", file=sys.stderr)
    if factor not in (2, 0.5):
        raise ValueError(f"factor {factor!r} non supporté (2 ou 0.5)")
    out = text.splitlines()

    # --- 1) @speed : valeur ×facteur (remplacement en place) ---
    speed_seen = False
    for i, ln in enumerate(out):
        s = ln.strip()
        if not s.startswith("@") or s.startswith("::"):
            continue
        m = re.match(r"(\s*@)(\S+)\s*(.*)", ln)
        if not m:
            continue
        key, val = m.group(2), m.group(3).strip()
        if key not in k.META_KEYS and len(key) > 1:
            for mk in sorted(k.META_KEYS, key=len, reverse=True):
                if key.startswith(mk) and len(key) > len(mk):
                    key, val = mk, key[len(mk):] + ((" " + val) if val else "")
                    break
        if key in k.META_ALIASES:
            key = k.META_ALIASES[key]
        if key == "speed":
            speed_seen = True
            toks = val.split(None, 1)
            v0 = toks[0] if toks else ""
            if re.fullmatch(r"\d+(\.\d+)?", v0) and float(v0) > 0:
                newv = f"{float(v0) * factor:g}"
                tail = (" " + toks[1]) if len(toks) > 1 else ""
                out[i] = f"{m.group(1)}speed {newv}{tail}"
            else:
                warn(f"@speed {val!r} illisible : ligne inchangée "
                     f"(durée absolue non garantie)")

    # --- 2) blocs ::tab (+ ::vocal attenant, meme a travers une fermeture ::) ---
    # Le parser rattache un bloc ::vocal au dernier bloc ::tab vu (meme s'ils
    # sont separes par une ligne de fermeture `::` et des lignes vides) :
    # on garde le bloc ::tab courant "en attente" (pending) et on l'emet des
    # qu'un ::vocal se presente (fusion tab+vocal) ou qu'une autre section
    # ou la fin du fichier arrive (tab seul).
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
        # lignes transparentes entre ::tab et ::vocal : vides, commentaires,
        # fermeture `::`
        t = out[x].strip()
        return (not t) or t.startswith("#") or t == "::"

    n = len(out)
    pending = None          # (start, content, extras, end) du bloc ::tab en attente

    def emit_pending(vocal=None):
        """Remplace le bloc ::tab en attente par sa version deformee.
        vocal = (v0, vcontent, vextras, vend) si un bloc ::vocal est rattache."""
        nonlocal n, pending
        start, content, extras, j = pending
        voc = None
        if vocal is not None:
            v0, voc, vextras, vend = vocal
        else:
            vend = j
        new_tab, new_voc = _warp_block(content, voc, factor, warn, info)
        repl = [" ".join(ln) for ln in new_tab] + extras
        if voc is not None:
            # on conserve telles quelles les lignes entre la fin du ::tab et le
            # marqueur ::vocal (fermeture `::`, lignes vides, commentaires)
            repl += out[j:v0] + [out[v0]] + [" ".join(ln) for ln in new_voc] + vextras
            if vextras:
                info("lignes vides/commentaires a l'interieur du bloc ::vocal : "
                     "deplaces en fin de bloc")
        if extras and voc is None:
            info("lignes vides/commentaires a l'interieur du bloc ::tab : "
                 "deplaces en fin de bloc")
        out[start:vend] = repl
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
                    emit_pending()          # deux ::tab qui se suivent
                content, extras, j = collect(i + 1)
                pending = (i + 1, content, extras, j)
                i = j
                continue
            if kind == "vocal" and pending is not None and \
                    all(blank_or_comment(x) for x in range(pending[3], i)):
                vcontent, vextras, k2 = collect(i + 1)
                i = emit_pending(vocal=(i, vcontent, vextras, k2))
                continue
            if pending is not None:
                emit_pending()              # autre section (::lyrics...) : tab seul
            i += 1
            continue
        if pending is None and not saw_marker and s and \
                not s.startswith("#") and not s.startswith("@"):
            content, extras, j = collect(i)   # section ::tab implicite
            pending = (i, content, extras, j)
            i = j
            continue
        i += 1
    if pending is not None:
        emit_pending()

    # --- 3) @speed absent : insertion après le bloc d'en-tête ---
    if not speed_seen:
        # insertion collee au bloc d'en-tete (metadonnees/commentaires),
        # avant la 1re ligne vide qui le separe des sections
        idx = 0
        while idx < n and (out[idx].strip().startswith("#")
                           or out[idx].strip().startswith("@")):
            idx += 1
        newv = f"{k.DEFAULT_SPEED * factor:g}"
        out.insert(idx, f"@speed {newv}")
        info(f"pas de @speed dans le fichier : '@speed {newv}' inséré "
             f"(durée absolue conservée, défaut {k.DEFAULT_SPEED} BPM × {factor:g})")

    res = "\n".join(out)
    if text.endswith("\n"):
        res += "\n"
    return res
