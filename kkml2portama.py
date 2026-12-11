#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kkml2portama.py — convertit un fichier KKML en JSON Portama (portama.com/kunkun4).

Usage :
    python3 kkml2portama.py morceau.kkml                 # -> morceau.json
    python3 kkml2portama.py morceau.kkml -o out.json
    cat morceau.kkml | python3 kkml2portama.py -         # stdin -> stdout
    python3 kkml2portama.py medley.kkml                  # -> medley-1.json, medley-2.json, ...
    python3 kkml2portama.py medley.kkml -o base          # -> base-1.json, base-2.json, ...

Un medley (plusieurs ::song) produit **un JSON par chanson** (Portama ne gère pas
les medleys) : séparation par kkml_split.py. Sans -o, un morceau simple -> <base>.json.

Correspondance (inverse de portama2kkml.py, cf. docs/portama-format.md) :
- une case KKML = une PAIRE de cellules Portama (principale paire + à cheval impaire) :
  `A` -> main seule ; `A/B` -> main + straddle isSmall ; `A:B` (hayabiki) -> main
  isSmall + straddle isSmall ; `As` (kuubanchi) -> main isSmall seule ; `-/B` ->
  straddle seule ; `-`/`.`/marqueur purs -> paire vide (marqueur de boucle -> tenu,
  les marques |: :| (: :) vont en repeatStart/End, vocalRepStart/End sur la cellule) ;
- dans complétés de paires vides en queue seulement si nécessaire ; paires vides
  terminales retirées (comme portama2kkml) ; cellsPerDan = @cells_per_dan x 2
  (défaut 24) ; numDans = nombre de dans ;
- notes -> PUA (carte inverse de PUA_TO_KANJI ; ⚪/○ -> U+E030 silence) ; position
  hors carte -> WARNING + cellule vide ; altérations ♯/♭ -> acc sharp/flat ;
  ornements ' * -> u, " -> nu, ^ -> k (v < = -> WARNING, ignorés) ; yubii ①-④ ->
  yubii 1-4 ; accord A+B -> note + note2 (WARNING si suffixes sur la 2e note) ;
  shuffle A:B:C (3+ notes) -> WARNING, 2 premières notes en A:B ; straddle de tête
  /B (anacrouse) -> WARNING, ignoré (pas représentable) ;
- ::vocal -> allRubyData {"1": [ligne par dan, 3 caractères par paire, texte sur la
  cellule principale, complété d'espaces pleine chasse]} + vocalPosMarkers sur les
  cellules (`(`/`)` -> mid cellule principale, `.(` `.)` -> mid à cheval,
  `..(` `..)` -> bot à cheval ; points `.` non exportés dans le texte ruby, v1) ;
- ::lyrics -> allLyricsData {"1": [un frame par couplet]} : content = lignes du
  couplet jointes, `|` -> saut de ligne ; positions de frames en grille simple
  (comme les samples) ; sans ::lyrics -> frame placeholder "歌詞を入力" ;
- métadonnées : @title (ruby ［b］《r》 -> b[r]) -> title, findname = titre clair ;
  @choshi -> choshi (5 codes ; inconnu -> WARNING + hon) ; @speed/@rhythm/@rhythm_mode/
  @musicno/@chogen/@base_note -> speed/rhythm/rhythmMode/musicno/chogen (chogen
  esclave de @base_note : chogen = midi - 55 ; défauts speed "104", chogen "5",
  rhythm "0", rhythmMode "0") ; @vocal_track_count -> trackCount (défaut : nb de
  couplets si le morceau a une boucle vocale, sinon 1), currentTrack 1 ;
  @track_count (boucle instrumentale) -> WARNING, non représentable dans Portama ;
  @cells_per_dan -> cellsPerDan (x2) ; layout KKML ignoré (orientation "landscape").

Diagnostics sur stderr : kkml2portama: INFO/WARNING/ERROR.
"""

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import kkml2svg as k
import kkml_split as _split
import portama2kkml as p2k

TOOL = "kkml2portama"

KANJI_TO_PUA = {v: chr(cp) for cp, v in p2k.PUA_TO_KANJI.items()}
KANJI_TO_PUA[k.REST_TOKEN] = ""     # ⚪ silence -> U+E030
KANJI_TO_PUA["○"] = ""
KANJI_TO_PUA["⚪"] = ""
CHOSHI_TO_CODE = {v: c for c, v in p2k.CHOSHI_MAP.items()}

YUBII_SUFFIX = {chr(0x3280 + i): i + 1 for i in range(4)}
ORN_SUFFIX_TO_PORTAMA = {"'": "u", "*": "u", '"': "nu", "^": "k"}
ORN_SUFFIX_UNSUPPORTED = ("v", "<", "=")   # hypothèses portama2kkml non confirmées


def _warn(msg):
    print(f"{TOOL}: WARNING: {msg}", file=sys.stderr)


def _info(msg):
    print(f"{TOOL}: INFO: {msg}", file=sys.stderr)


def _split_note(sub):
    """Décompose un sous-token de note ::tab -> (core, acc, orn, yubii, kuubanchi).
    acc = 'sharp'/'flat'/'' ; orn = 'u'/'nu'/'k'/'' ; yubii = 1-4 ou 0 ;
    kuubanchi = bool (suffixe `s`)."""
    acc, orn, yubii, kuub = "", "", 0, False
    s = sub
    while s and s[-1] in YUBII_SUFFIX:
        yubii = YUBII_SUFFIX[s[-1]]
        s = s[:-1]
    tech = []
    while s and s[-1] in k.TECHNIQUE_CHARS and s[-1] not in "()♯♭":
        tech.append(s[-1])
        s = s[:-1]
    while s and s[-1] in ("♯", "♭"):
        acc = "sharp" if s[-1] == "♯" else "flat"
        s = s[:-1]
    for ch in reversed(tech):
        if ch in ORN_SUFFIX_TO_PORTAMA:
            orn = ORN_SUFFIX_TO_PORTAMA[ch]
        elif ch == "s":
            kuub = True
        elif ch in ORN_SUFFIX_UNSUPPORTED:
            _warn(f"ornement {ch!r} non supporté par Portama (hypothèse non confirmée) : ignoré")
    return s, acc, orn, yubii, kuub


def _mk_cell(pua, acc="", orn="", yubii=0, small=False, flags=None, note2=None):
    c = {"note": pua}
    if acc:
        c["acc"] = acc
    if orn:
        c["orn"] = orn
    if yubii:
        c["yubii"] = yubii
    if small:
        c["isSmall"] = True
    if flags:
        for f in ("repeatStart", "repeatEnd", "vocalRepStart", "vocalRepEnd"):
            if flags.get(f):
                c[f] = True
    if note2:
        c["note2"] = note2
    return c


def _empty_pair(flags=None):
    main = {"note": ""}
    if flags:
        for f in ("repeatStart", "repeatEnd", "vocalRepStart", "vocalRepEnd"):
            if flags.get(f):
                main[f] = True
    return main, {"note": "", "isSmall": True}


def _note_cell(sub, small):
    """Cellule pour un sous-token de note. Retourne (cell, kuubanchi)."""
    core, acc, orn, yubii, kuub = _split_note(sub)
    if not core:
        return None, kuub
    pua = KANJI_TO_PUA.get(core)
    if pua is None:
        _warn(f"position {core!r} hors carte PUA Portama : cellule vide")
        return None, kuub
    return _mk_cell(pua, acc, orn, yubii, small or kuub), kuub


def _case_to_pair(tok):
    """Une case KKML (token) -> paire de cellules Portama [main, straddle]."""
    rs, base, re_, vs, ve, _koe = k._strip_repeat_marks(tok)
    flags = {"repeatStart": rs, "repeatEnd": re_, "vocalRepStart": vs, "vocalRepEnd": ve}
    nature, parts = k._classify_token(tok)

    def put_flags(main, strad):
        if not any(flags.values()):
            return main, strad
        if main.get("note"):
            for f, v in flags.items():
                if v:
                    main[f] = True
        else:
            for f, v in flags.items():
                if v:
                    strad[f] = True
        return main, strad

    if nature is None or nature in ("marqueur", "tenuto"):
        return put_flags(*_empty_pair())
    if nature == "repos":
        main, kuub = _note_cell(k.REST_TOKEN, False)
        main, _ = put_flags(main, {"note": "", "isSmall": True})
        return main, {"note": "", "isSmall": True}
    if nature == "note":
        main, _kuub = _note_cell(base, False)
        if main is None:
            return put_flags(*_empty_pair())
        return put_flags(main, {"note": "", "isSmall": True})
    if nature == "accord":
        members = [m for m in re.split(r"[+=\-]", base) if m]
        main, _kuub = _note_cell(members[0], False)
        if main is None:
            return put_flags(*_empty_pair())
        if len(members) > 1:
            core2, acc2, orn2, yubii2, _k2 = _split_note(members[1])
            pua2 = KANJI_TO_PUA.get(core2)
            if pua2 is None:
                _warn(f"accord : 2e note {core2!r} hors carte PUA : ignorée")
            else:
                if acc2 or orn2 or yubii2:
                    _warn(f"accord : suffixes sur la 2e note {members[1]!r} ignorés (note2 nu)")
                main["note2"] = pua2
            if len(members) > 2:
                _warn(f"accord à {len(members)} notes : seules les 2 premières exportées")
        return put_flags(main, {"note": "", "isSmall": True})
    if nature == "gobu":
        main, _kuub = _note_cell(parts[0][1], False)
        if main is None:
            main = {"note": ""}
        strad_note, _ = _note_cell(parts[1][1], True)
        strad = strad_note if strad_note is not None else {"note": "", "isSmall": True}
        if not strad.get("note"):
            strad = {"note": "", "isSmall": True}
        return put_flags(main, strad)
    # hayabiki (2 notes) / shuffle (N) : main isSmall + straddle isSmall ; N>2 -> WARNING
    main, _kuub = _note_cell(parts[0][1], True)
    if main is None:
        main = {"note": "", "isSmall": True}
    else:
        main["isSmall"] = True
    if len(parts) == 2:
        strad_note, _ = _note_cell(parts[1][1], True)
        strad = strad_note if strad_note is not None else {"note": "", "isSmall": True}
        if not strad.get("note"):
            strad = {"note": "", "isSmall": True}
    else:
        _warn(f"shuffle à {len(parts)} notes {base!r} : Portama = 2 cellules/paire, "
              f"seules les 2 premières notes exportées")
        strad_note, _ = _note_cell(parts[1][1], True)
        strad = strad_note if strad_note is not None else {"note": "", "isSmall": True}
    return put_flags(main, strad)


def _dan_to_cells(tokens):
    """Ligne ::tab (tokens de cases) -> liste de cellules Portama (2 par case),
    paires vides terminales retirées."""
    cells = []
    for tok in tokens:
        main, strad = _case_to_pair(tok)
        cells.append(main)
        cells.append(strad)
    while len(cells) >= 2 and not cells[-2].get("note") and not cells[-2].get("note2") \
            and not any(f in cells[-2] for f in ("repeatStart", "repeatEnd", "vocalRepStart", "vocalRepEnd")) \
            and not cells[-1].get("note") and not any(f in cells[-1] for f in ("repeatStart", "repeatEnd", "vocalRepStart", "vocalRepEnd")):
        cells.pop()
        cells.pop()
    return cells


def _vocal_token_parse(vtok):
    """Token ::vocal -> (texte ruby, markers) ; markers = [(side, pos, kind)] avec
    side = 'main'/'strad', pos = 'top'/'mid'/'bot', kind = 'vocalStart'/'vocalEnd'.
    `(`/`)` nus -> cellule principale (mid, comme les samples Portama) ; précédés
    de points -> cellule à cheval (1 point = mid, 2+ = bot ; 0 point à cheval = top,
    indiscernable du main -> main). Les points restants ne vont pas dans le texte ruby."""
    text = ""
    markers = []
    dots = 0
    for ch in vtok:
        if ch == ".":
            dots += 1
            continue
        if ch == "(":
            if dots == 0:
                markers.append(("main", "mid", "vocalStart"))
            else:
                markers.append(("strad", "mid" if dots == 1 else "bot", "vocalStart"))
            dots = 0
            continue
        if ch == ")":
            if dots == 0:
                markers.append(("main", "mid", "vocalEnd"))
            else:
                markers.append(("strad", "mid" if dots == 1 else "bot", "vocalEnd"))
            dots = 0
            continue
        text += ch
        dots = 0
    return text, markers


def _unit_vocal(tab_blk, voc_blk, n_pairs_per_dan):
    """Blocs ::tab + ::vocal d'un morceau -> (allRubyData, vocalPosMarkers par cellule).
    allRubyData = {"1": [ligne par dan, 3 caractères par paire]} ; retourne ({}, {})
    si pas de bloc ::vocal."""
    if voc_blk is None:
        return {}, {}
    if len(voc_blk.lines) > len(tab_blk.lines):
        _warn(f"::vocal a {len(voc_blk.lines)} lignes pour {len(tab_blk.lines)} dan(s) de ::tab : "
              f"lignes surnum\u00e9raires ignor\u00e9es")
    ruby_lines = []
    markers = {}   # (dan_idx, pair_idx, side) -> {pos: kind}
    any_text = False
    for di, tab_line in enumerate(tab_blk.lines):
        vline = voc_blk.lines[di] if di < len(voc_blk.lines) else []
        n = n_pairs_per_dan[di]
        line = ""
        for j in range(n):
            vtok = vline[j] if j < len(vline) else "-"
            if vtok in ("", "-"):
                line += "　" * 3
                continue
            text, marks = _vocal_token_parse(vtok)
            if text:
                any_text = True
            line += (text + "　" * 3)[:3]
            for side, pos, kind in marks:
                key = (di, j, side)
                markers.setdefault(key, {})[pos] = kind
        ruby_lines.append(line)
    ard = {"1": ruby_lines} if any_text or markers else {}
    return ard, markers


def _kkml_title_to_portama(title):
    """Titre KKML (ruby ｛base｝《lecture》) -> titre Portama (base[lecture])."""
    return re.sub(r"｛([^｝]*)｝《([^》]*)》", r"\1[\2]", title)


def _plain_title(title):
    return re.sub(r"｛([^｝]*)｝《[^》]*》", r"\1", title)


def _cells_per_dan(text, meta_pairs_max):
    m = re.search(r"^\s*@(cells_per_dan|cols)\s+(\d+)", text, re.M)
    cpd = int(m.group(2)) * 2 if m else 24
    if meta_pairs_max * 2 > cpd:
        _warn(f"dan de {meta_pairs_max} cases > cellsPerDan/2 : cellsPerDan porté à {meta_pairs_max * 2}")
        cpd = meta_pairs_max * 2
    return cpd


def convert_unit_to_portama(text, song, unit):
    """Convertit UN morceau (texte KKML complet d'un ::song) en dict JSON Portama."""
    label, tab_blk, voc_blk, lyr_blk = unit
    # méta EFFECTIVE du morceau (hiérarchique, comme @rhythm dans le player) :
    # globale surchargée par les métas locales du bloc ::song — couvre aussi le
    # cas d'un fichier à UN seul ::song (pas re-découpé par kkml_split)
    sec_metas = dict(k.effective_section_meta(song))
    meta = sec_metas.get(label if label is not None else "", song.meta)

    # --- score ---
    score = []
    n_pairs = []
    for line in tab_blk.lines:
        cells = _dan_to_cells(line)
        score.append(cells)
        n_pairs.append(len(cells) // 2)
    # straddle de tête /B : pas représentable
    if getattr(tab_blk, "leading_straddle", None):
        _warn(f"straddle de tête /{tab_blk.leading_straddle} (anacrouse t-0,5) : "
              f"pas représentable dans Portama, ignoré")
    cpd = _cells_per_dan(text, max(n_pairs) if n_pairs else 0)

    # --- vocal ---
    all_ruby, markers = _unit_vocal(tab_blk, voc_blk, n_pairs)
    # vocalPosMarkers sur les cellules du score
    for (di, j, side), posmap in markers.items():
        if di >= len(score):
            continue
        ci = 2 * j + (0 if side == "main" else 1)
        if ci < len(score[di]):
            score[di][ci]["vocalPosMarkers"] = posmap

    # --- lyrics ---
    if lyr_blk is not None and any(l.strip() for l in lyr_blk.lines):
        verses = k._split_verses(lyr_blk.lines)
        frames = []
        for vi, verse in enumerate(verses):
            content = "\n".join(ln.replace("|", "\n") for ln in verse)
            frames.append({"id": f"frame-{vi + 1}", "content": content,
                           "x": 724 - 67 * (vi % 3), "y": 25 + 297 * (vi // 3),
                           "width": 52, "height": 247, "fontSize": "10pt"})
        all_lyrics = {"1": frames}
    else:
        all_lyrics = {"1": [{"id": "frame-1", "content": "歌詞を入力",
                             "x": 655.875, "y": 20, "width": 105.125, "height": 267.5,
                             "fontSize": "10pt"}]}

    # --- métadonnées ---
    title_kkml = label if label is not None else (meta.get("title") or "")
    fields = p2k.portama_fields_from_meta(meta)
    choshi_kkml = meta.get("choshi", "")
    choshi = CHOSHI_TO_CODE.get(choshi_kkml)
    if choshi is None:
        if choshi_kkml:
            _warn(f"@choshi {choshi_kkml!r} inconnu des 5 codes Portama : 'hon' émis")
        choshi = "hon"
    # trackCount : @vocal_track_count, sinon nb de couplets si boucle vocale, sinon 1
    vocal_rep = any(c.get("vocalRepStart") or c.get("vocalRepEnd")
                    for dan in score for c in dan)
    vtc = k._meta_pos_int(meta, "vocal_track_count")
    if vtc:
        track_count = vtc
    elif vocal_rep and lyr_blk is not None:
        track_count = max(sum(1 for v in k._split_verses(lyr_blk.lines)
                              if not k._is_hayashi(v[0])), 1)
    else:
        track_count = 1
    if k._meta_pos_int(meta, "track_count"):
        _warn("@track_count (boucle instrumentale) : pas de champ Portama dédié, ignoré")

    return {
        "version": "2.2",
        "musicno": int(fields.get("musicno", 0)) if str(fields.get("musicno", "0")).lstrip("-").isdigit() else fields.get("musicno", 0),
        "userId": 0,
        "numDans": len(score),
        "cellsPerDan": cpd,
        "score": score,
        "allRubyData": all_ruby,
        "price": 0,
        "isPublished": 0,
        "viewsize": 100,
        "trackCount": track_count,
        "currentTrack": 1,
        "title": _kkml_title_to_portama(title_kkml),
        "findname": _plain_title(title_kkml),
        "speed": str(fields.get("speed") or k.DEFAULT_SPEED),
        "chogen": str(fields.get("chogen") or 5),
        "choshi": choshi,
        "rhythm": str(fields.get("rhythm") or 0),
        "rhythmMode": str(fields.get("rhythmMode") or 0),
        "orientation": "landscape",
        "allLyricsData": all_lyrics,
        "lyricsPageBreak": "auto",
        "lyricsDisplayNumber": "yes",
        "lyricsFontSize": "10pt",
        "lyricsFontFamily": "mincho",
        "lyricsWritingMode": "vertical",
        "rubyPrintMode": "current",
        "print_duration": "no",
    }


def _units_of(song):
    """Regroupe les blocs du song parsé en morceaux : [(label, tab_blk, voc_blk, lyr_blk)].
    label = titre du ::song courant (None avant le 1er)."""
    units = []
    cur_label = None
    cur = None
    for blk in song.blocks:
        if blk.kind == "song":
            cur_label = blk.label
            continue
        if blk.kind == "tab":
            cur = (cur_label, blk, None, None)
            units.append(cur)
        elif cur is not None and blk.kind == "vocal" and cur[2] is None:
            units[-1] = (cur[0], cur[1], blk, cur[3])
            cur = units[-1]
        elif cur is not None and blk.kind == "lyrics" and cur[3] is None:
            units[-1] = (cur[0], cur[1], cur[2], blk)
            cur = units[-1]
    return units


def convert_kkml_to_portama(text):
    """Convertit un texte KKML (un ou plusieurs morceaux) en liste de dicts JSON
    Portama, un par morceau (::song)."""
    if not text.strip():
        print(f"{TOOL}: ERROR: fichier vide", file=sys.stderr)
        sys.exit(1)
    try:
        song = k.parse_kkml(text)
    except Exception as e:
        print(f"{TOOL}: ERROR: KKML illisible par le parser : {e}", file=sys.stderr)
        sys.exit(1)
    units = _units_of(song)
    if not units:
        print(f"{TOOL}: ERROR: aucune section ::tab", file=sys.stderr)
        sys.exit(1)
    # un morceau par ::song : on res découpe le texte pour avoir les métadonnées
    # et le contenu propres à chaque morceau (kkml_split)
    if len(units) > 1:
        parts = _split.split_text(text, tool=TOOL, warn=lambda m: print(f"{TOOL}: WARNING: {m}", file=sys.stderr),
                                  info=lambda m: None)
        out = []
        for (label, ptext), unit in zip(parts, units):
            psong = k.parse_kkml(ptext)
            out.append(convert_unit_to_portama(ptext, psong, unit))
        return out
    return [convert_unit_to_portama(text, song, units[0])]


def main():
    ap = argparse.ArgumentParser(description="Convertit un fichier KKML en JSON Portama "
                                             "(un JSON par chanson si medley).")
    ap.add_argument("input", help="fichier KKML (ou - pour stdin)")
    ap.add_argument("-o", "--output", help="fichier JSON de sortie (morceau simple) ; "
                                           "base <base>-<n>.json si medley (défaut : <base>.json)")
    args = ap.parse_args()

    if args.input == "-":
        text = sys.stdin.read()
    else:
        try:
            with open(args.input, encoding="utf-8") as f:
                text = f.read()
        except OSError as e:
            print(f"{TOOL}: ERROR: lecture impossible : {e}", file=sys.stderr)
            sys.exit(1)

    datas = convert_kkml_to_portama(text)

    if args.input == "-" and not args.output:
        if len(datas) > 1:
            print(f"{TOOL}: ERROR: medley sur stdin : donner un fichier d'entrée (pas '-')",
                  file=sys.stderr)
            sys.exit(1)
        json.dump(datas[0], sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return

    if len(datas) == 1:
        target = args.output or os.path.splitext(args.input)[0] + ".json"
        d0 = os.path.dirname(target)
        if d0:
            os.makedirs(d0, exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            json.dump(datas[0], f, ensure_ascii=False, indent=2)
            f.write("\n")
        _info(f"morceau -> {target}")
    else:
        base = args.output or os.path.splitext(args.input)[0]
        for i, d in enumerate(datas):
            target = f"{base}-{i + 1}.json"
            d0 = os.path.dirname(target)
            if d0:
                os.makedirs(d0, exist_ok=True)
            with open(target, "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False, indent=2)
                f.write("\n")
            _info(f"morceau {i + 1} ({d.get('title', '')!r}) -> {target}")


if __name__ == "__main__":
    main()
