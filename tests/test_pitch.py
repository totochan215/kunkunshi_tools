"""Tests hauteurs kandokoro -> note MIDI (B4 son sanshin, C1 MIDI).

- kandokoro_midi(token, part, choshi, base) : 14 positions de base, cordes
  (0=grave, 1=milieu, 2=aigu\u00eb) et demi-tons d\u00e9duits des distances documente\u0301es
  dans docs/notation.md (koma \u00e0 60 cm) ; pr\u00e9fixes \u30a4(+12) \u4e0b(+1, \u4e0b\u516b propre +9)
  \u30ed(m\u00eame hauteur) ; part A/B apr\u00e8s "/" ; silences -> None.
  NB : le kandokoro shaku s'\u00e9crit \u5c3a U+5C3A (jamais U+5C3B, normalis\u00e9 au parsing).
- base_note_midi(meta) : @base_note (d\u00e9faut C3 = 60, convention Yamaha),
  sinon @chogen (55 + chogen), shift -2 pour \u4e00\u63da\u3052/\u4e00\u4e8c\u63da\u3052.
- player : champ "notes" {n: [midi, corde] | null} embarqu\u00e9 + pluck Karplus-Strong.

Usage :
    python3 tests/test_pitch.py
"""
import contextlib
import io
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import kkml2svg as k

GO, OTSU, RO = "\u5408", "\u4e59", "\u8001"          # corde grave
SHI, JO, NAKA, SHAKU = "\u56db", "\u4e0a", "\u4e2d", "\u5c3a"  # corde milieu (shaku = U+5C3A)
KO, GO5, ROKU, SHICHI = "\u5de6", "\u4e94", "\u516d", "\u4e03"  # corde aigu\u00eb
HACHI, KYU, JU = "\u516b", "\u4e5d", "\u5341"
I, ROK, SHITA, SI = "\u30a4", "\u30ed", "\u4e0b", "\u25ef"

# --- table de base (本調子 = 工工四, base C3 = 60) ---
assert k.kandokoro_midi(GO) == (60, 0)       # corde grave \u00e0 vide = note de base
assert k.kandokoro_midi(OTSU) == (62, 0)
assert k.kandokoro_midi(RO) == (64, 0)
assert k.kandokoro_midi(SHI) == (60, 1)      # corde milieu
assert k.kandokoro_midi(JO) == (62, 1)
assert k.kandokoro_midi(NAKA) == (64, 1)
assert k.kandokoro_midi(SHAKU) == (65, 1)    # U+5C3A shaku, 15,1 cm = +5
assert k.kandokoro_midi(KO) == (65, 2)       # corde aigu\u00eb = 四 = +5 (工工四)
assert k.kandokoro_midi(GO5) == (67, 2)
assert k.kandokoro_midi(ROKU) == (69, 2)
assert k.kandokoro_midi(SHICHI) == (70, 2)
assert k.kandokoro_midi(HACHI) == (72, 2)
assert k.kandokoro_midi(KYU) == (74, 2)
assert k.kandokoro_midi(JU) == (75, 2)
# pr\u00e9fixes
assert k.kandokoro_midi(I + GO) == (72, 0)           # +12
assert k.kandokoro_midi(SHITA + RO) == (65, 0)       # +1
assert k.kandokoro_midi(SHITA + HACHI) == (74, 2)    # 下八 : position propre 24,3 cm = +9 (pas 八+1)
assert k.kandokoro_midi(ROK + SHI) == (60, 1)        # m\u00eame hauteur, autre corde
# silences et cases vides
assert k.kandokoro_midi(SI) is None
assert k.kandokoro_midi("-") is None
assert k.kandokoro_midi("\u30fc") is None
assert k.kandokoro_midi("") is None
# gobu / accord : part A/B apr\u00e8s "/"
assert k.kandokoro_midi(GO5 + "/" + SHAKU, "A") == (67, 2)
assert k.kandokoro_midi(GO5 + "/" + SHAKU, "B") == (65, 1)
assert k.kandokoro_midi("-/" + GO, "B") == (60, 0)   # straddle -/ : part B
# suffixes d'ornement ignor\u00e9s
assert k.kandokoro_midi(GO5 + "^") == (67, 2)
assert k.kandokoro_midi(GO5 + "'") == (67, 2)
# base_note / chogen / shift d'accordage
assert k.base_note_midi({}) == 60                        # C3 = 60
assert k.base_note_midi({"base_note": "A2"}) == 57
assert k.base_note_midi({"base_note": "F#3"}) == 66
assert k.base_note_midi({"base_note": "Bb3"}) == 70
assert k.base_note_midi({"chogen": "7"}) == 62          # 55 + chogen
assert k.base_note_midi({"chogen": "abc"}) == 60        # invalide -> d\u00e9faut
assert k.base_note_midi({"base_note": "C3", "chogen": "9"}) == 60   # base_note prioritaire
assert k.base_note_midi({"choshi": "\u4e00\u63da\u3052"}) == 58     # 合 - 2 demi-tons
assert k.base_note_midi({"choshi": "\u4e00\u4e8c\u63da\u3052"}) == 58
# choshi inconnu : offsets 本調子 (WARNING c\u00f4t\u00e9 build_player_html)
assert k.kandokoro_midi(KO, None, "\u4e8c\u63da\u3052", 60) == (65, 2)

# --- player : "notes" embarqu\u00e9es + pluck Karplus-Strong dans le JS ---
with contextlib.redirect_stderr(io.StringIO()):
    song = k.parse_kkml("@title t\n::tab\n" + GO + " " + GO5 + "/" + SHAKU + " " + SI + "\n::\n")
    html = k.build_player_html(song)
data = json.loads(re.search(r"const DATA = (\{.*?\});\n", html, re.S).group(1))
assert data["notes"]["1"] == [60, 0], data["notes"]
assert data["notes"]["2"] == [67, 2]      # gobu A = 五 (corde aigu\u00eb)
assert data["notes"]["3"] == [65, 1]      # gobu B = 尻 U+5C3A (corde milieu)
assert data["notes"]["4"] is None         # silence ◯
for needle in ("NOTES = DATA.notes", "function ksBuffer(", "function pluck(",
               "createBuffer", "playbackRate", "pluckAt(SEQ[pos - 1]);"):
    assert needle in html, needle

print("OK hauteurs kandokoro -> MIDI (B4/C1) : table 本調子 (shaku U+5C3A), pr\u00e9fixes, "
      "gobu A/B, silences, base_note/chogen, notes embarqu\u00e9es + pluck Karplus-Strong")
