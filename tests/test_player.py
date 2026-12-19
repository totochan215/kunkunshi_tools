# -*- coding: utf-8 -*-
"""Tests B3 : lecteur HTML (--player) + moteur de navigation expand_playback.

- expand_playback(events, controls) : séquence de lecture expansée {n, t} —
  boucle [t_start, t_end] de passes p jouée p fois EN TOUT, puis on continue ;
  t = onset absolu en beats dans la lecture expansée. Export JSON --events-map
  (champ "sequence").
- build_player_html / --player (flag, layout tuto) : HTML autonome
  embarquant pages SVG + carte + contrôles + séquence + rectangles de focus ;
  position 0 = page de titre, n > dernier = page de fin ; clavier <-/->, molette,
  lecture au tempo (@speed BPM, t en beats). Layout non tuto = WARNING + rendu
  SVG normal, exit 0.

Usage :
    python3 tests/test_player.py
"""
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
_node = shutil.which("node")   # node dispo ? (tests JS fonctionnels)

import kkml2svg as k

KKML2SVG = ROOT / "kkml2svg.py"
GO = "合"


def seq_of(src):
    with contextlib.redirect_stderr(io.StringIO()):
        s = k.parse_kkml(src)
        return k.expand_playback(k.build_events_map(s), k.build_control_map(s))


# --------------------------------------------------------------------------- #
# 1. expand_playback (moteur de navigation B2)
# --------------------------------------------------------------------------- #
# pas de boucle : identité
assert seq_of("@title t\n::tab\n合 五 中\n::\n") == \
    [{"n": 1, "t": 0}, {"n": 2, "t": 1}, {"n": 3, "t": 2}]
# boucle instrumentale t=0..2, passes=2 : corps x2 puis le reste (t absolus)
assert seq_of("@title t\n::tab\n|:合 合 合:| 合\n::\n") == \
    [{"n": 1, "t": 0}, {"n": 2, "t": 1}, {"n": 3, "t": 2},
     {"n": 1, "t": 3}, {"n": 2, "t": 4}, {"n": 3, "t": 5}, {"n": 4, "t": 6}]
# boucle sur tout le morceau : morceau x2 en tout
s = seq_of("@title t\n::tab\n|:合 合:|\n::\n")
assert [x["n"] for x in s] == [1, 2, 1, 2] and [x["t"] for x in s] == [0, 1, 2, 3], s
# boucle vocale : passes = nb de couplets (2 ici)
assert seq_of("@title t\n::tab\n中 (:合 合:) 合\n::\n::lyrics\n一、あ\n\n二、い\n::\n") == \
    [{"n": 1, "t": 0}, {"n": 2, "t": 1}, {"n": 3, "t": 2},
     {"n": 2, "t": 3}, {"n": 3, "t": 4}, {"n": 4, "t": 5}]
# surcharge @track_count 3
s = seq_of("@track_count 3\n::tab\n|:合 合:|\n::\n")
assert [x["n"] for x in s] == [1, 2, 1, 2, 1, 2], s
# gobu dans la boucle : A et B répétés (2 événements distincts)
s = seq_of("@title t\n::tab\n|:合/尺 合:|\n::\n")
assert [(x["n"], x["t"]) for x in s] == [(1, 0), (2, 0.5), (3, 1), (1, 2), (2, 2.5), (3, 3)], s
# gobu dans la case de FIN de boucle : la partie B (onset t_end+0,5, ex. 尺♯ de
# `五合/尺♯:|`) est jouée à chaque passage aussi (régression : les onsets
# fractionnaires > t_end de la case de fin étaient abandonnés)
s = seq_of("@title t\n::tab\n|:合 五合/尺♯:| 四\n::\n")
assert [(x["n"], x["t"]) for x in s] == \
    [(1, 0), (2, 1), (3, 1.5), (1, 2), (2, 3), (3, 3.5), (4, 4)], s
print("OK expand_playback : identité, boucle x2, boucle globale x2, vocal x couplets, "
      "@track_count, gobu A/B dans la boucle, gobu de la case de fin joué complet")

# régression : anacrouse '/B' du morceau suivant, boucle se terminant sur la dernière case
# de la chanson précédente -> jouée UNE SEULE FOIS après la boucle (pas dans les passages)
s = seq_of("::song A\n::tab\n|:合 合 合:|\n::\n::song B\n::tab\n/六 合 合\n::\n")
assert [x["n"] for x in s] == [1, 2, 3, 1, 2, 3, 4, 5, 6], s
assert [x["t"] for x in s if x["n"] == 4] == [5.5], s   # juste avant la 1re note de B (t=6)

# 1b. goPage/PAGEFIRST : PAGEFIRST indexe des POSITIONS SEQ (pas les n) -> avec une
#     boucle, ArrowDown ne bloque plus (l'ancien code posait pos = n, et SEQ[n-1]
#     pouvait retomber sur une page ant\u00e9rieure). ArrowUp depuis le milieu de page
#     atterrit d\u2019abord sur la 1re note (hors anacrouse) de la page en cours.
if _node:
    with contextlib.redirect_stderr(io.StringIO()):
        songG = k.parse_kkml("@title t\n::tab\n|:" + "\u5408 " * 4 + ":| " + "\u5408 " * 100 + "\n::\n")
        htmlG = k.build_player_html(songG)
    dG = json.loads(re.search(r"const DATA = (\{.*?\});\n", htmlG, re.S).group(1))
    assert len(dG["pages"]) >= 4 and sorted(set(e["page"] for e in dG["events"])) == [2, 3], "fixture multi-pages"
    js_block = htmlG[htmlG.index("function pageIdx"):htmlG.index("function ledBlink")]
    js = ("const DATA = " + json.dumps(dG) + ";\n"
          "const P = DATA.pages, SEQ = DATA.sequence, EV = DATA.events;\n"
          "let pos = 0;\n" + js_block + "\n"
          "render = function () {};   // stub DOM\n"
          "pos = 0; let prev = -1;\n"                       # ArrowDown : jamais de blocage
          "for (let i = 0; i < P.length + 2; i++) { goPage(1); if (pos <= prev) throw new Error('blocage ArrowDown pos=' + pos); prev = pos; if (pos > SEQ.length) break; }\n"
          "if (prev !== SEQ.length + 1) throw new Error('ArrowDown ne termine pas sur la page de fin');\n"
          "pos = Math.floor(SEQ.length / 2); const cur0 = pageIdx(pos);\n"   # ArrowUp : 2 temps
          "goPage(-1); if (pos !== PAGEFIRST[cur0 + 1]) throw new Error('ArrowUp milieu -> ' + pos + ' au lieu de ' + PAGEFIRST[cur0 + 1]);\n"
          "goPage(-1); if (pageIdx(pos) >= cur0) throw new Error('2e ArrowUp devrait remonter de page, pos=' + pos);\n"
          "console.log('OK goPage');")
    r = subprocess.run([_node, "-e", js], capture_output=True, text=True)
    assert r.returncode == 0 and "OK goPage" in r.stdout, (r.stderr + r.stdout)
    # aiguille : PAGEFIRST construit en parcourant SEQ (pos), pas EV (n)
    assert "for (let i = 0; i < SEQ.length; i++)" in htmlG and "PAGEFIRST[e.page] = i + 1" in htmlG
    assert "if (here !== undefined && pos !== here) { pos = here; render(); return; }" in htmlG
    print("OK goPage : PAGEFIRST en index SEQ (plus de blocage avec boucles), ArrowUp en 2 temps (1re note de la page en cours)")


# --------------------------------------------------------------------------- #
# 2. build_player_html : données embarquées
# --------------------------------------------------------------------------- #
SRC = ("@title c\n@speed 120\n::tab\n"
       "中 五/尺 - ◯ 四+五 八:七 八:七:六 .\n"
       "::\n")
with contextlib.redirect_stderr(io.StringIO()):
    song = k.parse_kkml(SRC)
    html = k.build_player_html(song)
m = re.search(r"const DATA = (\{.*?\});\n", html, re.S)
assert m, "DATA embarqué absent"
data = json.loads(m.group(1))
assert data["title"] == "c" and data["speed"] == 120 and data["W"] == 1280 and data["H"] == 720
assert len(data["pages"]) == 3                      # titre + tab + page de fin
assert all(pg.startswith("<?xml") and pg.rstrip().endswith("</svg>") for pg in data["pages"])
assert len(data["events"]) == 10 and len(data["rects"]) == 10
assert data["sequence"] == [{"n": i, "t": t} for i, t in
                            zip(range(1, 11), [0, 1, 1.5, 2, 3, 4, 4.625, 5, 5.5, 5.75])], data["sequence"]
assert data["controls"][-1]["kind"] == "song_end"
# JS : navigation clavier/molette, position 0 = titre, page de fin, lecture au tempo
for needle in ("ArrowRight", "ArrowLeft", "wheel", "SEQ.length + 1", "60000 / SPEED", "page de fin"):
    assert needle in html, needle
# B9 : barre de transport ⏮ << / |◀ / ▶ / ▶| / ⏭ >> ; ♩ reste dans le HUD (champ ♩=), retiré du coin métronome
for needle in ('id="begin"', 'id="prev"', '|◀', '▶|', 'id="end"', "⏭", 'id="led"', 'id="metro"', "♩="):
    assert needle in html, needle
assert '◀|' not in html
assert '<div id="metro"><span id="led"></span></div>' in html   # plus de ♩ à droite de la LED
assert "<!-- made with kunkunshi_tools -->" in html   # mention discrète dans le <head> du player
# B8 : bouton ♩ on/off (défaut on) ; count-in de 4 temps (t=-4..-1), tous accentués
# quand il est actif ; puis MÉTRONOME calé sur les temps (beats), PAS sur les onsets :
# horloge ABSOLUE commune notes/métronome (t0 = nowMs() - startT*beatMs(), nowMs() = horloge
# AudioContext AC.currentTime ; at(t) = t0 + t*60000/SPEED) -> LED et rectangles sur la même
# grille, sans décalage ni dérive (plus de setTimeout cumulatif indépendant) ; timers
# throttlés (écran éteint / onglet caché) : tick/metroStep sautent les onsets/beats manqués
# au réveil, pas de rafale ; stopPlay suspend l'AC, repris dans le geste play (pas de muet)
for needle in ("countin", "c >= 4", "ledBlink", "metroStart", "metroStep", "metroTimer",
               "function nowMs() { return AC ? AC.currentTime * 1000 : performance.now(); }",
               "function beatMs() { return 60000 / SPEED; }",
               "function at(t) { return t0 + t * beatMs(); }",
               "function acAt(t) { return Math.max(AC.currentTime, at(t) / 1000); }",
               "t0 = nowMs() - startT * beatMs();",
               "while (i + 1 < SEQ.length && at(agEvT(SEQ[i + 1])) <= now + 2) i++;",   # saute les onsets manqués (timers throttlés)
               "if (beatNow > metroBeat) metroBeat = beatNow;",   # saute les beats manqués (timers throttlés)
               "function ensureAC() {", "wakeAC", "AC.suspend();",
               'id="metroBtn"', "let metroOn = true;", "metroBtn.onclick", "let notesOn = true;",
               'title="métronome sonore on/off">♩ on</button>', '"♩ " + (metroOn ? "on" : "off")',
               "let countinOn = true;", "if (countinOn) {",   # count-in conservé, ON par défaut (bouton ultérieur)
               'id="soundBtn"', "soundBtn.onclick",
               'title="lecture du sanshin on/off">🔊 on</button>', '"🔊 " + (notesOn ? "on" : "off")',
               "function click(accent, tGrid)", "AudioContext",
               "if (!metroOn) return;",   # ♩ coupe tous les clics (count-in compris), le count-in visuel a lieu
               "ledBlink(true); click(true);", "#led.on.countin", 'led.classList.add("countin")',
               "if (!m || !notesOn) return;", "goPage", "ArrowDown", "ArrowUp", "PAGEFIRST"):                  # 🔊 = sanshin seul
    assert needle in html, needle
assert html.count("click(true)") == 2                 # count-in : 4 clics accentués (1 immédiat + 3 en intervalle)
assert html.count("click(false, startT)") == 1 and html.count("click(false, metroBeat)") == 1   # clic métronome EN ABSOLU (grille acAt), comme les notes
assert "ledBlink(); click(false);" not in html            # plus de clic relatif au firing du timer
assert "pluck(m[0] + curChogen() - (BASEN - 55), m[1], acAt(agEvT(ev)), m[2]);" in html   # onset agogic agT() si @rhythm_mode   # B11 v2 : transposition chougen    # notes : même conversion grille -> horloge AC + B10 orn

# B10 : articulation des ornements — suffixe transmis dans le DATA et appliqué dans pluck()
with contextlib.redirect_stderr(io.StringIO()):
    songO = k.parse_kkml("@title t\n::tab\n合' 尺^ 工\"\n::\n")
    htmlO = k.build_player_html(songO)
dO = json.loads(re.search(r"const DATA = (\{.*?\});\n", htmlO, re.S).group(1))
assert dO["notes"] == {"1": [60, 0, "'"], "2": [70, 1, "^"], "3": [72, 2, '"']}, dO["notes"]
for needle in ("function pluck(midi, stringIdx, when, orn)",
               "orn.indexOf(\"'\") >= 0",
               "flt.frequency.value = 1200",
               "g.gain.linearRampToValueAtTime(vol, when + 0.035)",
               "vol = 0.4 * 0.8"):
    assert needle in htmlO, needle
# note seule sans suffixe -> orn "" (pas d'articulation)
assert dO is not None and json.loads(re.search(r"const DATA = (\{.*?\});\n", html, re.S).group(1))["notes"] is not None
assert "pos++; ledBlink()" not in html                                # LED sur les temps, pas les onsets
assert "metroTimer = setTimeout(metroStep, Math.max(0, at(metroBeat) - now));" in html
assert "timer = setTimeout(tick, Math.max(0, at(tNext) - nowMs()));" in html   # notes sur la même grille
assert "if (metroTimer) clearTimeout(metroTimer); metroTimer = null;" in html
assert "metroStart(startT);" in html   # count-in (4 clics) puis métronome
assert "const cur = (pos >= 1 && pos <= SEQ.length) ? SEQ[pos - 1] : null;" in html
assert "const startT = cur ? cur.t : (SEQ.length ? SEQ[0].t : 0);" in html   # grille ancrée sur la note de départ
assert html.count("if (cur) { pluckAt(cur); const nx = pos < SEQ.length ? SEQ[pos] : null;") == 2   # reprise : cur plucké, 1er tick à l'onset suivant
assert "timer = setTimeout(tick, Math.max(0, at(nx ? agEvT(nx) : agT(cur.t + 1, EVSEC[String(cur.n)])) - nowMs())); } else tick(); }" in html   # planification agogic
assert "pos = i + 1; render(); pluckAt(SEQ[i]);" in html   # le rect passe à la note courante à son onset, pas avant
                           # count-in (2 clics) puis métronome
# count-in depuis le titre (pos 0) : affiché sur la 1re page de tablature, PAS sur la
# page de titre ; en reprise (pos > 0) : page courante conservée, pas de saut de page
assert "if (pos === 0) { forcePage = P.length > 1 ? 1 : 0; render(); }" in html
assert "const pg = forcePage !== null ? forcePage : pageIdx(pos);" in html
assert "ledStart" not in html and "ledTimer" not in html
# régression : le <script> embarqué doit rester syntaxiquement valide (bug Edge "}() {")
assert "function ledStop() {" in html and "}() {" not in html
if _node:   # vérif syntaxe JS du player si node est dispo (ignoré sinon)
    mjs = re.search(r"<script>\n(.*)\n</script>", html, re.S)
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
        tf.write(mjs.group(1))
        jsf = tf.name
    r = subprocess.run([_node, "--check", jsf], capture_output=True, text=True)
    os.unlink(jsf)
    assert r.returncode == 0, r.stderr
assert "#hud button { font: inherit; font-size: 16px; min-width: 2.4em; height: 1.9em; padding: 0 .4em;" in html   # boutons transport : hauteur uniforme (CSS)
assert "#hud button#metroBtn, #hud button#soundBtn, #hud button#karaBtn, #hud button#dotsBtn { min-width: 3.6em; }" in html   # boutons on/off : largeur fixe (spécificité)
# B6 : sélecteur de vitesse ♩= dans le HUD, surcharge de @speed à la volée
for needle in ('id="speed"', "speedIn.onchange", "let SPEED = DATA.speed"):
    assert needle in html, needle
assert data["speed"] == 120
# les rectangles du player = géométrie du rectangle de focus (render_svg --focus)
with contextlib.redirect_stderr(io.StringIO()):
    focused = k.render_svg(k.parse_kkml(SRC), layout="tuto",
                           focus={"page": 2, "dan": 1, "case": 2, "part": "B",
                                  "token": "五/尺", "color": "#e63946"})
mfr = re.search(r'<rect x="([0-9.]+)" y="([0-9.]+)" width="([0-9.]+)" height="([0-9.]+)" '
                r'fill="none" stroke="#e63946"', focused[1])
assert mfr, "rect focus absent"
fx, fy, fw, fh = (float(mfr.group(i)) for i in range(1, 5))
r = data["rects"]["3"]                              # n=3 = gobu B (t=1,5)
assert abs(r[0] - fx) < 1e-3 and abs(r[1] - fy) < 1e-3, (r, (fx, fy, fw, fh))
assert abs(r[2] - fw) < 1e-3 and abs(r[3] - fh) < 1e-3, (r, (fx, fy, fw, fh))
print("OK build_player_html : pages+carte+séquence+rects embarquées, speed=120, "
      "rect player = rect focus (gobu B), JS <-/->/molette/lecture au tempo")

# focus anticipé -/B en 1re case (t=0,5, avant le temps 1) : rect player = rect --focus
with contextlib.redirect_stderr(io.StringIO()):
    songG = k.parse_kkml("@title t\n::tab\n-/巭 合\n::\n")
    htmlG = k.build_player_html(songG)
    dataG = json.loads(re.search(r"const DATA = (\{.*?\});\n", htmlG, re.S).group(1))
    focG = k.render_svg(songG, layout="tuto",
                        focus={"page": 2, "dan": 1, "case": 1, "part": "B",
                               "token": "-/巭", "color": "#e63946"})
mG = re.search(r'<rect x="([0-9.]+)" y="([0-9.]+)" width="([0-9.]+)" height="([0-9.]+)"[^>]*stroke="#e63946"', focG[1])
assert all(abs(dataG["rects"]["1"][i] - float(mG.group(i + 1))) < 1e-3 for i in range(4)), \
    (dataG["rects"]["1"], mG.groups())   # SVG en :g (6 chiffres) vs player en 4 décimales
assert dataG["sequence"][0] == {"n": 1, "t": 0.5}
print("OK player : focus anticipé -/B (t=0,5) — rect identique au focus SVG, séquence t=0,5")

# straddle de tête /B (anacrouse t=-0,5, case 0) : rect player = rect focus (bord gauche), séquence avec anacrouse
with contextlib.redirect_stderr(io.StringIO()):
    songL = k.parse_kkml("@title t\n::tab\n/巭 合\n::\n")
    htmlL = k.build_player_html(songL)
    dataL = json.loads(re.search(r"const DATA = (\{.*?\});\n", htmlL, re.S).group(1))
    focL = k.render_svg(songL, layout="tuto",
                        focus={"page": 2, "dan": 1, "case": 0, "part": "B",
                               "token": "/巭", "color": "#e63946"})
mL = re.search(r'<rect x="(-?[0-9.]+)" y="(-?[0-9.]+)" width="([0-9.]+)" height="([0-9.]+)"[^>]*stroke="#e63946"', focL[1])
assert all(abs(dataL["rects"]["1"][i] - float(mL.group(i + 1))) < 1e-3 for i in range(4)), \
    (dataL["rects"]["1"], mL.groups())
assert dataL["sequence"][0] == {"n": 1, "t": -0.5}
print("OK player : straddle de t\u00eate /B (t=-0,5) \u2014 rect bord gauche identique au focus, s\u00e9quence avec anacrouse")

# --------------------------------------------------------------------------- #
# 2b. B11 v1 : barre karaok\u00e9 (overlay HTML, CSS pur) \u2014 s\u00e9rie vocale [t, d, s, b]
#     dans le DATA (temps EXPANS\u00c9S comme SEQ), 1 span par syllabe, syllabe courante
#     surlign\u00e9e (.now : couleur + gras), auto-scroll, mise \u00e0 jour \u00e0 chaque rendu + intervalle 100 ms
# --------------------------------------------------------------------------- #
SRC_V = """@title t
@speed 120

::tab
|:\u5408 \u56db \u5de5/\u4e94 \u5408:\u5de5 \u26aa\ufe0e . \u5408:|
\u5408 \u56db
::

::vocal
\u3042 \u3044 \u3046\u3048 \u304a .\u304b \u304d
\u304f \u3051
::
"""
with contextlib.redirect_stderr(io.StringIO()):
    songV = k.parse_kkml(SRC_V)
    vs = k.build_vocal_series(songV)
    htmlV = k.build_player_html(songV)
dV = json.loads(re.search(r"const DATA = (\{.*?\});\n", htmlV, re.S).group(1))
assert dV["vocal"] == vs and len(vs) == 18, vs
# alignement ::vocal <-> cases : gobu \u5de5/\u4e94 (case t=2) -> 2 syllabes \u3046\u3048 \u00e0 t=2 et t=2,5 (offsets 0 / 0,5)
assert [v for v in vs if v[2] in ("\u3046", "\u3048")][:2] == [[2, 0.5, "\u3046", 1], [2.5, 0.5, "\u3048", 0]], vs[:6]
# point . du token ".\u304b" -> \u00e9l\u00e9ment vide "" (rendu \u30fb c\u00f4t\u00e9 JS) \u00e0 t=4
assert [4, 0.05, "", 1] in vs and [4, 1.0, "\u304b", 0] in vs, vs
# boucle |: ... :| passes=2 -> syllabes r\u00e9p\u00e9t\u00e9es (t=0..5 puis t=7..12), comme SEQ
assert [v[0] for v in vs[:8]] == [0, 1, 2, 2.5, 3, 4, 4, 5], vs[:8]
assert [v[0] for v in vs[8:]] == [7, 8, 9, 9.5, 10, 11, 11, 12, 14, 15], vs[8:]
assert all(v[1] >= 0.05 for v in vs)                      # dur\u00e9es : \u00e9cart au suivant, min 0,05
# template : barre #kara, classes CSS, s\u00e9rie embarqu\u00e9e, synchro rendu + intervalle
for needle in ('<div id="kara"></div>', "#kara .syl.now { color: #ffd166; font-weight: bold; }",
               "const VOC = DATA.vocal || [];", "karaEl.innerHTML = VOC.map",
               "function curT()", "function karaUpdate()", "setInterval(karaUpdate, 100);",
               "karaUpdate();", 'v[2] === "" ? "\u30fb"', "escHtml"):
    assert needle in htmlV, needle
# B11 v3 : bouton ・ on/off du HUD pour masquer les points de positionnement de la barre
for needle in ('id="dotsBtn"', '>\u30fb on</button>', "let dotsOn = true;", "dotsBtn.onclick",
               "#kara.nodots .syl.dot { visibility: hidden; }", 'karaEl.classList.toggle("nodots", !dotsOn)',
               "\" dot\"", 'id="dotsBtn" title='):
    assert needle in htmlV, needle
assert ' dot"' in htmlV and htmlV.index('id="karaBtn"') < htmlV.index('id="dotsBtn"') < htmlV.index('id="chogen"')
# pas de ::vocal -> barre masqu\u00e9e, s\u00e9rie vide
with contextlib.redirect_stderr(io.StringIO()):
    songNV = k.parse_kkml("@title t\n::tab\n\u5408 \u56db\n::\n")
    vsNV = k.build_vocal_series(songNV)
    htmlNV = k.build_player_html(songNV)
assert vsNV == [] and json.loads(re.search(r"const DATA = (\{.*?\});\n", htmlNV, re.S).group(1))["vocal"] == []
assert 'karaEl.style.display = "none"' in htmlNV
# export --events-map : champ "vocal" aussi pr\u00e9sent
with tempfile.TemporaryDirectory() as td:
    mp = Path(td) / "map.json"
    r = subprocess.run([sys.executable, str(KKML2SVG), "-", "--events-map", str(mp)],
                       input=SRC_V, capture_output=True, text=True, cwd=td)
    assert r.returncode == 0, r.stderr
    em = json.loads(mp.read_text(encoding="utf-8"))
    assert em["vocal"] == vs and em["sequence"] and em["speed"] == 120
# sample r\u00e9el : s\u00e9rie non vide, tri\u00e9e, coh\u00e9rente avec la s\u00e9quence (boucles d\u00e9roul\u00e9es)
with contextlib.redirect_stderr(io.StringIO()):
    anba = k.parse_kkml((ROOT / "samples" / "kkml" / "\u5b89\u6ce2\u7bc0.kkml").read_text(encoding="utf-8"))
    vsA = k.build_vocal_series(anba)
    seqA = k.expand_playback(k.build_events_map(anba), k.build_control_map(anba))
assert len(vsA) > 50 and all(vsA[i][0] <= vsA[i + 1][0] for i in range(len(vsA) - 1))
assert max(v[0] for v in vsA) <= max(e["t"] for e in seqA) + 1
print("OK B11 v1 : s\u00e9rie vocale [t,d,s,b] (gobu -> offsets 0/0,5, boucle -> passes, point \u30fb), "
      "barre #kara overlay (1 span/syllabe, .now gras+couleur, auto-scroll, intervalle 100 ms), "
      "DATA + --events-map, pas de ::vocal -> barre masqu\u00e9e")

# --------------------------------------------------------------------------- #
# --------------------------------------------------------------------------- #
# 2c. B11 v2 : s\u00e9lecteur @chougen (accordage absolu) + valeur r\u00e9sultante tenant
#     compte du @choushi (ex. hon + chougen 5 -> "C F C"), et barre karaok\u00e9
#     masqu\u00e9e par d\u00e9faut (bouton "kara on/off")
# --------------------------------------------------------------------------- #
with contextlib.redirect_stderr(io.StringIO()):
    songC = k.parse_kkml("@title t\n@chogen 3\n::tab\n\u5408 \u56db\n::\n")
    htmlC = k.build_player_html(songC)
dC = json.loads(re.search(r"const DATA = (\{.*?\});\n", htmlC, re.S).group(1))
assert dC["base"] == 58 and dC["chogen"] == 3 and dC["choff"] == [0, 5, 12], dC   # d\u00e9faut hon -> (0, 5, 12)
assert data["chogen"] == 5 and data["choff"] == [0, 5, 12]          # sans @chogen : C3 = 60 (chougen 5)
for needle in ('id="chogen"', 'id="tune"', "chogenIn.onchange", "function curChogen()",
               "function tuneUpdate()", "const CHOFF = DATA.choff", "chogenIn.value = BASEN - 55",
               "NOTE_NAMES[((b + o) % 12 + 12) % 12]", "pluck(m[0] + curChogen() - (BASEN - 55), m[1], acAt(agEvT(ev)), m[2]);",
               "if (pos >= SEQ.length + 1) return;",   # pas de lecture depuis la page de fin
               "function endPlay()", "fadeBeats = 4", "--fadeBeats === 0",
               "if (pos > SEQ.length) { endPlay(); return; }",   # page de fin : métronome encore 4 clics
               "if (!nx && at(tNext) <= now + 2) { pos = SEQ.length + 1; endPlay(); return; }",   # fin atteinte : PAS de note à jouer (sinon pluckAt(undefined) plante)",
               "const HON = [0, 5, 12];", "- (60 + HON[i]) >= 3", 'color:#e63946',
               "tuneEl.innerHTML = CHOFF.map", "</span> \u2014 <span id=\"pos\">",   # rouge >= 3 demi-tons vs hon/5 + séparateur
               'id="karaBtn"', ">\U0001F3A4 off</button>", 'karaBtn.textContent = "\U0001F3A4 "', "let karaOn = false;", "function karaShow()",
               "karaBtn.onclick", 'karaEl.style.display = "none"',
               "if (!VOC.length || !karaOn) return;"):
    assert needle in htmlC, needle
assert "let karaOn = false;" in htmlV and ">\U0001F3A4 off</button>" in htmlV
assert htmlC.index('id="karaBtn"') < htmlC.index('id="chogen"')   # bouton karaoké AVANT le sélecteur chougen
assert "#chogen { width: 3em; }" in htmlC and '><span style="color:#fff">\U0001D11E</span> =<input id="chogen"' in htmlC   # clé de sol blanche 14px (fs du label), espace et = idem
assert '"/" + P.length' not in htmlC and '"position " + pos + " / " + (SEQ.length + 1)' in htmlC   # ligne de position raccourcie (page/♩/accordage retirés)   # m\u00eame avec ::vocal : off par d\u00e9faut
# valeur r\u00e9sultante (logique JS rejou\u00e9e sous node si dispo) :
# hon + chougen 5 -> "C F C" ; hon + chougen 3 -> "A# D# A#" (noms en di\u00e8ses, convention noteName)
if _node:
    js = ('const NN=["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"];const HON=[0,5,12];'
          'function tune(b,o){return o.map(function(x,i){const nm=NN[((b+x)%12+12)%12];'
          'return (b+x)-(60+HON[i])>=3?"<R>"+nm:nm;}).join(" ");}'
          'console.log(tune(60,[0,5,12]));console.log(tune(58,[0,5,12]));console.log(tune(63,[0,5,12]));')
    r = subprocess.run([_node, "-e", js], capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.splitlines() == ["C F C", "A# D# A#", "<R>D# <R>G# <R>D#"], r.stdout   # chougen 8 : base 63, +3 vs hon/5 -> tout rouge
print("OK B11 v2 : s\u00e9lecteur @chougen + accordage r\u00e9sultant (hon 5 -> C F C, hon 3 -> A# D# A#), "
      "karaok\u00e9 off par d\u00e9faut (bouton kara on/off)")

# shuffle A:B (meme temps, 2 sous-notes) : le player joue bien A puis B (pas A:A)
with contextlib.redirect_stderr(io.StringIO()):
    songS = k.parse_kkml("@title t\n::tab\n\u56db:\u4e94 \u4e0a\n::\n")   # 四:五 上
    htmlS = k.build_player_html(songS)
    evS = k.build_events_map(songS)
dS = json.loads(re.search(r"const DATA = (\{.*?\});\n", htmlS, re.S).group(1))
assert [(e["n"], e.get("part")) for e in evS] == [(1, "A"), (2, "B"), (3, None)], evS
assert dS["notes"]["1"] == [65, 1, ""] and dS["notes"]["2"] == [74, 2, ""], dS["notes"]   # 四=65 (milieu), 五=74 (aiguë +2) : pas 65,65
assert dS["notes"]["3"] == [67, 1, ""], dS["notes"]                                          # 上 = milieu +2 = 67
print("OK shuffle A:B : 2 notes distinctes jouees (A puis B, pas A:A)")

# shaku sharp : 尺♯ joue +1 demi-ton (71, pas 70) dans le DATA du player (kandokoro_midi)
SH, SHARP = chr(0x5C3A), chr(0x266F)   # 尺, ♯
with contextlib.redirect_stderr(io.StringIO()):
    songSH = k.parse_kkml("@title t\n::tab\n" + "%s%s %s\n::\n" % (SH, SHARP, chr(0x5408)))
    htmlSH = k.build_player_html(songSH)
dSH = json.loads(re.search(r"const DATA = (\{.*?\});\n", htmlSH, re.S).group(1))
assert dSH["notes"]["1"] == [71, 1, ""] and dSH["notes"]["2"] == [60, 0, ""], dSH["notes"]
print("OK shaku sharp : 尺♯ -> midi 71 dans le player (était 70 = 尺 avant correction)")

# --------------------------------------------------------------------------- #
# 3. CLI : --player flag — un seul fichier en sortie (player XOR SVG) : nom = -o si
#    présent, sinon <base>-player.html déduit de l'entrée ; non-tuto = WARNING + SVG
# --------------------------------------------------------------------------- #
def run_cli(args, cwd):
    return subprocess.run([sys.executable, str(KKML2SVG)] + args,
                          capture_output=True, text=True, cwd=cwd)

with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    src = td / "morceau.kkml"
    src.write_text(SRC, encoding="utf-8")
    # --player sans valeur (après l'entrée) : <base>-player.html, AUCUN SVG écrit
    r = run_cli([str(src), "-l", "tuto", "--player"], td)
    assert r.returncode == 0 and "OK:" in r.stderr, r.stderr
    out = td / "morceau-player.html"
    assert out.exists() and "const DATA =" in out.read_text(encoding="utf-8")
    assert not list(td.glob("morceau*.svg")), list(td.glob("morceau*.svg"))
    # --player AVANT l'entrée : le fichier d'entrée n'est pas avalé comme valeur de --player
    # (le nom est déduit du chemin d'entrée -> player écrit à côté de l'entrée, pas dans le cwd)
    (td / "morceau-player.html").unlink()
    td2 = td / "avant"; td2.mkdir()
    r = run_cli(["--player", str(src), "-l", "tuto"], td2)
    assert r.returncode == 0 and "OK:" in r.stderr, r.stderr
    assert (td / "morceau-player.html").exists() and not list(td2.glob("*"))
    assert "const DATA =" not in src.read_text(encoding="utf-8")   # entrée non écrasée
    # -o présent = nom exact du player, toujours pas de SVG
    td3 = td / "avec-o"; td3.mkdir()
    r = run_cli([str(src), "-l", "tuto", "--player", "-o", str(td3 / "lecteur.html")], td3)
    assert r.returncode == 0 and (td3 / "lecteur.html").exists(), r.stderr
    assert not list(td3.glob("*.svg")) and not (td3 / "morceau-player.html").exists()
    # --events-map exporte aussi la séquence expansée
    r = run_cli([str(src), "-l", "tuto", "--events-map", str(td / "map.json")], td)
    data = json.loads((td / "map.json").read_text(encoding="utf-8"))
    assert len(data["sequence"]) == 10 and data["sequence"][2] == {"n": 3, "t": 1.5}
    # layout non tuto : WARNING + rendu SVG normal (-o), exit 0, pas de HTML
    td4 = td / "vert"; td4.mkdir()
    r = run_cli([str(src), "-l", "vertical", "--player", "-o", str(td4 / "v.svg")], td4)
    assert r.returncode == 0 and "kkml2svg: WARNING: --player non supporté pour ce layout" in r.stderr
    assert (td4 / "v.svg").exists() and not list(td4.glob("*.html"))
print("OK CLI : --player flag (-o = nom exact, sinon <base>-player.html ; player XOR SVG), "
      '+ champ "sequence", non-tuto = WARNING + SVG normal + exit 0')

print("\nTous les tests B3 (player) passent.")
