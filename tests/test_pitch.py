"""Tests hauteurs kandokoro -> note MIDI (B4 son sanshin, C1 MIDI).

- kandokoro_midi(token, part, choshi, base) : 14 positions de base, cordes
  (0=grave, 1=milieu, 2=aigu\u00eb), demi-tons relatifs \u00e0 la corde \u00e0 vide.
  \u00c9chelle calibr\u00e9e 2026-12-01 (do3 = 合 = note de base, C3 = MIDI 60) :
    grave  合=do3 乙=r\u00e93 老=mi3 (下老=fa3)
    milieu 四=fa3 上=sol3 中=la3 尻=sib3 (下尻=si3)
    aigu\u00eb  左=do4 五=r\u00e94 六=mi4 七=fa4 八=sol4 九=la4 十=si4
  offsets de cordes 本調子 = (0, 5, 12) ; pr\u00e9fixes \u30a4(+12) \u4e0b(+1, \u4e0b\u516b propre = la4)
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

GO, OTSU, RO = "\u5408", "\u4e59", "\u8001"                    # corde grave
SHI, JO, NAKA, SHAKU = "\u56db", "\u4e0a", "\u4e2d", "\u5c3a"  # milieu (shaku = U+5C3A)
KO, GO5, ROKU, SHICHI = "\u5de6", "\u4e94", "\u516d", "\u4e03"  # aigu\u00eb
HACHI, KYU, JU = "\u516b", "\u4e5d", "\u5341"
I, ROK, SHITA, SI = "\u30a4", "\u30ed", "\u4e0b", "\u25ef"

# --- table calibrée 2026-12-01 (本調子, base C3 = 60) ---
assert k.kandokoro_midi(GO) == (60, 0)       # do3
assert k.kandokoro_midi(OTSU) == (62, 0)     # ré3
assert k.kandokoro_midi(RO) == (64, 0)       # mi3
assert k.kandokoro_midi(SHI) == (65, 1)      # fa3
assert k.kandokoro_midi(JO) == (67, 1)       # sol3
assert k.kandokoro_midi(NAKA) == (69, 1)     # la3
assert k.kandokoro_midi(SHAKU) == (70, 1)    # sib3 (U+5C3A, 15,1 cm)
assert k.kandokoro_midi(KO) == (72, 2)       # do4
assert k.kandokoro_midi(GO5) == (74, 2)      # ré4
assert k.kandokoro_midi(ROKU) == (76, 2)     # mi4
assert k.kandokoro_midi(SHICHI) == (77, 2)   # fa4
assert k.kandokoro_midi(HACHI) == (79, 2)    # sol4
assert k.kandokoro_midi(KYU) == (81, 2)      # la4
assert k.kandokoro_midi(JU) == (83, 2)       # si4
# préfixes
assert k.kandokoro_midi(I + GO) == (72, 0)           # イ = +12
assert k.kandokoro_midi(SHITA + RO) == (65, 0)       # 下老 = fa3 = +1
assert k.kandokoro_midi(SHITA + SHAKU) == (71, 1)    # 下尻 = si3 = +1
assert k.kandokoro_midi(SHITA + HACHI) == (81, 2)    # 下八 : position propre 24,3 cm = la4 (=九)
assert k.kandokoro_midi(ROK + SHI) == (65, 1)        # ロ = même hauteur, autre corde
# silences et cases vides
assert k.kandokoro_midi(SI) is None
assert k.kandokoro_midi("-") is None
assert k.kandokoro_midi("\u30fc") is None
assert k.kandokoro_midi("") is None
# gobu / accord : part A/B après "/"
assert k.kandokoro_midi(GO5 + "/" + SHAKU, "A") == (74, 2)   # 五 = ré4
assert k.kandokoro_midi(GO5 + "/" + SHAKU, "B") == (70, 1)   # 尻 = sib3
assert k.kandokoro_midi("-/" + GO, "B") == (60, 0)           # straddle -/ : part B
# suffixes d'ornement ignorés
assert k.kandokoro_midi(GO5 + "^") == (74, 2)
assert k.kandokoro_midi(GO5 + "'") == (74, 2)
# base_note / chogen / shift d'accordage
assert k.base_note_midi({}) == 60                        # C3 = 60
assert k.base_note_midi({"base_note": "A2"}) == 57
assert k.base_note_midi({"base_note": "F#3"}) == 66
assert k.base_note_midi({"base_note": "Bb3"}) == 70
assert k.base_note_midi({"chogen": "7"}) == 62          # 55 + chogen
assert k.base_note_midi({"chogen": "abc"}) == 60        # invalide -> défaut
assert k.base_note_midi({"base_note": "C3", "chogen": "9"}) == 60   # base_note prioritaire
assert k.base_note_midi({"choshi": "\u4e00\u63da\u3052"}) == 58     # 合 - 2 demi-tons
assert k.base_note_midi({"choshi": "\u4e00\u4e8c\u63da\u3052"}) == 58
# choshi inconnu : offsets 本調子 (WARNING côté build_player_html)
assert k.kandokoro_midi(KO, None, "\u4e8c\u63da\u3052", 60) == (72, 2)

# --- player : "notes" embarquées + pluck Karplus-Strong dans le JS ---
with contextlib.redirect_stderr(io.StringIO()):
    song = k.parse_kkml("@title t\n::tab\n" + GO + " " + GO5 + "/" + SHAKU + " " + SI + "\n::\n")
    html = k.build_player_html(song)
data = json.loads(re.search(r"const DATA = (\{.*?\});\n", html, re.S).group(1))
assert data["notes"]["1"] == [60, 0], data["notes"]   # 合 = do3, corde grave
assert data["notes"]["2"] == [74, 2]      # gobu A = 五 = ré4, corde aiguë
assert data["notes"]["3"] == [70, 1]      # gobu B = 尻 U+5C3A = sib3, corde milieu
assert data["notes"]["4"] is None         # silence ◯
for needle in ("NOTES = DATA.notes", "function ksBuffer(", "function pluck(",
               "createBuffer", "playbackRate", "pluckAt(SEQ[pos - 1]);"):
    assert needle in html, needle

print("OK hauteurs kandokoro -> MIDI (échelle calibrée 2026-12-01, shaku U+5C3A) + "
      "notes embarquées + pluck Karplus-Strong")
