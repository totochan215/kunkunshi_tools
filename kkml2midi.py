#!/usr/bin/env python3
"""Convertit un fichier KKML en fichier MIDI standard (SMF, format 1).

La carte d'événements de kkml2svg.py (ordre de lecture tuto) est le pivot :
les boucles sont expansées par expand_playback (moteur B2, décision de
développer la chanson), chaque événement devient une note MIDI dont la
hauteur vient de kandokoro_midi (calibration 2026-12-01 : @base_note/@chogen
+ offsets de cordes de @choshi, embarqués depuis le KKML).

Fichier produit : SMF format 1, 2 pistes —
  piste 0 : nom, méta tempo (@speed en BPM, défaut 104 ; 1 temps = 1 beat =
            1 noire), mesure 4/4 ;
  piste 1 : nom = titre, program change GM n°107 Shamisen (valeur 106 en 0-based ; 107 = GM n°108 Koto)
            sur le canal 0, puis les notes : silences ignorées (le temps passe
            quand même), accords = plusieurs note-on au même tick, ornements
            (suffixes ' ⌝ ゙ u...) = vélocité relevée (112 au lieu de 100).
PPQ = 480 ticks par noire par défaut (--ppq). t en beats -> tick = round(t*PPQ)
; anacrose (t négatif, straddle de tête /B) : tout est décalé pour que le 1er
onset soit à tick 0. Durée d'une note = écart jusqu'à l'onset suivant de la
séquence expansée (1 temps pour la dernière).

Usage :
    python3 kkml2midi.py chanson.kkml -o chanson.mid
    python3 kkml2midi.py chanson.kkml                 # -> chanson.mid
    cat chanson.kkml | python3 kkml2midi.py - > chanson.mid   # stdin -> stdout

Options : -o/--output, -c/--cells-per-dan, -p/--dans-per-page (carte tuto),
--ppq, --program (0-based, défaut 106 = GM n°107 Shamisen), --channel (défaut 0),
--speed (BPM, surcharge @speed).

Messages stderr : "kkml2midi: LEVEL: message".
"""

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import kkml2svg as k

TOOL = "kkml2midi"
DEFAULT_PPQ = 480           # ticks par noire (1 temps = 1 beat = 1 noire)
DEFAULT_PROGRAM = 106       # program change 0-based : 106 = GM n°107 (Shamisen) ; 107 = GM n°108 (Koto)
GM_SHAMISEN = 107          # n° GM 1-based du Shamisen (valeur MIDI 0-based = 106)
DEFAULT_CHANNEL = 0
VELOCITY = 100
VELOCITY_ORNAMENT = 112     # note ornée (suffixe ' ⌝ ゙ u...) -> vélocité relevée
LAST_NOTE_BEATS = 1.0       # durée de la dernière note (pas d'onset suivant)
MIN_DUR_BEATS = 0.25        # durée min si onsets simultanés
DEFAULT_CHOSHI = "本調子"


def _vlq(n):
    """Encode un entier >= 0 en variable-length quantity (SMF, big-endian 7 bits)."""
    if n < 0:
        raise ValueError(f"VLQ négatif : {n}")
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


def _meta(mtype, payload):
    """Événement meta SMF (FF type longueur payload)."""
    return bytes([0xFF, mtype]) + _vlq(len(payload)) + payload


def _strip_loop_marks(token):
    """Retire les marqueurs de boucle collés au token (|: :| (: :))."""
    return (token.replace("|:", "").replace(":|", "")
                 .replace("(:", "").replace(":)", ""))


def _sub_token(tok, part):
    """Sous-token de la part (A/B après '/') — même sélection que kandokoro_midi."""
    if "/" in tok:
        sides = tok.split("/")
        return sides[0] if part == "A" else (sides[1] if len(sides) > 1 else "")
    return tok


def event_notes(ev, choshi, base):
    """Notes MIDI d'un événement de la carte : liste de (midi, vélocité).
    Silence (◯) -> []. Accord (séparateurs + = -) -> un note-on par membre.
    Sinon kandokoro_midi (gère part A/B après '/', préfixes イ/下/ロ,
    marqueurs de boucle collés). L'ornement (suffixe ' ⌝ ゙ u...) est détecté
    sur le sous-token de la part -> vélocité relevée."""
    tok = ev.get("token") or ""
    part = ev.get("part")
    if ev.get("nature") == "accord":
        # accord : un note-on par membre (séparateurs + = -)
        members = [(mm, mm) for mm in re.split(r"[+\-=]", _strip_loop_marks(tok)) if mm]
    else:
        members = [(tok, _sub_token(_strip_loop_marks(tok), part))]
    out = []
    for full, sub in members:
        r = k.kandokoro_midi(full, part, choshi, base)
        if r is None:
            continue
        midi, _string = r
        core = re.sub(r"^[イロ下]+", "", sub)   # préfixes retirés
        vel = VELOCITY_ORNAMENT if len(core) > 1 else VELOCITY   # suffixe d'ornement
        out.append((midi, vel))
    return out


def _track_chunk(events):
    """Chunk MTrk : events = liste de (tick, ordre, payload), ordre = tri à
    tick égal (0 méta, 1 note-off, 2 note-on — off avant on au même tick).
    La fin de piste (FF 2F 00) est ajoutée après le dernier événement."""
    data = bytearray()
    last = 0
    for tick, _order, payload in sorted(events, key=lambda e: (e[0], e[1])):
        data += _vlq(tick - last)
        data += payload
        last = tick
    data += _vlq(0) + b"\xff\x2f\x00"
    return b"MTrk" + len(data).to_bytes(4, "big") + bytes(data)


def build_midi_bytes(song, ppq=DEFAULT_PPQ, program=DEFAULT_PROGRAM,
                     channel=DEFAULT_CHANNEL, cols=None, page_dans=None,
                     speed=None):
    """Construit le fichier SMF (bytes) depuis la carte d'événements du KKML
    (layout tuto) : boucles expansées (expand_playback), hauteurs par
    kandokoro_midi avec @choshi/@base_note du KKML. Retourne (bytes, stats)."""
    events = k.build_events_map(song, cols=cols, page_dans=page_dans)
    controls = k.build_control_map(song, cols=cols, page_dans=page_dans)
    seq = k.expand_playback(events, controls)
    choshi = (song.meta.get("choshi", "") or DEFAULT_CHOSHI).strip() or DEFAULT_CHOSHI
    if choshi not in k.CHOSHI_OFFSETS:
        print(f"{TOOL}: WARNING: @choshi {choshi!r} non calibré pour les hauteurs, "
              f"offsets {DEFAULT_CHOSHI} appliqués", file=sys.stderr)
        choshi = DEFAULT_CHOSHI
    base = k.base_note_midi(song.meta)
    bpm = k.speed_bpm(song) if speed is None else speed
    by_n = {e["n"]: e for e in events}
    items = sorted(seq, key=lambda s: (float(s["t"]), s["n"]))
    offset = 0.0
    if items:
        tmin = min(float(s["t"]) for s in items)
        offset = -min(0.0, tmin)          # anacrose (t < 0) -> 1er onset à tick 0
        if offset > 0:
            print(f"{TOOL}: INFO: anacrose (t min = {tmin:g} temps), décalage de "
                  f"+{offset:g} temps : 1er onset à tick 0", file=sys.stderr)
    ons = []   # (tick, midi, dur_ticks, vélocité)
    for i, s in enumerate(items):
        ev = by_n.get(s["n"])
        if ev is None:
            continue
        notes = event_notes(ev, choshi, base)
        if not notes:
            continue                      # silence : pas de note, le temps passe
        t = float(s["t"]) + offset
        if i + 1 < len(items):
            dur_beats = float(items[i + 1]["t"]) - float(s["t"])
        else:
            dur_beats = LAST_NOTE_BEATS
        dur_beats = max(dur_beats, MIN_DUR_BEATS)
        tick = int(round(t * ppq))
        dur_ticks = max(1, int(round(dur_beats * ppq)))
        for midi, vel in notes:
            if not 0 <= midi <= 127:
                print(f"{TOOL}: WARNING: hauteur MIDI {midi} hors bornes "
                      f"(token {ev.get('token')!r}, n={ev['n']}), note ignorée",
                      file=sys.stderr)
                continue
            ons.append((tick, midi, dur_ticks, vel))
    uspq = int(round(60_000_000 / float(bpm)))     # µs par noire (1 beat)
    title = (song.meta.get("title", "") or "kunkunshi").strip() or "kunkunshi"
    tempo_events = [
        (0, 0, _meta(0x03, b"kkml2midi")),
        (0, 0, _meta(0x51, uspq.to_bytes(3, "big"))),               # tempo
        (0, 0, _meta(0x58, bytes([4, 2, 24, 8]))),                  # 4/4
    ]
    note_events = [
        (0, 0, _meta(0x03, title.encode("utf-8"))),
        (0, 0, bytes([0xC0 | channel, program])),                  # program change
    ]
    for tick, midi, dur_ticks, vel in ons:
        note_events.append((tick, 2, bytes([0x90 | channel, midi, vel])))   # note on
        note_events.append((tick + dur_ticks, 1, bytes([0x80 | channel, midi, 0])))  # note off
    header = (b"MThd" + (6).to_bytes(4, "big") + (1).to_bytes(2, "big")
              + (2).to_bytes(2, "big") + ppq.to_bytes(2, "big"))
    data = header + _track_chunk(tempo_events) + _track_chunk(note_events)
    stats = {"events": len(events), "sequence": len(seq), "notes": len(ons),
             "bpm": bpm, "ppq": ppq, "program": program, "channel": channel,
             "choshi": choshi, "base": base, "title": title, "offset": offset}
    return data, stats


def main():
    ap = argparse.ArgumentParser(
        description="KKML -> MIDI (SMF format 1) : carte d'événements kkml2svg "
                    "-> piste shamisen GM n°107 (valeur 0-based 106), boucles expansées")
    ap.add_argument("input", help="fichier .kkml ou '-' pour stdin")
    ap.add_argument("-o", "--output",
                    help="fichier .mid de sortie (défaut : <base>.mid ; stdout si entrée '-')")
    ap.add_argument("-c", "--cells-per-dan", dest="cols", type=int,
                    help="cellules par dan (carte tuto, comme kkml2svg)")
    ap.add_argument("-p", "--dans-per-page", "--page-dans", dest="page_dans", type=int,
                    help="plafond de dans par page (carte tuto, comme kkml2svg)")
    ap.add_argument("--ppq", type=int, default=DEFAULT_PPQ,
                    help=f"ticks par noire, 1..32767 (défaut {DEFAULT_PPQ})")
    ap.add_argument("--program", type=int, default=DEFAULT_PROGRAM,
                    help=f"program change 0-based, 0..127 (défaut {DEFAULT_PROGRAM} = GM {GM_SHAMISEN} Shamisen)")
    ap.add_argument("--channel", type=int, default=DEFAULT_CHANNEL,
                    help=f"canal MIDI 0..15 (défaut {DEFAULT_CHANNEL})")
    ap.add_argument("--speed", type=float, default=None,
                    help="tempo en BPM (surcharge @speed, défaut 104)")
    args = ap.parse_args()

    if args.input == "-":
        text = sys.stdin.read()
        to_stdout = args.output is None
        out_path = None
    else:
        with open(args.input, encoding="utf-8") as f:
            text = f.read()
        to_stdout = False
        out_path = args.output or (args.input.rsplit(".", 1)[0] + ".mid")

    ppq = args.ppq
    if not 1 <= ppq <= 32767:
        print(f"{TOOL}: WARNING: --ppq {ppq} invalide (1..32767 attendu), "
              f"défaut {DEFAULT_PPQ} appliqué", file=sys.stderr)
        ppq = DEFAULT_PPQ
    program = args.program
    if not 0 <= program <= 127:
        print(f"{TOOL}: WARNING: --program {program} invalide (0..127 attendu), "
              f"défaut {DEFAULT_PROGRAM} (GM {GM_SHAMISEN}) appliqué", file=sys.stderr)
        program = DEFAULT_PROGRAM
    channel = args.channel
    if not 0 <= channel <= 15:
        print(f"{TOOL}: WARNING: --channel {channel} invalide (0..15 attendu), "
              f"défaut {DEFAULT_CHANNEL} appliqué", file=sys.stderr)
        channel = DEFAULT_CHANNEL
    speed = args.speed
    if speed is not None and not speed > 0:
        print(f"{TOOL}: WARNING: --speed {speed} invalide (nombre positif attendu), "
              "@speed du KKML (défaut 104) utilisé", file=sys.stderr)
        speed = None

    song = k.parse_kkml(text)
    data, st = build_midi_bytes(song, ppq=ppq, program=program, channel=channel,
                                cols=args.cols, page_dans=args.page_dans, speed=speed)
    if st["sequence"] == 0:
        print(f"{TOOL}: WARNING: aucun événement dans la carte, fichier MIDI "
              "vide écrit (tempo seul)", file=sys.stderr)
    if to_stdout:
        sys.stdout.buffer.write(data)
        out_name = "<stdout>"
    else:
        with open(out_path, "wb") as f:
            f.write(data)
        out_name = out_path
    bpm = st["bpm"]
    print(f"{TOOL}: INFO: {st['events']} événements, séquence {st['sequence']} onsets, "
          f"{st['notes']} notes, {bpm:g} BPM, PPQ {st['ppq']}, GM {st['program'] + 1} "
          f"canal {st['channel']} ({st['choshi']}, base MIDI {st['base']}) -> {out_name}",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
