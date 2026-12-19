"""Tests hauteurs kandokoro -> note MIDI (B4 son sanshin, C1 MIDI).

- kandokoro_midi(token, part, choshi, base) : 14 positions de base, cordes
  (0=grave, 1=milieu, 2=aigu\u00eb), demi-tons relatifs \u00e0 la corde \u00e0 vide.
  \u00c9chelle calibr\u00e9e 2026-12-01 (do3 = \u5408 = note de base, C3 = MIDI 60) :
    grave  \u5408=do3 \u4e59=r\u00e93 \u8001=mi3 (\u4e0b\u8001=fa3)
    milieu \u56db=fa3 \u4e0a=sol3 \u4e2d=la3 \u5c3a=sib3 (\u4e0b\u5c3a=si3)   <- shaku = \u5c3a U+5C3A (\u5c3b banni)
    aigu\u00eb  \u5de5=do4 \u4e94=r\u00e94 \u516d=mi4 \u4e03=fa4 \u516b=sol4 \u4e5d=la4 \u5341=si4  <- k\u014d = \u5de5 U+5DE5 (\u5de6 banni)
  offsets de cordes 本調子 = (0, 5, 12) ; pr\u00e9fixes \u30a4(+12) \u4e0b(+1, \u4e0b\u516b propre = la4)
  \u30ed(m\u00eame hauteur) ; marqueurs de boucle |: :| (: :) coll\u00e9s au token ignor\u00e9s ;
  part A/B apr\u00e8s "/" ; silences -> None.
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
SHI, JO, NAKA, SHAKU = "\u56db", "\u4e0a", "\u4e2d", "\u5c3a"  # milieu (shaku = U+5C3A = 尺)
KO, GO5, ROKU, SHICHI = "\u5de5", "\u4e94", "\u516d", "\u4e03"  # aiguë (kō = U+5DE5 = 工)
HACHI, KYU, JU = "\u516b", "\u4e5d", "\u5341"
I, ROK, SHITA, SI = "\u30a4", "\u30ed", "\u4e0b", "\u25ef"

# --- table calibrée 2026-12-01 (本調子, base C3 = 60) ---
assert k.kandokoro_midi(GO) == (60, 0)       # do3
assert k.kandokoro_midi(OTSU) == (62, 0)     # ré3
assert k.kandokoro_midi(RO) == (64, 0)       # mi3
assert k.kandokoro_midi(SHI) == (65, 1)      # fa3
assert k.kandokoro_midi(JO) == (67, 1)       # sol3
assert k.kandokoro_midi(NAKA) == (69, 1)     # la3
assert k.kandokoro_midi(SHAKU) == (70, 1)    # sib3 (U+5C3A)
assert k.kandokoro_midi(KO) == (72, 2)       # do4 (U+5DE5)
assert k.kandokoro_midi(GO5) == (74, 2)      # ré4
assert k.kandokoro_midi(ROKU) == (76, 2)     # mi4
assert k.kandokoro_midi(SHICHI) == (77, 2)   # fa4
assert k.kandokoro_midi(HACHI) == (79, 2)    # sol4
assert k.kandokoro_midi(KYU) == (81, 2)      # la4
assert k.kandokoro_midi(JU) == (83, 2)       # si4
# préfixes
assert k.kandokoro_midi(I + GO) == (72, 0)           # イ = +12
assert k.kandokoro_midi(SHITA + RO) == (65, 0)       # 下老 = fa3 = +1
assert k.kandokoro_midi(SHITA + SHAKU) == (71, 1)    # 下尺 = si3 = +1
assert k.kandokoro_midi(SHITA + HACHI) == (81, 2)    # 下八 : position propre 24,3 cm = la4 (=九)
assert k.kandokoro_midi(ROK + SHI) == (65, 1)        # ロ = même hauteur, autre corde
# marqueurs de boucle collés au token : ignorés
assert k.kandokoro_midi("|:" + KO) == (72, 2)
assert k.kandokoro_midi(GO + "/" + SHAKU + ":|", "A") == (60, 0)
assert k.kandokoro_midi(GO + "/" + SHAKU + ":|", "B") == (70, 1)
# silences et cases vides
assert k.kandokoro_midi(SI) is None
assert k.kandokoro_midi("-") is None
assert k.kandokoro_midi("\u30fc") is None
assert k.kandokoro_midi("") is None
# gobu / accord : part A/B après "/"
assert k.kandokoro_midi(GO5 + "/" + SHAKU, "A") == (74, 2)
assert k.kandokoro_midi(GO5 + "/" + SHAKU, "B") == (70, 1)
assert k.kandokoro_midi("-/" + GO, "B") == (60, 0)   # straddle -/ : part B
# suffixes d'ornement ignorés
assert k.kandokoro_midi(GO5 + "^") == (74, 2)
assert k.kandokoro_midi(GO5 + "'") == (74, 2)
# plus d'alias de saisie : 左 (U+5DE6) reste tel quel et n'est pas reconnu
with contextlib.redirect_stderr(io.StringIO()):
    ev_alias = k.build_events_map(k.parse_kkml("@title t\n::tab\n\u5de6\n::\n"))
assert ev_alias[0]["token"] == "\u5de6", ev_alias[0]["token"]   # pas de normalisation
assert k.kandokoro_midi("\u5de6") is None
# base_note / chogen / shift d'accordage
assert k.base_note_midi({}) == 60
assert k.base_note_midi({"base_note": "A2"}) == 57
assert k.base_note_midi({"base_note": "F#3"}) == 66
assert k.base_note_midi({"base_note": "Bb3"}) == 70
assert k.base_note_midi({"chogen": "7"}) == 62
assert k.base_note_midi({"chogen": "abc"}) == 60
assert k.base_note_midi({"base_note": "C3", "chogen": "9"}) == 64   # C2 : @chogen maître (conflit -> chogen gagne, WARNING)
assert k.kandokoro_midi(KO, None, "\u4e8c\u63da\u3052", 60) == (72, 2)   # choshi inconnu -> offsets 本調子
# accordages calibrés 2026-12-01 (règle : « N » = corde N, 揚げ = +2, 下げ = −2)
assert k.base_note_midi({"choshi": "\u4e00\u63da\u3052"}) == 60   # plus de shift : offsets dans CHOSHI_OFFSETS
assert k.kandokoro_midi(SHI, None, "\u672c\u8abf\u5b50", 60) == (65, 1)   # 本調子 : milieu fa3
assert k.kandokoro_midi(SHI, None, "\u4e8c\u63da\u3052", 60) == (67, 1)   # 二揚げ : milieu +2 (sol3)
assert k.kandokoro_midi(KO,  None, "\u4e09\u4e0b\u3052", 60) == (70, 2)   # 三下げ : aiguë −2 (sib3)
assert k.kandokoro_midi(GO,  None, "\u4e00\u63da\u3052", 60) == (62, 0)   # 一揚げ : grave +2
assert k.kandokoro_midi(GO,  None, "\u4e00\u4e8c\u63da\u3052", 60) == (62, 0)   # 一二揚げ : grave +2
assert k.kandokoro_midi(SHI, None, "\u4e00\u4e8c\u63da\u3052", 60) == (67, 1)   # 一二揚げ : milieu +2
assert k.kandokoro_midi(KO,  None, "\u4e8c\u63da\u3052", 60) == (72, 2)   # 二揚げ : aiguë inchangée

# --- player : "notes" embarquées + pluck Karplus-Strong dans le JS ---
with contextlib.redirect_stderr(io.StringIO()):
    song = k.parse_kkml("@title t\n::tab\n" + GO + " " + GO5 + "/" + SHAKU + " " + SI + "\n::\n")
    html = k.build_player_html(song)
data = json.loads(re.search(r"const DATA = (\{.*?\});\n", html, re.S).group(1))
assert data["notes"]["1"] == [60, 0, ""], data["notes"]   # B10 : 3e champ = suffixe d’ornement
assert data["notes"]["2"] == [74, 2, ""]
assert data["notes"]["3"] == [70, 1, ""]
assert data["notes"]["4"] is None
# le player récupère l'accordage du KKML (défaut 本調子) et l'affiche dans le HUD
assert data["choshi"] == "\u672c\u8abf\u5b50" and data["base"] == 60, (data["choshi"], data["base"])
for needle in ("CHOSHI = DATA.choshi", "BASEN = DATA.base", "function noteName("):   # accordage du KKML embarqué (affiché via #tune/chougen)
    assert needle in html, needle
with contextlib.redirect_stderr(io.StringIO()):
    song_n = k.parse_kkml("@title t\n@choshi \u4e8c\u63da\u3052\n@base_note C3\n::tab\n\u56db\n::\n")
    html_n = k.build_player_html(song_n)
data_n = json.loads(re.search(r"const DATA = (\{.*?\});\n", html_n, re.S).group(1))
assert data_n["choshi"] == "\u4e8c\u63da\u3052" and data_n["base"] == 60
assert data_n["notes"]["1"] == [67, 1, ""], data_n["notes"]   # 二揚げ : 四 = milieu +2 = sol3 = 67
# base_note récupérée elle aussi : @base_note A2 -> base 57, notes décalées de -3
with contextlib.redirect_stderr(io.StringIO()):
    song_b = k.parse_kkml("@title t\n@base_note A2\n::tab\n\u5408\n::\n")
    html_b = k.build_player_html(song_b)
data_b = json.loads(re.search(r"const DATA = (\{.*?\});\n", html_b, re.S).group(1))
assert data_b["base"] == 57 and data_b["notes"]["1"] == [57, 0, ""], (data_b["base"], data_b["notes"])
# idem via @chogen (55 + chogen) si pas de @base_note
with contextlib.redirect_stderr(io.StringIO()):
    song_c = k.parse_kkml("@title t\n@chogen 9\n::tab\n\u5408\n::\n")
    data_c = json.loads(re.search(r"const DATA = (\{.*?\});\n", k.build_player_html(song_c), re.S).group(1))
assert data_c["base"] == 64 and data_c["notes"]["1"] == [64, 0, ""], (data_c["base"], data_c["notes"])
for needle in ("NOTES = DATA.notes", "function ksBuffer(", "function pluck(",
               "createBuffer", "playbackRate", "pluckAt(SEQ[i]);"):   # tick : note courante (onsets manqués sautés)
    assert needle in html, needle

# --- sample réel : AUCUN événement note/repo ignoré (bug 工 et marqueurs |: collés) ---
with contextlib.redirect_stderr(io.StringIO()):
    song2 = k.parse_kkml((ROOT / "samples/kkml" / "かぎやで風節.kkml").read_text(encoding="utf-8"))
    ev2 = k.build_events_map(song2)
    html2 = k.build_player_html(song2)
data2 = json.loads(re.search(r"const DATA = (\{.*?\});\n", html2, re.S).group(1))
played = 0
for e in ev2:
    r = k.kandokoro_midi(e["token"], e.get("part"), "\u672c\u8abf\u5b50", 60)
    exp = [r[0], r[1]] if r else None
    nv = data2["notes"][str(e["n"])]
    assert (nv[:2] if nv else None) == exp, (e, exp, nv)   # wiring player == kandokoro_midi ([:2] : 3e champ = orn B10)
    if exp is not None:
        played += 1
    sub = e["token"].replace("|:", "").replace(":|", "").replace("(:", "").replace(":)", "")
    if "/" in sub:
        sides = sub.split("/")
        sub = sides[0] if e.get("part") == "A" else (sides[1] if len(sides) > 1 else "")
    if sub.startswith("\u5de5"):                              # 工 (ex. n=1 "|:工") : toujours joué, corde aiguë
        assert exp == [72, 2], (e, exp)
assert played > 200, played                                   # la grande majorité des événements sonne

print("OK hauteurs kandokoro -> MIDI (échelle calibrée 2026-12-01, shaku U+5C3A, kō U+5DE5, "
      "marqueurs |: :| ignorés) + notes embarquées + pluck + sample sans trou")

# ---------------------------------------------------------------------------
# C2 (2026-12-01) : recoupement avec main.js V2.55 + audio.js Portama (fournis
# par l'utilisateur ; fixture tests/fixtures/portama/puaAudioMap.json) :
# puaAudioMap, 5 codes choshi, règle générale des accordages, chogen maître.
# ---------------------------------------------------------------------------
import portama2kkml as p2

fix = json.loads((ROOT / "tests/fixtures/portama/puaAudioMap.json").read_text(encoding="utf-8"))

# 1. choshi_offsets : table calibrée + règle générale « N揚げ/下げ »
assert k.choshi_offsets("本調子") == (0, 5, 12) and k.choshi_offsets("") == (0, 5, 12)
for name, off in k.CHOSHI_OFFSETS.items():
    assert k.choshi_offsets(name) == off
# codes Portama (main.js choshiOptions) -> kanji -> offsets identiques à la table
assert p2.CHOSHI_MAP == {"hon": "本調子", "niage": "二揚げ", "sansage": "三下げ",
                         "ichiage": "一揚げ", "ichiniage": "一二揚げ"}
for code, mm in fix["choshiCodes"].items():
    assert k.choshi_offsets(p2.CHOSHI_MAP[code]) == (mm["C"], 5 + mm["B"], 12 + mm["A"]), code
# règle générale (combinaisons hors spec : probabilité infinitésimale mais gérées)
assert k.choshi_offsets("一下げ") == (-2, 5, 12)      # 一下げ (一下げ)
assert k.choshi_offsets("三揚げ") == (0, 5, 14)       # 三揚げ
assert k.choshi_offsets("一三揚げ") == (2, 5, 14)  # 一三揚げ
assert k.choshi_offsets("二三下げ") == (0, 3, 10)  # 二三下げ
assert k.choshi_offsets("12揚げ") == (2, 7, 12)          # chiffres arabes acceptés
assert k.choshi_offsets("四揚げ") is None             # hors spec -> None (WARNING appelant)
assert k.kandokoro_midi(GO, None, "一下げ") == (58, 0)

# 2. recoupement puaAudioMap (main.js) vs table calibrée : pitch absolue en demi-tons
#    au-dessus de 合 (60) ; corde selon gen (C/B/A) ; offsets de corde 0/+5/+12 ;
#    ouvert par corde = C01/B01/A03
STR = {"C": 0, "B": 5, "A": 12}
OPEN = {"C": 1, "B": 1, "A": 3}     # scaleNum de l'ouvert
# divergences connues de Portama (échelle diatonique des samples : pas de position
# en 6/10, le degré suivant 尺(5) est 7) vs notre règle (下=+1, ロ=identique, イ=+12 ;
# calibration utilisateur : 下尺 = si3 = 71) : les 3 composites en 尺 sont joués +1
PUA_DIFF = {0xE006: 1, 0xE014: 1, 0xE026: 1}     # ロ尺, 下尺, イ尺 : +1 chez Portama
for key, sample in fix["puaAudioMap"].items():
    cp = int(key[2:], 16)
    if cp == 0xE030:
        continue                                  # silence '000'
    gen, nn = sample[0], int(sample[1:3])
    abs_p = STR[gen] + (nn - 5) - (OPEN[gen] - 5)   # demi-tons au-dessus de 合
    tok = p2.PUA_TO_KANJI[cp]
    abs_k = k.kandokoro_midi(tok)[0] - 60
    assert abs_p - abs_k == PUA_DIFF.get(cp, 0), (key, tok, abs_p, abs_k)

# 3. chogen MAÎTRE (main.js : seul champ, maleBaseNote = 48 + (chogen-5)) ; base_note
#    esclave ; formule validée 2026-12-01 : midi = 55 + chogen, chogen 5 <=> C3 = 60
assert k.base_note_midi({}) == 60
assert k.base_note_midi({"chogen": "9"}) == 64
assert k.base_note_midi({"base_note": "A2"}) == 57
k._WARNED_MISC.clear()   # _warn_once dédoublonne : on veut les WARNING de cette section
err = io.StringIO()
with contextlib.redirect_stderr(err):
    assert k.base_note_midi({"base_note": "C3", "chogen": "5"}) == 60    # cohérents : pas d'alerte
    assert "WARNING" not in err.getvalue()
    assert k.base_note_midi({"base_note": "C3", "chogen": "9"}) == 64    # conflit : @chogen gagne
    assert "WARNING" in err.getvalue() and "@chogen" in err.getvalue()
    assert k.base_note_midi({"chogen": "abc"}) == 60                    # invalide -> défaut + WARNING
    assert "WARNING" in err.getvalue()
assert k.base_note_name(60) == "C3" and k.base_note_name(57) == "A2"
assert k.chogen_of_base(60) == 5 and k.chogen_of_base(57) == 2
# export Portama : @chogen déduit de @base_note si absent (base_note esclave)
assert p2.portama_fields_from_meta({"base_note": "A2"})["chogen"] == "2"
assert p2.portama_fields_from_meta({"chogen": "7"})["chogen"] == "7"
assert p2.portama_fields_from_meta({"base_note": "C3", "chogen": "9"})["chogen"] == "9"

# 4. player : accordage spec/règle -> OK ; inconnu -> WARNING + 本調子
err = io.StringIO()
with contextlib.redirect_stderr(err):
    song = k.parse_kkml("@title t\n@choshi 一下げ\n::tab\n合 四\n::\n")
    html = k.build_player_html(song)
assert "WARNING" not in err.getvalue(), err.getvalue()
data = json.loads(re.search(r"const DATA = (\{.*?\});\n", html, re.S).group(1))
assert data["notes"]["1"] == [58, 0, ""] and data["notes"]["2"] == [65, 1, ""]
err = io.StringIO()
with contextlib.redirect_stderr(err):
    song = k.parse_kkml("@title t\n@choshi 四揚げ\n::tab\n合\n::\n")
    html = k.build_player_html(song)
assert "WARNING" in err.getvalue() and "本調子" in err.getvalue()

print("OK C2 : recoupement puaAudioMap (main.js/audio.js), codes choshi, règle générale, chogen maître")
