# -*- coding: utf-8 -*-
"""Tests --samples DIR (B4) : banque de sons MP3 Portama embarquée dans le player.

- load_samples_dir(DIR) : lit C05.mp3/B05.mp3/A05.mp3 (échantillons sanshin Portama
  /editor/MP3/CFC, cordes grave/milieu/aiguë) -> {"C"|"B"|"A": base64} ; dossier
  introuvable, fichier illisible ou sans synchro MPEG (0xFF 0xEx) = WARNING + ignoré
  (la corde retombe en Karplus-Strong côté player).
- build_player_html(..., samples=...) : le DATA embarque "samples" {gen: base64} et
  "sample" [hauteur enregistrée des échantillons gen05] = [64, 69, 74] fixe (老/中/五,
  enregistrés en 本調子 C3=60) ; sans samples,
  "samples" = null (Karplus-Strong, défaut inchangé).
- JS du player : décodage par atob + decodeAudioData (file://-safe, AUCUN fetch),
  pluck() joue l'échantillon de la corde par playbackRate = 2^((midi-SAMPLE)/12),
  repli Karplus-Strong si échantillon absent/illisible ; <script> valide (node --check).
- CLI : --player --samples DIR embarque les MP3 (base64 retrouvée dans le HTML, un
  seul fichier en sortie) ; --samples sans --player = WARNING ignoré + SVG normal ;
  --samples dossier faux = WARNING + player quand même (Karplus-Strong).
- Intégration réelle (si /tmp/portama-mp3 présent) : les 3 vrais MP3 Portama
  (16512 octets, FF FB 94 04 = MPEG-1 Layer III 128 kbps 48 kHz) embarqués tels quels.

Usage :
    python3 tests/test_samples.py
"""
import base64
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import kkml2svg as k

KKML2SVG = ROOT / "kkml2svg.py"
# une note par corde : 合 (grave, do3), 工 (aiguë, do4), 中 (milieu, la3)
SRC = "@title t\n@speed 120\n::tab\n合 工 中\n::\n"
STUB = b"\xff\xfb\x94\x04" + b"\x11" * 60   # synchro MPEG valide (contenu bidon)


def data_of(html):
    return json.loads(re.search(r"const DATA = (\{.*?\});\n", html, re.S).group(1))


def run_cli(args, cwd):
    return subprocess.run([sys.executable, str(KKML2SVG)] + args,
                          capture_output=True, text=True, cwd=cwd)


# --------------------------------------------------------------------------- #
# 1. load_samples_dir : dossier complet, dossier faux, fichiers invalides
# --------------------------------------------------------------------------- #
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    for gen, fn in k.SAMPLE_FILES.items():
        (td / fn).write_bytes(STUB if gen != "B" else STUB + b"BB")
    with contextlib.redirect_stderr(io.StringIO()) as err:
        s = k.load_samples_dir(str(td))
    assert set(s) == {"C", "B", "A"}, s
    assert base64.b64decode(s["C"]) == STUB
    assert base64.b64decode(s["B"]) == STUB + b"BB"
    assert err.getvalue().count("INFO") == 3 and "embarqué" in err.getvalue()
    # dossier introuvable -> {} + WARNING
    with contextlib.redirect_stderr(io.StringIO()) as err:
        s2 = k.load_samples_dir(str(td / "nope"))
    assert s2 == {} and "dossier introuvable" in err.getvalue()
    # A05 sans synchro MPEG, B05 supprimé -> seul C reste, 2 WARNING
    (td / "A05.mp3").write_bytes(b"RIFF....notamp3")
    (td / "B05.mp3").unlink()
    with contextlib.redirect_stderr(io.StringIO()) as err:
        s3 = k.load_samples_dir(str(td))
    assert set(s3) == {"C"} and base64.b64decode(s3["C"]) == STUB
    assert "sans synchro MPEG" in err.getvalue() and "illisible" in err.getvalue()
print("OK load_samples_dir : C05/B05/A05.mp3 -> base64, dossier/fichier invalide = WARNING + ignoré")

# --------------------------------------------------------------------------- #
# 2. build_player_html avec samples : DATA.samples + DATA.sample + notes par corde
# --------------------------------------------------------------------------- #
with contextlib.redirect_stderr(io.StringIO()):
    song = k.parse_kkml(SRC)
    html0 = k.build_player_html(song)
    html1 = k.build_player_html(song, samples={"C": "QUJD", "B": "REVG", "A": "R0hJ"})
d0, d1 = data_of(html0), data_of(html1)
assert d1["samples"] == {"C": "QUJD", "B": "REVG", "A": "R0hJ"}
assert d0["samples"] is None                                  # défaut : Karplus-Strong
assert d1["sample"] == [64, 69, 74]                            # échantillons gen05 老/中/五 (PAS les cordes à vide [60,65,72])
assert d1["notes"] == {"1": [60, 0, ""], "2": [72, 2, ""], "3": [69, 1, ""]}, d1["notes"]   # B10 : 3e champ = suffixe d’ornement
# @chogen 7 + @choshi 一揚げ : base = 62 ; les échantillons restent fixes
with contextlib.redirect_stderr(io.StringIO()):
    s2 = k.parse_kkml("@title t\n@chogen 7\n@choshi 一揚げ\n::tab\n合\n::\n")
    h2 = k.build_player_html(s2)
d2 = data_of(h2)
assert d2["base"] == 62 and d2["sample"] == [64, 69, 74], (d2["base"], d2["sample"])   # indépendant de @chogen/@choshi
print('OK build_player_html : "samples" embarqué, "sample" = [64,69,74] fixe (gen05 老/中/五), indépendant de @chogen/@choshi')

# 2b. modèle des échantillons : SAMPLE_MIDI = hauteur enregistrée gen05, et pour chaque
#     position de la puaAudioMap : midi - SAMPLE_MIDI[gen] == NN-5 (= scaleVal Portama
#     à chogen 5, 本調子) — sauf les 3 divergences connues (ロ尺/下尺/イ尺, +1 chez
#     Portama : notre calibration prime)
import portama2kkml as p2
fix = json.loads((ROOT / "tests/fixtures/portama/puaAudioMap.json").read_text(encoding="utf-8"))
assert k.SAMPLE_MIDI == {"C": 64, "B": 69, "A": 74}, k.SAMPLE_MIDI
PUA_DIFF = {0xE006: 1, 0xE014: 1, 0xE026: 1}
with contextlib.redirect_stderr(io.StringIO()):
    for key, sample in fix["puaAudioMap"].items():
        cp = int(key[2:], 16)
        if cp == 0xE030:
            continue                                  # silence '000'
        gen, nn = sample[0], int(sample[1:3])
        m, s = k.kandokoro_midi(p2.PUA_TO_KANJI[cp], None, "本調子", 60)
        assert m - k.SAMPLE_MIDI[gen] == nn - 5 - PUA_DIFF.get(cp, 0), (key, sample, m)
print('OK modèle échantillons : SAMPLE_MIDI={C:64,B:69,A:74} ; midi-SAMPLE[gen]==NN-5 (scaleVal Portama) pour les 27 positions')

# --------------------------------------------------------------------------- #
# 3. JS du player : needles --samples + repli KS + node --check + aucun fetch
# --------------------------------------------------------------------------- #
for needle in ('const SAMPLES = DATA.samples || null, SAMPLE = DATA.sample, GEN = ["C", "B", "A"];',
               "function decodeSamples() {",
               "const bin = atob(b64)",
               "AC.decodeAudioData(bytes.buffer.slice(0))",
               "const buf = SAMP ? SAMP[gen] : null;",
               "src.playbackRate.value = Math.pow(2, (midi - SAMPLE[stringIdx]) / 12);",
               "function sampleTrim(buf) {",
               "const off = Math.floor(sampleTrim(buf) * buf.sampleRate);",
               "nb.getChannelData(c).set(buf.getChannelData(c).subarray(off));",
               "src.start(when);",   # jamais d'offset (Safari : start(when, offset) + playbackRate != 1 = lecture hachée)
               "src.buffer = ksBuffer(stringIdx);",       # repli Karplus-Strong
               "src.playbackRate.value = f / 110;"):      # repli KS (hauteur)
    assert needle in html1, needle
assert "fetch(" not in html1                                   # file://-safe : aucun fetch
assert "ksBuffer" in html0                                     # défaut sans samples inchangé
_node = shutil.which("node")
if _node:
    mjs = re.search(r"<script>\n(.*)\n</script>", html1, re.S)
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
        tf.write(mjs.group(1))
        jsf = tf.name
    r = subprocess.run([_node, "--check", jsf], capture_output=True, text=True)
    os.unlink(jsf)
    assert r.returncode == 0, r.stderr
    mtrim = re.search(r"function sampleTrim\(buf\) \{.*?\n\}", html1, re.S)
    assert mtrim, "sampleTrim absent du player"
    js = mtrim.group(0) + "\n" + (
        "const sr=48000, d=new Float32Array(sr);"
        "for(let i=0;i<sr;i++) d[i]= i<4800?0:0.5;"          # 100 ms de silence puis attaque
        "const b1={sampleRate:sr,duration:1,getChannelData:()=>d};"
        "const d2=new Float32Array(sr); d2[0]=0.5;"            # attaque au sample 0
        "const b2={sampleRate:sr,duration:1,getChannelData:()=>d2};"
        "console.log('TRIM='+sampleTrim(b1).toFixed(4),'TRIM0='+sampleTrim(b2).toFixed(4));")
    r = subprocess.run([_node, "-e", js], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "TRIM=0.1000 TRIM0=0.0000" in r.stdout, r.stdout
print("OK JS player : atob+decodeAudioData (pas de fetch), playbackRate=2^((midi-SAMPLE)/12), trim attaque par slice du buffer au décodage + start(when) sans offset (Safari) [node: 0.1s silence -> 0.1000], repli KS, node --check OK")

# --------------------------------------------------------------------------- #
# 4. CLI : --player --samples DIR / --samples sans --player / dossier faux
# --------------------------------------------------------------------------- #
b64 = base64.b64encode(STUB).decode("ascii")
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    src = td / "morceau.kkml"
    src.write_text(SRC, encoding="utf-8")
    sd = td / "mp3"
    sd.mkdir()
    for gen, fn in k.SAMPLE_FILES.items():
        (sd / fn).write_bytes(STUB)
    # --player --samples DIR : MP3 embarqués, UN seul fichier en sortie (pas de SVG)
    r = run_cli([str(src), "-l", "tuto", "--player", "--samples", str(sd)], td)
    assert r.returncode == 0 and "3 échantillon(s) MP3 embarqué(s)" in r.stderr, r.stderr
    ph = (td / "morceau-player.html").read_text(encoding="utf-8")
    assert b64 in ph and not list(td.glob("morceau*.svg"))
    assert data_of(ph)["samples"] == {"C": b64, "B": b64, "A": b64}
    # --samples sans --player : WARNING ignoré + rendu SVG normal, exit 0
    r = run_cli([str(src), "-l", "vertical", "--samples", str(sd)], td)
    assert r.returncode == 0 and "--samples sans --player : ignoré" in r.stderr, r.stderr
    assert list(td.glob("morceau*.svg"))
    # --samples dossier faux + --player : WARNING + player quand même (samples = {})
    r = run_cli([str(src), "-l", "tuto", "--player", "--samples", str(td / "faux"),
                 "-o", str(td / "p2.html")], td)
    assert r.returncode == 0 and "dossier introuvable" in r.stderr, r.stderr
    assert "MP3 embarqué" not in r.stderr
    d = data_of((td / "p2.html").read_text(encoding="utf-8"))
    assert d["samples"] == {} and "ksBuffer" in (td / "p2.html").read_text(encoding="utf-8")
print("OK CLI : --player --samples DIR embarque les MP3 (base64 dans le HTML, player XOR SVG), "
      "--samples sans --player = WARNING + SVG, dossier faux = WARNING + player en Karplus-Strong")

# --------------------------------------------------------------------------- #
# 5. Intégration réelle avec les vrais MP3 Portama (si /tmp/portama-mp3 présent)
# --------------------------------------------------------------------------- #
real = Path("/tmp/portama-mp3")
if (real / "C05.mp3").exists():
    with contextlib.redirect_stderr(io.StringIO()):
        rs = k.load_samples_dir(str(real))
    assert set(rs) == {"C", "B", "A"}
    for gen in "CBA":
        raw = base64.b64decode(rs[gen])
        assert len(raw) == 16512 and raw[:4] == b"\xff\xfb\x94\x04", (gen, len(raw), raw[:4].hex())
    with contextlib.redirect_stderr(io.StringIO()):
        h = k.build_player_html(song, samples=rs)
    assert rs["C"] in h and rs["B"] in h and rs["A"] in h
    assert data_of(h)["samples"] == rs
    print("OK intégration réelle : /tmp/portama-mp3 (3 x 16512 o, FF FB 94 04 = MPEG-1 LIII 128 kbps 48 kHz) embarqués tels quels")
else:
    print("SKIP intégration réelle : /tmp/portama-mp3 absent")

print("\nTous les tests --samples (B4 banque MP3 Portama) passent.")
