#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kkml_merge.py — fusionne plusieurs morceaux KKML en UNE compilation (medley).

Inverse de kkml_split.py : chaque fichier en entree devient un morceau
`::song <label>` (le label = le @title du fichier, ou son nom de fichier sans
extension si le fichier n'a pas de @title).

Règles :
- en-tête commun = les métadonnées (@…) du PREMIER fichier (ordre conservé),
  sauf @title ; une métadonnée absente du 1er fichier mais présente dans un autre
  est ajoutée à l'en-tête (INFO) ; même clé avec des valeurs différentes ->
  WARNING, la valeur du 1er fichier est retenue ;
- le @title de chaque morceau devient le label de son ::song (pas dans l'en-tête) ;
  option -t pour donner un @title à la compilation produite elle-même ;
- `@format KKML` est assuré en 1re ligne (ajouté + INFO s'il est absent) ;
- le corps de chaque morceau = le fichier d'entrée débarrassé de ses lignes @…,
  lignes vides de début/fin supprimées ; tout le reste est conservé tel quel ;
- un fichier contenant déjà des marqueurs ::song -> WARNING (aplati en un seul morceau) ;
- un seul fichier en entrée -> compilation à un seul morceau (INFO).

Round-trip : kkml_split(kkml_merge(morceaux)) redonne les morceaux (à lignes vides près) ;
kkml_merge(kkml_split(compilation)) redonne la compilation, sans son @title propre
(remplacé par les labels des ::song à la scission ; restituable avec -t).

Usage :
    python3 kkml_merge.py m1.kkml m2.kkml                 # -> stdout
    python3 kkml_merge.py -o medley.kkml m1.kkml m2.kkml
    python3 kkml_merge.py -t "Mon medley" -o out.kkml *.kkml

Diagnostics sur stderr : kkml_merge: INFO/WARNING/ERROR.
"""

import argparse
import os
import sys

from kkml_split import _section_kind, _SONG_KINDS


def _meta_kv(line):
    """(clé, valeur) d'une ligne de métadonnée @…, ou None si ce n'est pas une méta."""
    s = line.strip()
    if not s.startswith("@"):
        return None
    rest = s[1:].split(None, 1)
    if not rest:
        return ("", "")
    return (rest[0].lower(), rest[1].strip() if len(rest) > 1 else "")


def _strip_edge_blanks(lines):
    i, j = 0, len(lines)
    while i < j and not lines[i].strip():
        i += 1
    while j > i and not lines[j - 1].strip():
        j -= 1
    return lines[i:j]


def merge_texts(texts, labels=None, title=None, tool="kkml_merge", warn=None, info=None):
    """Fusionne une liste de textes KKML en un texte de compilation.

    texts  = [texte KKML, ...] (dans l'ordre des morceaux) ;
    labels = [label ou None, ...] : repli si le texte n'a pas de @title
             (None -> "morceau <n>") ;
    title  = @title de la compilation produite (None = pas de @title).
    Retourne le texte KKML de la compilation."""
    if warn is None:
        warn = lambda m: print(f"{tool}: WARNING: {m}", file=sys.stderr)
    if info is None:
        info = lambda m: print(f"{tool}: INFO: {m}", file=sys.stderr)
    if labels is None:
        labels = [None] * len(texts)
    if len(labels) != len(texts):
        raise ValueError("labels et texts doivent avoir la même taille")

    songs = []        # [(label, [lignes de corps])]
    header = []       # lignes @… de l'en-tête COMMUN (clés identiques dans tous les fichiers)
    # passe 1 : collecter les métas de chaque fichier
    files = []        # [(label, metas=[(ligne,(k,v))], body=[lignes])]
    for ti, text in enumerate(texts):
        metas, body = [], []
        for ln in text.splitlines():
            kv = _meta_kv(ln)
            if kv is not None:
                metas.append((ln, kv))
            else:
                body.append(ln)
        title_val = None
        for _ln, (k, v) in metas:
            if k == "title" and title_val is None:
                title_val = v
        label = title_val or labels[ti] or f"morceau {ti + 1}"
        files.append((label, metas, body))
    # clés communes = présentes avec la MÊME valeur (non vide) dans TOUS les fichiers -> en-tête
    all_keys = []
    for _label, metas, _body in files:
        for _ln, (k, v) in metas:
            if k != "title" and k not in all_keys:
                all_keys.append(k)
    common = {}
    for k in all_keys:
        vals = [dict((kk, vv) for _l, (kk, vv) in metas).get(k) for _l, metas, _b in files]
        if all(v is not None and v == vals[0] and v != "" for v in vals):
            common[k] = vals[0]
    # passe 2 : en-tête = clés communes (lignes du 1er fichier) ; le reste -> méta LOCALE du ::song
    for ti, (label, metas, body) in enumerate(files):
        local_meta = []
        for ln, (k, v) in metas:
            if k == "title":
                continue
            if k in common:
                if ti == 0:
                    header.append(ln)
                continue
            if v:
                warn(f"@{k} : {v!r} (morceau {ti + 1}) -> m\u00e9tadonn\u00e9e locale du ::song {label!r}")
            local_meta.append(ln)
        body = _strip_edge_blanks(body)
        if any(_section_kind(ln.strip()) in _SONG_KINDS for ln in body):
            warn(f"morceau {ti + 1} contient d\u00e9j\u00e0 des ::song : aplati en un seul morceau")
        if not body and not local_meta:
            warn(f"morceau {ti + 1} ({label!r}) sans contenu (seulement des m\u00e9tadonn\u00e9es)")
        if local_meta:
            body = local_meta + body
        songs.append((label, body))

    # @format KKML en 1re ligne
    if not any(_meta_kv(ln) and _meta_kv(ln)[0] == "format" for ln in header):
        header.insert(0, "@format KKML")
        info("@format KKML ajouté en tête de la compilation")
    # @title de la compilation après @format/@version
    if title is not None:
        pos = 0
        for ln in header:
            kv = _meta_kv(ln)
            if kv and kv[0] in ("format", "version"):
                pos += 1
            else:
                break
        header.insert(pos, f"@title {title}")

    out = list(header)
    for label, body in songs:
        out.append("")
        out.append(f"::song {label}")
        out.extend(body)
    text = "\n".join(out) + "\n"
    info(f"compilation de {len(songs)} morceau(x) produite")
    return text


def main():
    ap = argparse.ArgumentParser(
        description="Fusionne plusieurs morceaux KKML en une compilation (inverse de kkml_split).")
    ap.add_argument("inputs", nargs="+",
                    help="fichiers KKML à fusionner, dans l'ordre des morceaux")
    ap.add_argument("-o", "--output",
                    help="fichier de sortie (défaut : stdout)")
    ap.add_argument("-t", "--title",
                    help="@title de la compilation produite")
    args = ap.parse_args()

    texts, labels = [], []
    for path in args.inputs:
        try:
            with open(path, encoding="utf-8") as f:
                texts.append(f.read())
        except OSError as e:
            print(f"kkml_merge: ERROR: lecture impossible : {e}", file=sys.stderr)
            sys.exit(1)
        labels.append(os.path.splitext(os.path.basename(path))[0])
    if len(texts) == 1:
        print("kkml_merge: INFO: un seul morceau : compilation à un seul morceau",
              file=sys.stderr)

    out = merge_texts(texts, labels=labels, title=args.title)

    if args.output:
        d = os.path.dirname(args.output)
        if d:
            os.makedirs(d, exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(out)
        print(f"kkml_merge: INFO: compilation ({len(texts)} morceau(x)) -> {args.output}",
              file=sys.stderr)
    else:
        sys.stdout.write(out)


if __name__ == "__main__":
    main()
