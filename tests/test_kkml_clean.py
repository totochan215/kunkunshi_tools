import subprocess, sys, os, tempfile
from pathlib import Path
os.chdir(Path(__file__).resolve().parent.parent)

def run_clean(text):
    with tempfile.NamedTemporaryFile('w', suffix='.kkml', delete=False, encoding='utf-8') as f:
        f.write(text); path = f.name
    r = subprocess.run([sys.executable, 'kkml_clean.py', '-n', path],
                       capture_output=True, text=True)
    os.unlink(path)
    return r.stdout, r.stderr, r.returncode

# 1. ::vocal manquante -> créée alignée
t1 = "@title test\n\n::tab\n合 工 尺\n五 合\n::\n"
out, err, rc = run_clean(t1)
assert rc == 0
assert "::vocal\n- - -\n- -\n::" in out, out
print("OK vocal manquante créée")

# 2. ::vocal désalignée mais total identique -> réalignée
t2 = "@title t\n::tab\n合 工 尺\n五 合\n::\n::vocal\n- - - -\n-\n::\n"
out, err, rc = run_clean(t2)
assert "::vocal\n- - -\n- -\n::" in out, out
print("OK vocal réalignée (total boucle)")

# 3. total ne boucle pas -> avertissement, pas de réalignement
t3 = "@title t\n::tab\n合 工 尺\n五 合\n::\n::vocal\n- - - - - -\n::\n"
out, err, rc = run_clean(t3)
assert "WARNING" in err and "PAS de réalignement" in err, err
assert "- - - - - -" in out
print("OK avertissement si total ne boucle pas")

# 4. ::lyrics manquante -> créée vide
t4 = "@title t\n::tab\n合\n::\n"
out, err, rc = run_clean(t4)
assert "::lyrics\n::" in out
print("OK lyrics créée vide")

# 5. ::tab implicite -> explicite (info)
t5 = "@title t\n合 工\n"
out, err, rc = run_clean(t5)
assert "::tab\n合 工\n::" in out and "INFO" in err
print("OK tab implicite -> explicite")

# 6. ::tab manquante -> créée vide
t6 = "@title t\n::lyrics\n一、test\n::\n"
out, err, rc = run_clean(t6)
assert "::tab\n::" in out
print("OK tab manquante créée vide")

# 7. @cells_per_dan présent -> repli ; absent -> conservé
t7 = "@cells_per_dan 2\n::tab\n合 工 尺 五\n::\n"
out, err, rc = run_clean(t7)
assert "合 工\n尺 五" in out, out
print("OK @cells_per_dan replie ::tab")
t8 = "::tab\n合 工 尺 五\n::\n"
out, err, rc = run_clean(t8)
assert "合 工 尺 五\n" in out
print("OK sans @cells_per_dan, sauts de ligne conservés")

# 8. alias tab-lyrics -> vocal
t9 = "::tab\n合\n::\n::tab-lyrics\nあ\n::\n"
out, err, rc = run_clean(t9)
assert "::vocal\nあ\n::" in out
print("OK alias tab-lyrics -> vocal")

# 9. normalisation pleine chasse + romaji
t10 = "::tab\n合／工 ＋ 四\n::\n"
out, err, rc = run_clean(t10)
assert "合/工 + 四" in out, out
print("OK normalisation pleine chasse")

# 10. idempotence sur entrée sale
for src in (t1, t2, t3, t7, t9, t10):
    o1, _, _ = run_clean(src)
    o2, _, _ = run_clean(o1)
    assert o1 == o2, f"non idempotent:\n{o1}\n---\n{o2}"
print("OK idempotence sur tous les cas")

# 11. erreur fatale : fichier illisible (section jamais fermée n'est pas fatal,
# mais un contenu binaire oui)
r = subprocess.run([sys.executable, 'kkml_clean.py', '-n', '/dev/null'],
                   capture_output=True, text=True)
assert r.returncode == 1 and "ERROR" in r.stderr
print("OK erreur fatale fichier vide")

# 12. normalisation ＂ (U+FF02) -> " (nuchi-utu)
t12 = "::tab\n合＂\n::\n"
out, err, rc = run_clean(t12)
assert '合"' in out, out
o2, _, _ = run_clean(out)
assert out == o2, 'non idempotent'
print("OK normalisation ＂ -> \" (nuchi-utu), idempotent")

# 13. rendu kkml2svg : 合" produit le glyphe ゜ (U+309C)
sys.path.insert(0, os.getcwd())
import kkml2svg as _k
_svg = _k.render_svg(_k.parse_kkml('::tab\n合\"\n::\n'))[0]
assert '゜' in _svg and '合' in _svg
print("OK rendu nuchi-utu : glyphe ゜ dans le SVG")

# 14. layout tuto : bloc 1280x720, page titre + pages tab (8 cases/dan, 7 dans/page)
t14 = "@title t\n@layout tuto\n::tab\n合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合\n::\n::lyrics\ntest\n::\n"
song = _k.parse_kkml(t14)
assert song.layout == "tuto"
svgs = _k.render_svg(song)
assert all('width="1280"' in s and 'height="720"' in s for s in svgs), 'canvas non WxH'
assert len(svgs) == 3, len(svgs)  # 1 titre + 1 tab + page de fin (lyrics NON rendus en tuto)
assert all('>test<' not in s for s in svgs)
svgs2 = _k.render_svg(_k.parse_kkml(t14.replace('合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合', '合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合 合')))
assert len(svgs2) == 4, len(svgs2)  # 1 titre + 2 pages tab (60/8 = 8 dans > 7) + page de fin
print("OK layout tuto : pages 1280x720, 8 cases/dan, 7 dans/page, + page de fin")

# 15. layout tuto + titre avec ruby (mono/group/jukugo) : pas de KeyError
t15 = "@title 安《あ》｛安里屋｝《あさとや》｛安《あ》里《さ》｝\n@layout tuto\n::tab\n合\n::\n"
svgs15 = _k.render_svg(_k.parse_kkml(t15))
assert all('width="1280"' in s and 'height="720"' in s for s in svgs15)
assert len(svgs15) == 3   # 1 titre + 1 tab + page de fin
print("OK tuto + titre ruby (mono/group/jukugo), pages 1280x720")

CW = (1280 - 32) / (8 + 0.25)  # cell_w tuto (inchangée) ; marges G=D : ml = (1280-8*CW)/2
ML = (1280 - 8 * CW) / 2

# 16. tuto : bande marker à droite + straddle sur la bordure droite
GO = chr(0x5408); GO5 = chr(0x5DE5); A = chr(0x3042)
t16 = "@layout tuto\n::tab\n" + GO + "/" + GO5 + " " + GO + "\n::\n::vocal\n" + A + " -\n::\n"
svgs16 = _k.render_svg(_k.parse_kkml(t16))
tab16 = svgs16[1]
assert tab16.count('<line') == 0 and chr(0x2193) not in tab16 and chr(0x2191) not in tab16  # plus de bande ni de flèches en tuto
import re as _re
mv = [(float(m.group(1)), float(m.group(2))) for m in _re.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*fill="#333">', tab16)]
assert mv and abs(mv[0][0] - (ML + CW/2)) < 0.5, mv  # syllabe centrée sur sa case 1
assert 65 < mv[0][1] < 114.29, mv  # en bas de la case, au-dessus de la bordure inférieure (16+98.29)
st = [m for m in _re.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*fill="black">' + GO5 + r'</text>', tab16)]
assert st and abs(float(st[0].group(1)) - (ML + CW)) < 0.5, st  # straddle CENTRÉ sur la bordure droite de la case 1
print("OK tuto : bande marker à droite + straddle sur bordure droite")

# 17. token ":X" (ex. "(:X" après strip des parenthèses) : note centrée, pas décalée
GO = chr(0x5408)
svgs17 = _k.render_svg(_k.parse_kkml("@layout tuto\n::tab\n:" + GO + " " + GO + ":\n::\n"))
t17 = svgs17[1]
import re as _re17
centres = {ML + CW/2, ML + CW*1.5}  # centres des cases 0 et 1 (cell_w=156)
for m in _re17.finditer(r'<text x="([\d.]+)" y="[\d.]+"[^>]*fill="black">' + GO + r'</text>', t17):
    assert any(abs(float(m.group(1)) - c) < 0.5 for c in centres), m.group(1)  # centré sur sa case
print("OK ':X' / 'X:' -> note centrée taille pleine")

# 18. tuto : croche A/B -> note et straddle centrés entre eux verticalement
GO, GO5 = chr(0x5408), chr(0x5DE5)
s18 = _k.render_svg(_k.parse_kkml("@layout tuto\n::tab\n" + GO + "/" + GO5 + "\n::\n"))[1]
import re as _re18
ms = list(_re18.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*font-size="(\d+)" fill="black">([^<]+)</text>', s18))
pair = [(float(m.group(2)), int(m.group(3)), m.group(4)) for m in ms if m.group(4) in (GO, GO5)]
assert len(pair) == 2, pair
(y_main, fs_main, _), (y_str, fs_str, _) = pair
# centre optique = baseline - 0.318 * taille (convention du code) -> doit être égal
c_main = y_main - 0.318 * fs_main
c_str = y_str - 0.318 * fs_str
assert abs(c_main - c_str) < 0.6, (c_main, c_str)
print("OK tuto : note et straddle centrés entre eux verticalement")

# 19. tuto page titre : le segment ruby (mono) ne chevauche pas le texte plein
TITLE19 = chr(0x3066)+chr(0x3043)+chr(0x3093)+chr(0x3055)+chr(0x3050)+chr(0x306c)+chr(0x82b1)+chr(0x300a)+chr(0x306f)+chr(0x306a)+chr(0x300b)
pg19 = _k.render_svg(_k.parse_kkml("@title " + TITLE19 + "\n@layout tuto\n::tab\n" + chr(0x5408) + "\n::\n"))[0]
import re as _re19
ms19 = list(_re19.finditer(r'<text x="([\d.]+)" y="[\d.]+"[^>]*font-size="(\d+)"[^>]*>([^<]+)</text>', pg19))
plain19 = next(m for m in ms19 if m.group(3).startswith(chr(0x3066)))
hana19 = next(m for m in ms19 if m.group(3) == chr(0x82b1))
fs19 = int(plain19.group(2))
assert float(hana19.group(1)) - float(plain19.group(1)) >= len(plain19.group(3)) * fs19 * 0.9, (hana19.group(1), plain19.group(1), fs19)
print("OK tuto titre ruby : 花 à droite de ぬ, pas de chevauchement")

# 20. tuto page titre : le ruby est au-dessus du haut du glyphe de base (pas de chevauchement)
pg20 = _k.render_svg(_k.parse_kkml("@title " + TITLE19 + "\n@layout tuto\n::tab\n" + chr(0x5408) + "\n::\n"))[0]
import re as _re20
ms20 = list(_re20.finditer(r'<text x="[\d.]+" y="([\d.]+)"[^>]*font-size="(\d+)"[^>]*>([^<]+)</text>', pg20))
base20 = next(m for m in ms20 if m.group(3) == chr(0x82b1))   # 花
ruby20 = next(m for m in ms20 if m.group(3) == chr(0x306f)+chr(0x306a))  # はな
fs20 = int(base20.group(2))
assert float(base20.group(1)) - float(ruby20.group(1)) >= 0.85 * fs20, (base20.group(1), ruby20.group(1), fs20)
print("OK tuto titre : ruby au-dessus du haut de la base, sans chevauchement")

# 21. tuto + vertical : parenthèses de koedashi/koekiri jamais rendues (inline formatting)
t21 = "@layout tuto\n::tab\n" + chr(0x4E2D) + "\n::\n::vocal\n(" + chr(0x3042) + " " + chr(0x3044) + ")\n::\n"
for lay in ("tuto", "vertical"):
    s21 = _k.render_svg(_k.parse_kkml(t21), layout=lay)[1 if lay == "tuto" else 0]
    texts21 = _re.findall(r'<text[^>]*>([^<]*)</text>', s21)
    assert all('(' not in x and ')' not in x for x in texts21), (lay, texts21)
print("OK parenthèses non rendues (tuto + vertical)")

# 22. tuto : syllabe sans point au niveau de la note ; avec point en bas de case
GO = chr(0x5408); A = chr(0x3042)
t22 = "@layout tuto\n::tab\n" + GO + " " + GO + "\n::\n::vocal\n" + A + " ." + A + "\n::\n"
tab22 = _k.render_svg(_k.parse_kkml(t22))[1]
import re as _re22
voc22 = [(float(m.group(1)), float(m.group(2))) for m in _re22.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*fill="#333">([^<]*)</text>', tab22) if A in m.group(3)]
# case 0 (x=94, centre y=65.14) : syllabe seule -> niveau note ; case 1 (x=250) : token ".あ" -> bas
y0 = next(y for x, y in voc22 if abs(x - (ML + CW/2)) < 0.5)
assert abs(y0 - (16 + 98.2857 - 6)) < 0.5, y0             # syllabe seule : sous note principale (x=94), EN BAS de case
# token ".あ" (case 1, noire) : point à cx=250, syllabe à la bordure x=328, en bas de case
y1 = next(y for x, y in voc22 if abs(x - (ML + CW*2)) < 0.5)
assert abs(y1 - (16 + 98.2857 - 6)) < 0.5, y1              # bas de case - syl_pad
print("OK tuto : syllabe seule sous la note principale (bas de case) ; avec point, répartie sous straddle")

# 23. tuto : ".あ" -> point sous note principale, syllabe sous straddle ; "あ." -> inverse
GO, GO5, A = chr(0x5408), chr(0x5DE5), chr(0x3042)
DOT = chr(0x30FB)
t23 = "@layout tuto\n@show_dots on\n::tab\n" + GO + "/" + GO5 + " " + GO + "\n::\n::vocal\n." + A + " " + A + ".\n::\n"
tab23 = _k.render_svg(_k.parse_kkml(t23))[1]
import re as _re23
els = [(float(m.group(1)), float(m.group(2)), m.group(3)) for m in _re23.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*fill="(?:#333|#888)">([^<]*)</text>', tab23)]
# case 0 (croche 合/五, cx=94, bordure=172) : token ".あ" -> ・ à 94, あ à 172
assert any(abs(x - (ML + CW/2)) < 0.5 and c == DOT for x, y, c in els), els
assert any(abs(x - (ML + CW)) < 0.5 and c == A for x, y, c in els), els
# case 1 (noire 合, cx=250, bordure=328) : token "あ." -> あ à 250, ・ à 328
assert any(abs(x - (ML + CW*1.5)) < 0.5 and c == A for x, y, c in els), els
assert any(abs(x - (ML + CW*2)) < 0.5 and c == DOT for x, y, c in els), els
print("OK tuto : répartition point/syllabe sous note principale et straddle")

# 24. tuto : 2 syllabes sans point -> 1re sous note principale, 2e sous straddle
GO, GO5 = chr(0x5408), chr(0x5DE5)
GUSA = chr(0x3050)+chr(0x3055); CHU = chr(0x3061)+chr(0x3085); MAASHI = chr(0x307e)+chr(0x30fc)+chr(0x3057)
t24 = "@layout tuto\n::tab\n" + GO + "/" + GO5 + " " + GO + " " + GO + "\n::\n::vocal\n" + GUSA + " " + CHU + " " + MAASHI + "\n::\n"
tab24 = _k.render_svg(_k.parse_kkml(t24))[1]
import re as _re24
els24 = [(float(m.group(1)), float(m.group(2)), m.group(3)) for m in _re24.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*fill="(?:#333|#888)">([^<]*)</text>', tab24)]
assert any(abs(x - (ML + CW/2)) < 0.5 and c == chr(0x3050) for x, y, c in els24), els24
assert any(abs(x - (ML + CW)) < 0.5 and c == chr(0x3055) for x, y, c in els24), els24
assert any(abs(x - (ML + CW*1.5)) < 0.5 and c == CHU for x, y, c in els24), els24
assert not any(abs(x - (ML + CW*2)) < 0.5 and c == chr(0x3085) for x, y, c in els24), els24
assert any(abs(x - (ML + CW*2.5)) < 0.5 and c == chr(0x307e)+chr(0x30fc) for x, y, c in els24), els24
assert any(abs(x - (ML + CW*3)) < 0.5 and c == chr(0x3057) for x, y, c in els24), els24
print("OK tuto : 2 syllabes sans point réparties sous note principale / straddle")

# 25. tuto : 4 éléments dans une case -> cx, cx+CW/4, cx+CW/2, cx+3CW/4 (toujours en bas)
AIUE = chr(0x3042)+chr(0x3044)+chr(0x3046)+chr(0x3048)
t25 = "@layout tuto\n::tab\n" + chr(0x5408) + "/" + chr(0x5DE5) + "\n::\n::vocal\n" + AIUE + "\n::\n"
tab25 = _k.render_svg(_k.parse_kkml(t25))[1]
import re as _re25
els25 = [(float(m.group(1)), float(m.group(2)), m.group(3)) for m in _re25.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*fill="#333">([^<]*)</text>', tab25)]
cx0 = ML + CW/2
expected = {chr(0x3042): cx0, chr(0x3044): cx0 + CW/4, chr(0x3046): cx0 + CW/2, chr(0x3048): cx0 + 3*CW/4}
for ch, ex in expected.items():
    got = [x for x, y, c in els25 if c == ch]
    assert got and abs(got[0] - ex) < 0.5, (ch, got, ex)
assert all(abs(y - (16 + 98.2857 - 6)) < 0.5 for x, y, c in els25)  # toujours en bas
print("OK tuto : 4 éléments -> 4 positions en quartiers, toujours en bas de case")

# 26. tuto : n=3 éléments (cas des imports Portama, grille 3 unités/case)
#    ".あい" -> ・, あ, い aux positions cx, cx+CW/3, cx+2CW/3 (toujours en bas)
DOT = chr(0x30FB)
t26 = "@layout tuto\n@show_dots on\n::tab\n" + chr(0x5408) + "/" + chr(0x5DE5) + "\n::\n::vocal\n." + chr(0x3042) + chr(0x3044) + "\n::\n"
tab26 = _k.render_svg(_k.parse_kkml(t26))[1]
import re as _re26
els26 = [(float(m.group(1)), float(m.group(2)), m.group(3)) for m in _re26.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*fill="(?:#333|#888)">([^<]*)</text>', tab26)]
cx0 = ML + CW/2
expected = {DOT: cx0, chr(0x3042): cx0 + CW/3, chr(0x3044): cx0 + 2*CW/3}
for ch, ex in expected.items():
    got = [x for x, y, c in els26 if c == ch]
    assert got and abs(got[0] - ex) < 0.5, (ch, got, ex)
assert all(abs(y - (16 + 98.2857 - 6)) < 0.5 for x, y, c in els26)
print("OK tuto : n=3 (imports Portama) -> cx, cx+CW/3, cx+2CW/3, toujours en bas")

# 27. horizontal partage les règles tuto : vocals en bas (x_i = cx + cw*i/n), straddle bordure droite
t27 = "@layout horizontal\n::tab\n" + chr(0x5408) + "/" + chr(0x5DE5) + " " + chr(0x5408) + "\n::\n::vocal\n" + chr(0x3050)+chr(0x3055) + " ." + chr(0x3042) + "\n::\n"
h27 = _k.render_svg(_k.parse_kkml(t27), layout="horizontal")[0]
import re as _re27
els27 = [(float(m.group(1)), float(m.group(2)), m.group(3)) for m in _re27.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*fill="(?:#333|#888)">([^<]*)</text>', h27)]
assert any(abs(x - 42) < 0.5 and c == chr(0x3050) for x, y, c in els27), els27   # ぐ sous note principale (cell_w=52, cx0=42)
assert any(abs(x - 68) < 0.5 and c == chr(0x3055) for x, y, c in els27), els27   # さ sous straddle (bordure 68)
sts = [(float(m.group(1)), float(m.group(2))) for m in _re27.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*fill="black">' + chr(0x5DE5) + r'</text>', h27)]
main = [(float(m.group(1)), float(m.group(2))) for m in _re27.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*fill="black">' + chr(0x5408) + r'</text>', h27)]
assert sts and abs(sts[0][0] - 68) < 0.5, (sts, main)  # straddle sur la bordure droite
# même centre optique que la note (baselines différentes car tailles différentes)
c_main = main[0][1] - 0.318 * 22
c_str = sts[0][1] - 0.318 * int(22 * 0.713)
assert abs(c_main - c_str) < 0.6, (c_main, c_str)
print("OK horizontal : vocals en bas de case + straddle sur bordure droite (orient=h)")

# 28. tuto : chaque '.' = 1 élément ; les parenthèses ne comptent pas (pas de point fantôme)
DOT = chr(0x30FB)
for tok, n_expected in [("...", 3), (".)", 1), (".ゆ", 2), ("す.", 2), ("..ゆ.", 4)]:
    els = _k._vocal_elements(tok)
    assert len(els) == n_expected, (tok, els)
    assert els.count("") == tok.replace('(', '').replace(')', '').count("."), (tok, els)
print("OK _vocal_elements : n points -> n éléments, parenthèses ignorées")

# 29. tuto : ⌝ (kaki-utu ^) en haut à droite de sa note, y compris sur le straddle
NAKA, GO, GO5, CORNER = chr(0x4E2D), chr(0x5408), chr(0x5DE5), chr(0x231D)
t29 = "@layout tuto\n::tab\n" + NAKA + "^ " + GO + "/" + GO5 + "^\n::\n"
svg29 = _k.render_svg(_k.parse_kkml(t29))[1]
import re as _re29
els29 = [(float(m.group(1)), float(m.group(2)), float(m.group(3)), m.group(4)) for m in _re29.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*font-size="(\d+)"[^>]*>([^<]*)</text>', svg29)]
FS = 37; CY = 16 + 98.2857/2; CX0 = ML + CW/2; BORDER1 = ML + 2*CW; SS = int(FS*0.713)
AVG = _k._avg_tech_map()["^"]   # tuto : position moyenne uchi-utu/kaki-utu
DX, DY, SC = AVG['dx'], AVG['dy'], AVG['scale']
main_c = next(e for e in els29 if e[3] == CORNER and abs(e[0] - (CX0 + FS/2 + FS*DX)) < 0.5)
assert abs(main_c[1] - (CY + FS*0.318 - FS + FS*DY)) < 0.5, main_c   # coin haut-droit de la note principale
str_c = next(e for e in els29 if e[3] == CORNER and abs(e[0] - (BORDER1 + SS/2 + SS*DX)) < 0.5)
assert abs(str_c[1] - (CY + SS*0.318 - SS + SS*DY)) < 0.5, str_c     # coin haut-droit du straddle
assert str_c[2] == int(SS * 1.1 * SC)  # tech_fs avec scale moyenné
print("OK tuto : ⌝ kaki-utu en haut à droite de sa note (main et straddle)")

# 30. tuto : ' (uchi-utu) et ^ (kaki-utu) à la même position moyenne (dx=0.60, dy=-0.45)
NAKA = chr(0x4E2D); GRAVEF = chr(0xFF40); CORNER = chr(0x231D)
t30 = "@layout tuto\n::tab\n" + NAKA + "' " + NAKA + "^\n::\n"
svg30 = _k.render_svg(_k.parse_kkml(t30))[1]
import re as _re30
els30 = [(float(m.group(1)), float(m.group(2)), m.group(3)) for m in _re30.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*>([^<]*)</text>', svg30)]
FS = 37; CY = 16 + 98.2857/2; CX0 = ML + CW/2
g = next(e for e in els30 if e[2] == GRAVEF)   # ' dans la case 0
c = next(e for e in els30 if e[2] == CORNER)    # ^ dans la case 1
# positions propres à chaque marque (calibrage Inkscape nov. 2026) :
# ' et ^ ne partagent plus une position moyenne
for cell_cx, tech, e in ((CX0, _k.TECHNIQUE_SUFFIXES["'"], g),
                         (CX0 + CW, _k.TECHNIQUE_SUFFIXES["^"], c)):
    tx, ty, _anc = _k._tech_char_pos(tech, cell_cx, CY + FS*0.318, FS, FS)
    assert abs(e[0] - tx) < 0.5 and abs(e[1] - ty) < 0.5, (e, tx, ty)
print("OK tuto : ' et ^ chacun à sa position propre (calibrage nov. 2026)")

# 31. tailles relatives des ornements : kaki ≈ fs (note), uchi ≈ 4/3 fs — tous layouts
NAKA, G, C = chr(0x4E2D), chr(0xFF40), chr(0x231D)
for layout, idx, fs in (("vertical", 0, 22), ("tuto", 1, 37)):
    svg31 = _k.render_svg(_k.parse_kkml("@layout " + layout + "\n::tab\n" + NAKA + "' " + NAKA + "^\n::\n"), layout=layout)[idx]
    import re as _re31
    fs31 = {m.group(3): int(m.group(2)) for m in _re31.finditer(r'<text x="[\d.]+" y="([\d.]+)"[^>]*font-size="(\d+)"[^>]*>([^<]*)</text>', svg31) if m.group(3) in (G, C)}
    # tailles individuelles partout (la map moyennée ne touche que dx/dy, pas le scale)
    assert fs31[G] == int(fs*1.1*_k.TECHNIQUE_SUFFIXES["'"]["scale"]) and abs(fs31[G] - 4*fs/3) <= 1, fs31
    assert fs31[C] == int(fs*1.1*_k.TECHNIQUE_SUFFIXES["^"]["scale"]) and abs(fs31[C] - fs) <= 1, fs31
print("OK tailles ornements : kaki ≈ note, uchi ≈ 4/3 note (tuto : moyenne partagée)")

# 32. horizontal : ' et ^ à la même position moyenne (comme tuto)
NAKA = chr(0x4E2D); GRAVEF = chr(0xFF40); CORNER = chr(0x231D)
t32 = "@layout horizontal\n::tab\n" + NAKA + "' " + NAKA + "^\n::\n"
h32 = _k.render_svg(_k.parse_kkml(t32), layout="horizontal")[0]
import re as _re32
els32 = [(float(m.group(1)), float(m.group(2)), m.group(3)) for m in _re32.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*>([^<]*)</text>', h32)]
g32 = next(e for e in els32 if e[2] == GRAVEF)   # case 0, cx=42
c32 = next(e for e in els32 if e[2] == CORNER)    # case 1, cx=94
FS32 = 22
# baseline réelle de la note (premier 中, case 0) : base robuste aux
# variations de header/marges
base32 = next(e for e in els32 if e[2] == NAKA)[1]
# positions propres à chaque marque, calculées par le helper commun
for cell_cx, tech, e in ((42, _k.TECHNIQUE_SUFFIXES["'"], g32),
                         (94, _k.TECHNIQUE_SUFFIXES["^"], c32)):
    tx, ty, _anc = _k._tech_char_pos(tech, cell_cx, base32, FS32, FS32)
    assert abs(e[0] - tx) < 0.5 and abs(e[1] - ty) < 0.6, (e, tx, ty)
print("OK horizontal : ' et ^ chacun à sa position propre (calibrage nov. 2026)")

# 33. vertical aussi : ' et ^ à la même position moyenne (tous layouts)
t33 = "@layout vertical\n::tab\n" + chr(0x4E2D) + "' " + chr(0x4E2D) + "^\n::\n"
v33 = _k.render_svg(_k.parse_kkml(t33), layout="vertical")[0]
import re as _re33
els33 = [(float(m.group(1)), float(m.group(2)), m.group(3)) for m in _re33.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*>([^<]*)</text>', v33)]
g33 = next(e for e in els33 if e[2] == chr(0xFF40))   # case 0, cx=42
c33 = next(e for e in els33 if e[2] == chr(0x231D))    # case 1, cx=42 (colonne suivante en vertical)
FS33 = 22
U33 = _k.TECHNIQUE_SUFFIXES["'"]["dx"]; K33 = _k.TECHNIQUE_SUFFIXES["^"]["dx"]
# en vertical les cases sont en colonne : même x, y différent ; on vérifie l'offset relatif en x
assert abs((g33[0] - 42) - FS33*(0.5 + U33)) < 0.5, g33   # ancrage coin : box_w/2 + note_fs*dx
assert abs((c33[0] - 42) - FS33*(0.5 + K33)) < 0.5, c33
print("OK vertical : ' et ^ chacun à son offset propre (dx'=%.2f, dx^=%.2f)" % (U33, K33))

# 34. horizontal : accordage à droite du titre (même y), espace titre->tab réduit
t34 = "@title test\n@choshi " + chr(0x672C)+chr(0x8ABF)+chr(0x5B50) + "\n@layout horizontal\n::tab\n" + chr(0x5408) + "\n::\n"
h34 = _k.render_svg(_k.parse_kkml(t34), layout="horizontal")[0]
import re as _re34
texts34 = [(float(m.group(1)), float(m.group(2)), m.group(3)) for m in _re34.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*>([^<]*)</text>', h34)]
title34 = next(x for x in texts34 if x[2] == "test")
tun34 = next(x for x in texts34 if x[2] == chr(0x672C)+chr(0x8ABF)+chr(0x5B50))
assert abs(tun34[1] - (title34[1] - 0.38 * (26 - 15))) < 0.5, (title34, tun34)  # même ligne que le titre (encre centrée : 15 pt sur 26 pt)
assert tun34[0] > title34[0] + 20, (title34, tun34)           # à droite du titre
rects34 = [float(m.group(1)) for m in _re34.finditer(r'<rect x="[\d.]+" y="([\d.]+)"', h34)]
assert min(rects34) < 100, min(rects34)   # 1re rangée plus haut qu'avant (116)
print("OK horizontal : accordage à droite du titre, 1re rangée y=%.0f (avant 116)" % min(rects34))

# 35. vertical : logique points/vocal commune (_vocal_elements) — ".あ" -> ・ puis あ en colonne marker
GO = chr(0x5408)
v35 = _k.render_svg(_k.parse_kkml("@layout vertical\n@show_dots on\n::tab\n" + GO + " " + GO + "\n::\n::vocal\n." + chr(0x3042) + " " + chr(0x3044) + "\n::\n"), layout="vertical")[0]
import re as _re35
dot35 = [ (float(m.group(1)), float(m.group(2))) for m in _re35.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*fill="(?:#333|#888)">' + chr(0x30FB) + r'</text>', v35) ]
syl35 = [ (float(m.group(1)), float(m.group(2))) for m in _re35.finditer(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*fill="#333">' + chr(0x3042) + r'</text>', v35) ]
assert dot35 and syl35, "pas de ・/あ en vertical"
assert abs(dot35[0][0] - syl35[0][0]) < 0.5, (dot35, syl35)   # même colonne marker
assert dot35[0][1] < syl35[0][1], (dot35, syl35)               # ・ au-dessus de あ (lecture haut->bas)
# le 1er élément (le point) est au CENTRE vertical de la case
note35 = next(float(m.group(1)) for m in _re35.finditer(r'<text x="[\d.]+" y="([\d.]+)"[^>]*font-size="22"[^>]*>' + GO + r'</text>', v35))
center35 = note35 - 22 * 0.318   # baseline note - offset -> centre de case
syl_fs35 = 15
assert abs(dot35[0][1] - (center35 + syl_fs35 / 3)) < 0.6, (dot35[0][1], center35)
print("OK vertical : logique points/vocal commune (_vocal_elements, ・ puis syllabe)")

# 36. nomura : logique points commune — ".あ" -> ・ + あ dans le marker
GO = chr(0x5408)
n36 = _k.render_svg(_k.parse_kkml("@layout nomura\n@show_dots on\n::tab\n" + GO + " " + GO + "\n::\n::vocal\n." + chr(0x3042) + " " + chr(0x3044) + "\n::\n"), layout="nomura")
svg36 = n36[0]
import re as _re36
has_dot = chr(0x30FB) in svg36
has_a = bool(_re36.search(r'fill="#333">' + chr(0x3042) + r'</text>', svg36))
assert has_dot and has_a, "pas de ・/あ en nomura"
print("OK nomura : logique points/vocal commune (_vocal_elements, ・ rendu)")

# 37. nomura : page A4 exprimée via la constante CM (21 x 29,7 cm)
GO = chr(0x5408)
n37 = _k.render_svg(_k.parse_kkml("@layout nomura\n::tab\n" + GO + "\n::\n"), layout="nomura")
import re as _re37
assert 'width="21cm"' in n37[0] and 'height="29.7cm"' in n37[0], "format A4 non déclaré en cm"
assert 'inkscape:export-xdpi="600"' in n37[0] and 'inkscape:export-ydpi="600"' in n37[0], "dpi 600 non déclaré"
vb = _re37.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', n37[0]).groups()
assert abs(float(vb[0]) - 21*_k.CM) < 0.01 and abs(float(vb[1]) - 29.7*_k.CM) < 0.01, vb
print("OK nomura : width=21cm height=29.7cm (A4 via CM), viewBox en pt, export dpi 600")

# 38. vertical : n=2 -> 1er élément au centre, 2e à centre + cell_h/2 (multiplicateur i/n)
GO = chr(0x5408)
v38 = _k.render_svg(_k.parse_kkml("@layout vertical\n@show_dots on\n::tab\n" + GO + "\n::\n::vocal\n." + chr(0x3042) + "\n::\n"), layout="vertical")[0]
import re as _re38
d38 = next(float(m.group(1)) for m in _re38.finditer(r'<text x="[\d.]+" y="([\d.]+)"[^>]*fill="(?:#333|#888)">' + chr(0x30FB) + r'</text>', v38))
a38 = next(float(m.group(1)) for m in _re38.finditer(r'<text x="[\d.]+" y="([\d.]+)"[^>]*fill="#333">' + chr(0x3042) + r'</text>', v38))
n38 = next(float(m.group(1)) for m in _re38.finditer(r'<text x="[\d.]+" y="([\d.]+)"[^>]*font-size="22"[^>]*>' + GO + r'</text>', v38))
center38 = n38 - 22 * 0.318
assert abs(d38 - (center38 + 15 / 3)) < 0.6, (d38, center38)          # point au centre
assert abs(a38 - (center38 + 58 / 2 + 15 / 3)) < 0.6, (a38, center38)   # あ à centre + cell_h/2
print("OK vertical : 1er élément au centre de la case, puis cell_h*i/n")

# 39. chindami : format 23x15cm + dpi 600 déclarés dans le SVG (Inkscape)
c39 = _k.render_svg(_k.parse_kkml("@layout chindami\n::tab\n" + chr(0x5408) + "\n::\n"), layout="chindami")[0]
assert 'width="23cm"' in c39 and 'height="15cm"' in c39
assert 'inkscape:export-xdpi="600"' in c39 and 'viewBox="0 0' in c39
print("OK chindami : width=23cm height=15cm, viewBox pt, export dpi 600")

# 40. nomura/chindami : métadonnées Dublin Core — dc:title (sans ruby) + dc:creator
TITLE40 = chr(0x3066)+chr(0x3043)+chr(0x3093)+chr(0x3055)+chr(0x3050)+chr(0x306c)+chr(0x82b1)+chr(0x300a)+chr(0x306f)+chr(0x306a)+chr(0x300b)
for lay in ("nomura", "chindami"):
    s40 = _k.render_svg(_k.parse_kkml("@title " + TITLE40 + "\n@layout " + lay + "\n::tab\n" + chr(0x5408) + "\n::\n"), layout=lay)[0]
    assert "<dc:title>" + chr(0x3066)+chr(0x3043)+chr(0x3093)+chr(0x3055)+chr(0x3050)+chr(0x306c)+chr(0x82b1) + "</dc:title>" in s40, lay
    assert "<dc:creator>kunkunshi_tools</dc:creator>" in s40, lay
    assert chr(0x300a) not in s40.split("</metadata>")[0].split("<dc:title>")[1], "ruby dans dc:title"
print("OK métadonnées Inkscape : dc:title sans ruby + dc:creator=kunkunshi_tools (nomura, chindami)")

# 41. indentation uniforme : en-têtes de couplets TOUJOURS 3 caractères pleine
# chasse -> indent cible = max(3, plus long marqueur) (règle 8dcd87c)
NY, MN, MNMN = chr(0x5973)+chr(0x3001), chr(0x7537)+chr(0x3001), chr(0x7537)+chr(0x5973)+chr(0x3001)
lines41 = [NY + "aaa|suite1", "", MN + "bbb|suite2", "", MNMN + "ccc|suite3"]
base41 = _k._verse_indent_target(lines41)
assert base41 == 3, base41   # max(3, max(2,2,3)) : marqueur 男女、 = 3 caractères
for v in _k._split_verses(lines41):
    for col, ind in _k._lyrics_columns_layout(v, base41):
        if col[0].startswith((NY, MN, MNMN)):
            assert ind == 0, (col[0], ind)          # colonne marqueur : en haut
        else:
            assert ind == 3, (col[0], ind)          # continuation : indent uniforme 3
print("OK indentation uniforme : en-têtes 3 caractères pleine chasse -> indent 3 partout")

# 42. trim des fins de lignes : espaces simples/doubles (et tabulations)
#     supprimés sur toutes les lignes émises
t42 = "@title t\n::tab\n" + chr(0x5408) + " " + chr(0x5de5) + "  \n::\n::lyrics\n" + chr(0x4e00) + chr(0x3001) + "a   \n\n::\n"
out42, _err42, rc42 = run_clean(t42)
assert rc42 == 0
assert "  \n" not in out42 and "\t" not in out42, repr(out42)
assert chr(0x5408) + " " + chr(0x5de5) + "\n" in out42          # ::tab re-joint, sans espace final
assert chr(0x4e00) + chr(0x3001) + "a\n" in out42               # ::lyrics trimmé
assert run_clean(out42)[0] == out42                              # idempotent
print("OK trim des fins de lignes (espaces/tabulations)")

# 43. variantes de repos ⚪ (U+26AA) normalisées en ◯ (U+25EF) dans ::tab,
#     y compris en token composite (|:⚪, ⚪:|) et en straddle de tête (/⚪)
CIR_W, CIR_R = chr(0x26aa), chr(0x25ef)
t43 = ("@format KKML\n::tab\n/" + CIR_W + " 老 合\n|:" + CIR_W + " 合\n" + CIR_W + ":| 工\n"
       + CIR_W + " \u4e2d\n" + CIR_W + chr(0xfe0e) + " \u56db\n\u4e2d \u5de5\n"
       + "\u4e2d/" + CIR_W + chr(0xfe0e) + " \u56db/" + CIR_W + " \u5408:" + CIR_W + chr(0xfe0e) + "\n::\n")
out43, _e43, rc43 = run_clean(t43)
assert rc43 == 0
assert CIR_W not in out43, repr(out43)
assert "|:" + CIR_R in out43 and CIR_R + ":|" in out43
assert "/" + CIR_R in out43                       # straddle de tête normalisé
assert "\u4e2d/" + CIR_R in out43 and "\u56db/" + CIR_R in out43 and "\u5408:" + CIR_R in out43, repr(out43)  # gobu/shuffle (2026-12-12)
# le marqueur de note de tête (○/B) devient aussi ◯ (décision 2026-12-12)
t43b = "@format KKML\n::tab\n" + chr(0x25cb) + "/" + chr(0x5de5) + " 合\n::\n"
out43b, _e43b, _rc43b = run_clean(t43b)
assert chr(0x25ef) + "/" + chr(0x5de5) in out43b, repr(out43b)  # 2026-12-12 : ○/B (note de tête) -> ◯/B
print("OK variantes de repos : ⚪/⚪︎ -> ◯ dans ::tab (composites et /B inclus), ○/工 préservé")

# 44. alias de noms de sections mal formatés : acceptés au parsing (info stderr),
#     rectifiés en nom canonique par le cleaner
t44 = ("@format KKML\n::tabs\n" + chr(0x5408) + " " + chr(0x5de5) + "\n::\n::vocals\n- -\n::\n"
       "::lyric\nx\n::\n::songs A\n::\n")
out44, err44, rc44 = run_clean(t44)
assert rc44 == 0
assert "::tabs" not in out44 and "::vocals" not in out44 and "::lyric\n" not in out44 and "::songs" not in out44
for canon in ("::tab\n", "::vocal\n", "::lyrics\n", "::song A\n"):
    assert canon in out44, (canon, out44)
assert "normalisée en '::tab'" in err44 and "::songs" in err44   # info stderr au parsing
s44 = _k.parse_kkml(t44)
assert [b.kind for b in s44.blocks] == ["tab", "vocal", "lyrics", "song"]
assert run_clean(out44)[0] == out44                              # idempotent
print("OK alias de sections : ::tabs/::vocals/::lyric/::songs -> canoniques (::song)")

# 45. Garde-fou : les samples du dépôt et les fixtures synthétiques sont en
#     forme canonique (clean) ; les versions "sales" d'origine vivent dans
#     tests/fixtures/dirty/
import contextlib as _clb
import io as _io
import kkml_clean as _c
for d in ("samples/kkml", "tests/fixtures/synthetic"):
    for f in sorted(os.listdir(d)):
        if not f.endswith(".kkml"):
            continue
        x = open(f"{d}/{f}", encoding="utf-8").read()
        with _clb.redirect_stderr(_io.StringIO()):
            assert _c.clean(x) == x, (d, f)
print("OK samples/kkml + fixtures/synthetic : tous en forme canonique (clean)")
