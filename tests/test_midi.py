# -*- coding: utf-8 -*-
"""Tests kkml2midi.py (C1) : KKML -> SMF format 1.

- _vlq : variable-length quantity SMF (roundtrip avec le parseur de test).
- build_midi_bytes : header MThd (format 1, 2 pistes, division PPQ), piste 0
  (nom, méta tempo 60e6/BPM, mesure 4/4), piste 1 (nom = titre, program change
  0xC0 106 = GM n°107 Shamisen canal 0, note-on/off). Hauteur par kandokoro_midi
  (@choshi/@base_note du KKML), boucles expansées (expand_playback), silences
  ignorées (le temps passe), accords = plusieurs note-on au même tick,
  ornements = vélocité 112, anacrose (t<0) décalée pour 1er onset à tick 0,
  durées = écart inter-onset (1 temps pour la dernière).
- CLI : -o, nom par défaut <base>.mid, stdin -> stdout, --ppq, --program,
  --channel, --speed, avertissements (ppq/programme/canal invalides, choshi
  inconnu, carte vide).

Usage :
    python3 tests/test_midi.py
"""
import contextlib
import io
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import kkml2svg as k
import kkml2midi as m

GO, SHI, KO, SHAKU = "合", "四", "工", "尺"          # 合=60, 四=65, 工=72, 尺=70 (本調子 C3)
REST = "◯"


# --------------------------------------------------------------------------- #
# Parseur SMF minimal (les fichiers produits n'utilisent pas le running status)
# --------------------------------------------------------------------------- #
def read_vlq(buf, i):
    v = 0
    while True:
        b = buf[i]
        i += 1
        v = (v << 7) | (b & 0x7F)
        if not (b & 0x80):
            return v, i


def parse_track(chunk):
    evs = []
    i = 0
    tick = 0
    while i < len(chunk):
        delta, i = read_vlq(chunk, i)
        tick += delta
        st = chunk[i]
        if st == 0xFF:
            mtype = chunk[i + 1]
            i += 2
            ln, i = read_vlq(chunk, i)
            evs.append((tick, "meta", mtype, chunk[i:i + ln]))
            i += ln
        elif st in (0xF0, 0xF7):
            ln, i = read_vlq(chunk, i + 1)
            evs.append((tick, "sysex", st, chunk[i:i + ln]))
            i += ln
        else:
            assert st & 0x80, f"running status inattendu à {i}"
            status = st
            i += 1
            hi = status & 0xF0
            n = 1 if hi in (0xC0, 0xD0) else 2
            evs.append((tick, "midi", status, chunk[i:i + n]))
            i += n
    return evs


def parse_smf(data):
    assert data[:4] == b"MThd", data[:4]
    hlen = int.from_bytes(data[4:8], "big")
    assert hlen == 6
    fmt, ntrks, div = struct.unpack(">HHH", data[8:14])
    pos = 8 + hlen
    tracks = []
    for _ in range(ntrks):
        assert data[pos:pos + 4] == b"MTrk", data[pos:pos + 4]
        tlen = int.from_bytes(data[pos + 4:pos + 8], "big")
        tracks.append(parse_track(data[pos + 8:pos + 8 + tlen]))
        pos += 8 + tlen
    assert pos == len(data), (pos, len(data))
    return fmt, ntrks, div, tracks


def notes_of(track):
    """Couples (tick_on, pitch, vélocité, tick_off) d'une piste, appariés par pitch."""
    ons, offs = {}, {}
    for tick, kind, status, payload in track:
        if kind != "midi":
            continue
        hi = status & 0xF0
        ch = status & 0x0F
        if hi == 0x90 and payload[1] > 0:
            ons.setdefault((payload[0], ch), []).append((tick, payload[1]))
        elif hi == 0x80 or (hi == 0x90 and payload[1] == 0):
            offs.setdefault((payload[0], ch), []).append(tick)
    out = []
    for key, lst in ons.items():
        for j, (tick, vel) in enumerate(sorted(lst)):
            out.append((tick, key[0], vel, sorted(offs.get(key, []))[j]))
    return sorted(out)


def build(text, **kw):
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        song = k.parse_kkml(text)
        data, st = m.build_midi_bytes(song, **kw)
    return parse_smf(data), st, err.getvalue()


# --------------------------------------------------------------------------- #
# 1. VLQ
# --------------------------------------------------------------------------- #
assert m._vlq(0) == b"\x00"
assert m._vlq(127) == b"\x7f"
assert m._vlq(128) == b"\x81\x00"
assert m._vlq(480) == b"\x83\x60"
assert m._vlq(0x0FFFFFFF) == b"\xff\xff\xff\x7f"
for v in [0, 1, 127, 128, 255, 480, 8192, 960 * 64, 0x0FFFFFFF]:
    enc = m._vlq(v)
    dec, i = read_vlq(enc, 0)
    assert dec == v and i == len(enc), (v, enc)
print("OK 1 VLQ")

# 2. Chanson synthétique : header, tempo, programme, notes, durées, silence
(text2 := "@title Test MIDI\n@speed 120\n::tab\n合 四 工 ◯\n::\n")
(fmt, ntrks, div, tracks), st, _ = build(text2)
assert (fmt, ntrks, div) == (1, 2, 480), (fmt, ntrks, div)
# piste 0 : nom + tempo (60e6/120 = 500000 = 0x07A120) + 4/4
meta0 = [(t, mt, p) for t, kind, mt, p in tracks[0] if kind == "meta"]
assert (0, 0x03, b"kkml2midi") in meta0
assert (0, 0x51, (500000).to_bytes(3, "big")) in meta0
assert (0, 0x58, bytes([4, 2, 24, 8])) in meta0      # 4/4
assert tracks[0][-1][1:] == ("meta", 0x2F, b"")       # fin de piste
# piste 1 : nom = titre, program change C0 106, puis notes
midi1 = [(t, s, p) for t, kind, s, p in tracks[1] if kind == "midi"]
meta1 = [(t, mt, p) for t, kind, mt, p in tracks[1] if kind == "meta"]
assert (0, 0x03, "Test MIDI".encode()) in meta1
assert (0, 0xC0, bytes([106])) in midi1               # GM n°107 Shamisen (0-based 106)
ns = notes_of(tracks[1])
# 合 t=0, 四 t=1, 工 t=2 (durée jusqu'à l'onset du silence ◯ t=3), ◯ = silence
assert [(t, p, v) for t, p, v, _ in ns] == [(0, 60, 100), (480, 65, 100), (960, 72, 100)], ns
assert [t_off for *_, t_off in ns] == [480, 960, 1440], ns     # durées inter-onset (1 temps)
assert st["notes"] == 3 and st["events"] == 4 and st["bpm"] == 120
print("OK 2 header/tempo/programme/notes/durées/silence")

# 3. Gobu 合/尺 : A à t, B à t+0,5 ; accord 合+四 : 2 note-on au même tick ; ornement 尺' : vélocité 112
(fmt, ntrks, div, tracks), st, _ = build("@title t\n::tab\n合/尺 合+四 尺'\n::\n")
ns = notes_of(tracks[1])
assert [(t, p, v) for t, p, v, _ in ns] == [
    (0, 60, 100), (240, 70, 100),      # gobu A/B (B à t+0,5 = 240 ticks)
    (480, 60, 100), (480, 65, 100),    # accord : 2 note-on au même tick
    (960, 70, 112),                    # 尺' : ornement -> vélocité 112
], ns
# durées inter-onset : A du gobu = 0,5 temps (off 240), B = 0,5 (off 480),
# accord (2 membres) = 1 temps (off 960 x2), 尺' dernière = 1 temps (off 1440)
assert [t_off for *_, t_off in ns] == [240, 480, 960, 960, 1440], ns
print("OK 3 gobu/accord/ornement")

# 4. Boucle instrumentale |: :| expansée 2 fois (passes par défaut)
(fmt, ntrks, div, tracks), st, _ = build("@title t\n::tab\n|:合 四:|\n::\n")
ns = notes_of(tracks[1])
assert [(t, p) for t, p, _, _ in ns] == [(0, 60), (480, 65), (960, 60), (1440, 65)], ns
assert st["sequence"] == 4
print("OK 4 boucle |: :| x2")

# 5. Anacrose : straddle de tête '/合' -> t=-0,5, décalage +0,5, 1er onset à tick 0
(fmt, ntrks, div, tracks), st, err = build("@title t\n::tab\n/合 四\n::\n")
ns = notes_of(tracks[1])
assert [(t, p) for t, p, _, _ in ns] == [(0, 60), (240, 65)], ns  # 合 t=-0,5+0,5 -> tick 0, 四 t=0+0,5 -> 240
assert st["offset"] == 0.5 and "anacrose" in err
print("OK 5 anacrose décalée (1er onset à tick 0)")

# 6. @choshi + @base_note embarqués : 二揚げ (offsets 0/+7/+12), base A2 = 57
(fmt, ntrks, div, tracks), st, err = build(
    "@title t\n@choshi 二揚げ\n@base_note A2\n::tab\n合 四 工\n::\n")
ns = notes_of(tracks[1])
assert [(t, p) for t, p, _, _ in ns] == [(0, 57), (480, 64), (960, 69)], ns  # 57+0, 57+7, 57+12+0... 工= corde aiguë +12 -> 57+12+0=69? non: 工 semi=0 -> 69
assert st["choshi"] == "二揚げ" and st["base"] == 57
print("OK 6 @choshi 二揚げ + @base_note A2")

# 7. @choshi inconnu : WARNING + offsets 本調子
(_, _, _, tracks), st, err = build("@title t\n@choshi 四下げ\n::tab\n合\n::\n")
assert "WARNING" in err and "本調子" in err
assert notes_of(tracks[1])[0][1] == 60
print("OK 7 choshi inconnu -> WARNING + 本調子")

# 8. --ppq / --program / --channel / --speed via build_midi_bytes
(fmt, ntrks, div, tracks), st, _ = build("@title t\n::tab\n合 四\n::\n", ppq=240, program=40, channel=3, speed=60)
assert div == 240
midi1 = [(t, s, p) for t, kind, s, p in tracks[1] if kind == "midi"]
assert (0, 0xC3, bytes([40])) in midi1                    # program change canal 3
ns = notes_of(tracks[1])
assert [(t, p) for t, p, _, _ in ns] == [(0, 60), (240, 65)], ns
meta0 = [(t, mt, p) for t, kind, mt, p in tracks[0] if kind == "meta"]
assert (0, 0x51, (1000000).to_bytes(3, "big")) in meta0    # 60 BPM = 1 000 000 µs
print("OK 8 ppq/program/canal/speed")

# 9. Échantillon réel かぎやで風節 : nb de notes = événements non-silence de la séquence
sample = ROOT / "samples" / "kkml" / "かぎやで風節.kkml"
song = k.parse_kkml(sample.read_text(encoding="utf-8"))
events = k.build_events_map(song)
controls = k.build_control_map(song)
seq = k.expand_playback(events, controls)
by_n = {e["n"]: e for e in events}
expected = sum(len(m.event_notes(by_n[s["n"]], "本調子", 60)) for s in seq)
(fmt, ntrks, div, tracks), st, _ = build(sample.read_text(encoding="utf-8"))
ns = notes_of(tracks[1])
assert len(ns) == expected == st["notes"], (len(ns), expected, st)
assert ns[0][0] == 0 and ns[0][1] == 72                     # 1er événement |:工 -> 工 = 72
meta0 = [(t, mt, p) for t, kind, mt, p in tracks[0] if kind == "meta"]
assert (0, 0x51, int(round(60_000_000 / 104)).to_bytes(3, "big")) in meta0   # défaut 104 BPM
print(f"OK 9 échantillon かぎやで風節 : {st['events']} ev, {st['sequence']} onsets, {len(ns)} notes")

# 10. CLI : -o, nom par défaut <base>.mid, stdin->stdout, options invalides
with tempfile.TemporaryDirectory() as td:
    src = Path(td) / "morceau.kkml"
    src.write_text("@title Morceau\n@speed 120\n::tab\n合 四\n::\n", encoding="utf-8")
    r = subprocess.run([sys.executable, "kkml2midi.py", str(src), "-o", str(Path(td) / "out.mid")],
                       capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    assert "kkml2midi: INFO:" in r.stderr and "2 notes" in r.stderr and "120 BPM" in r.stderr
    data = (Path(td) / "out.mid").read_bytes()
    fmt, ntrks, div, tracks = parse_smf(data)
    assert len(notes_of(tracks[1])) == 2
    # nom par défaut <base>.mid (cwd = td)
    r = subprocess.run([sys.executable, str(ROOT / "kkml2midi.py"), "morceau.kkml"],
                       capture_output=True, text=True, cwd=td)
    assert r.returncode == 0, r.stderr
    assert (Path(td) / "morceau.mid").exists()
    fmt, ntrks, div, tracks = parse_smf((Path(td) / "morceau.mid").read_bytes())
    assert div == 480 and len(notes_of(tracks[1])) == 2
    # stdin -> stdout (binaire)
    r = subprocess.run([sys.executable, "kkml2midi.py", "-"], input=src.read_bytes(),
                       capture_output=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    assert r.stdout[:4] == b"MThd"
    parse_smf(r.stdout)
    # options invalides -> WARNING + défauts, exit 0
    r = subprocess.run([sys.executable, "kkml2midi.py", str(src), "-o", str(Path(td) / "o2.mid"),
                        "--ppq", "0", "--program", "200", "--channel", "16", "--speed", "-3"],
                       capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    assert r.stderr.count("kkml2midi: WARNING:") == 4, r.stderr
    fmt, ntrks, div, tracks = parse_smf((Path(td) / "o2.mid").read_bytes())
    assert div == 480
    midi1 = [(t, s, p) for t, kind, s, p in tracks[1] if kind == "midi"]
    assert (0, 0xC0, bytes([106])) in midi1
    # carte vide -> WARNING + fichier valide (tempo seul), exit 0
    empty = Path(td) / "vide.kkml"
    empty.write_text("@title Vide\n::tab\n::\n", encoding="utf-8")
    r = subprocess.run([sys.executable, "kkml2midi.py", str(empty), "-o", str(Path(td) / "vide.mid")],
                       capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    assert "aucun événement" in r.stderr
    fmt, ntrks, div, tracks = parse_smf((Path(td) / "vide.mid").read_bytes())
    assert notes_of(tracks[1]) == []
print("OK 10 CLI (-o, <base>.mid, stdin->stdout, options invalides, carte vide)")

print("\nTous les tests test_midi passent.")
