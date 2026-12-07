# Référence du format JSON Portama

Portama ([portama.com/kunkun4](https://portama.com/kunkun4/)) est un éditeur en ligne qui permet de générer et stocker des tablatures kunkunshi pour le sanshin. Son format de stockage natif est JSON.

## Rappels sur JSON

JSON (JavaScript Object Notation) est un format texte normalisé de représentation de données structurées. Un fichier JSON ne contient ni commandes ni code : c'est une valeur unique, le plus souvent un objet. Un objet JSON est une liste *non ordonnée* de paires « clé » : valeur entre accolades ; un tableau est une liste *ordonnée* de valeurs entre crochets. Les valeurs peuvent être des chaînes "…", des nombres, des booléens true/false, null, ou n'importe quel objet ou tableau imbriqué. L'indentation et les sauts de ligne ne portent aucune signification : le même fichier peut être « minifié » sur une ligne ou déployé sur mille.

Un fichier Portama est donc un unique objet racine dont les clés décrivent le morceau. Deux de ces clés portent la musique elle-même :

score : tableau des dans ; chaque dan est un tableau de cellules ; chaque cellule est un objet à clés (note, orn, acc…). Trois niveaux : score[dan][cellule] → objet.

allRubyData : objet dont les clés sont des numéros de page en chaîne ("1", "2"…) ; chaque valeur est un tableau de lignes de ruby, une par dan.

Deux pièges propres à Portama : (1) des valeurs numériques sont stockées comme des chaînes ("speed": "68", pas 68) — un parseur doit convertir explicitement ; (2) les positions, ornements et doigtés sont encodés en caractères de la zone à usage privé Unicode (U+E000–U+E044) illisibles sans les polices kk4font — la table de correspondance ci-dessous est donc indispensable pour toute lecture humaine.

Exemple de cellule réelle annotée :
```json
{
  "note": "", "acc": "", "orn": "",
  "repeatStart": false, "repeatEnd": false,
  "vocalRepStart": false, "vocalRepEnd": false,
  "vocalPosMarkers": {},
  "isSmall": false, "isChiribichi": false, "isOsaikudashi": false
}
```
Lecture : cellule sans note (chaînes vides = absence, pas de null), pas de marqueur, booléens explicites. Une cellule jouée ressemble à :
```json
{ "note": "", "orn": "u" }
```
Le caractère PUA a été remplacé par "" ici pour lisibilité ; "orn": "u" = uchi-utu. Les clés absentes ont la valeur par défaut décrite dans la table ci-dessous : Portama omet les clés sans information plutôt que de les écrire vides, d'où des cellules de tailles variables dans le même fichier — un parseur doit tolérer les clés manquantes.

## Structure du JSON

```json
{
  "version": "2.2",
  "musicno": 5168,
  "numDans": 19,
  "cellsPerDan": 24,
  "score": [[{...}, {...}, ...], [...], ...],
  "title": "かぎやで風節",
  "choshi": "hon",
  "chogen": "5",
  "speed": "68",
  "rhythm": "0",
  "rhythmMode": "0",
  "orientation": "landscape",
  "allRubyData": [{...}, {...}, ...],
  "allLyricsData": [{...}, {...}, ...],
  "lyricsWritingMode": "vertical",
  "lyricsFontFamily": "mincho",
  "lyricsFontSize": "10pt"
}
```

## Description des champs

| Clé                   | Type.   | Description |
|-----------------------|---------|-------------|
| `version`             | string  | Numéro de version du JSON Portama. Défaut : `2.2` = version courante au 26/09/2026. |
| `musicno`             | int     | Identifiant du morceau sur Portama. Défaut : `0`. |
| `userId`              | int     | Identifiant de l'utilisateur sur Portama. Défaut : `0`. |
| `numDans`             | int     | Nombre de *dans* du morceau. |
| `cellsPerDan`         | int     | Nombre de cellules par *dan* (`24` ou `36`). Défaut : `24`|
| `score`               | array   | Contenu de la tablature, cf. ci-dessous |
| `allRubyData`         | array   | Paroles en phonétique avec alignement sur le rythme, cf. [ci-dessous](#structure-de-l-objet-allrubydata) |
| `price`               | int     | Prix en Yen pour les morceaux publiés sur la plateforme. Défaut : 0 |
| `isPublished`         | int     | Indique si le morceau est publié sur la plateforme. Défaut : 0 |
| `viewSize`            | int     | Inconnu (présumé : niveau de zoom de la visualisation). Défaut : 100 |
| `trackCount`          | int     | Inconnu (présumé : nombre de répétitions de boucle vocale à faire). Défaut : 1 |
| `currentTrack`        | int     | Inconnu (présumé : nombre de répétitions actuel). Défaut : 1 |
| `title`               | string  | Titre du morceau. |
| `findName`            | string  | Alias du titre pour les recherches. |
| `speed`               | string  | Tempo, exprimé en nombre de battements par minute. Ex : "120". |
| `chogen`              | string  | Ajustement de la note de base par rapport à l'accordage nominal, en demi-tons. Peut varier de -12 à +21. Défaut : `5` (C3) |
| `choshi`              | string  | Type d'accordage : `hon` (本調子), `niage` (二揚げ), `sansage` (三下げ), `ichiage` (一揚げ), `ichiniage` (一二揚げ). |
| `rhythm`              | string  | Rythme. `0` = ?, `100` = ?. |
| `rhythmMode`          | string  | Réglage 「 ハネの単位 」 (unité du ハネ/shuffle) de l'interface Portama : `なし` = `'0'` (pas de shuffle), `半拍` = `'50'` (shuffle de croches), `1拍` = `'100'` (shuffle de noires). |
| `orientation`         | string  | Orientation de la mise en page : `landscape` = paysage, `portrait` = portrait. |
| `allLyricsData`       | array   | Paroles organisées par cadres, cf. [ci-dessous](#structure-du-tableau-alllyricsdata) |
| `lyricsPageBreak`     | string  | `auto` = pagination automatique. |
| `lyricsFDisplayNumber`| string  | Indique si le numéro de couplet doit être affiché, `yes` = oui, `no` = non. |
| `lyricsFontSize`      | string  | Taille de police pour les paroles. Ex. : `10pt` |
| `lyricsFontFamily`    | string  | Famille de police pour les paroles : `mincho` : mincho (serif), `gothic` : gothique (sans-serif). |
| `lyricsWritingMode`   | string  | Mode d'écriture des paroles. `vertical` = vertical. |
| `rubyPrintMode `      | string  | inconnu, `current` = courant. |
| `print_duration`      | string  | Affiche ou non la durée du morceau, `yes` = oui, `no` = non. |

## Structure du tableau `score`

Tableau 2D ([dan][cell]).

## Structure de l'objet `cell`

Chaque cellule est un objet avec :

| Clé               | Type   | Description |
|-------------------|--------|-------------|
| `note`            | string | Caractère PUA Unicode (entre U+E000 et U+E030) représentant la position à jouer, cf. [ci-dessous](#correspondance-pua--symboles), ou chaîne vide. |
| `isSmall`         | bool   | Petite note : `true` = oui, non renseigné = non. Défaut : non renseigné |
| `acc`             | string | Altération : `sharp` = Dièse (♯), `flat` = bémol (♭).|
| `orn`             | string | Ornement/souhou : `k` = kaki-utu, `u` = uchi-utu, `nu` = nuchi-utu. |
| `yubii`           | int    | Doigté : `1` = 人差指, `2` = 中指, `3` = 無名指, `4` = 小指.|
| `repeatStart`     | bool   | Indique si la cellule correspond à un début de répétition. `true` = oui, non renseigné = non. Défaut : non renseigné |
| `repeatEnd`       | bool   | Indique si la cellule correspond à une fin de répétition. `true` = oui, non renseigné = non. Défaut : non renseigné |
| `vocalRepStart`   | bool   | Indique si la cellule correspond à un début de boucle vocale. `true` = oui, non renseigné = non. Défaut : non renseigné |
| `vocalRepEnd`     | bool   | Indique si la cellule correspond à une fin de boucle vocale. `true` = oui, non renseigné = non. Défaut : non renseigné |
| `vocalPosMarkers` | object | Marqueurs vocaux (koedashi, koekiri) et leur position. Voir [ci-dessous](#structure-de-lobjet-vocalposmarker) |
| `note2`           | string | Deuxième note par case        |
| `acc2`            | string | Deuxième altération par case  |
| `orn2`            | string | Deuxième ornement par case    |
| `isChiribichi`    | bool   | `true` : un chiribichi (チリ弾き) est joué sur ce temps, `false` : pas de chiribichi | 
| `isOsaikudashi`   | bool   | `true` : un osaikudachi (押さい下ち) est joué sur ce temps, `false` : pas de osaikudachi.    |

## Structure de l'objet `vocalPosMarker`

Indique la présence éventuelle d'un marqueur vocal dans l'une des trois positions possibles d'une cellule. 

| Clé        | Type    | Description |
|------------|---------|-------------|
| `top`      | string  | Type de marqueur vocal présent en haut de la case : `vocalStart` = début (koedashi, 声だし), `vocalEnd` = fin, (koekiri, 声切り), vide = pas de marqueur. |
| `mid`      | string  | '' au milieu de la case ''          |
| `bot`      | string  | '' en bas de la case ''             |

## Structure de l'objet `allRubyData`

Indications sur le placement des syllabes vocales sur le rythme.

| Clé.       | Type    | Description |
|------------|---------|-------------|
| `1`        | string  | Texte vocal de la première page : 1 ligne par dan ; 3 caractères double largeur par cellule |
| `2`        | string  | Texte vocal de la deuxième page : '' ''        |
| etc.       | string  | '' '' ''                                       |

## Structure du tableau `allLyricsData`

Tableau 1D: ([couplet])

| Clé        | Type   | Description                              |
|------------|--------|------------------------------------------|
| `id`       | int    | Identifiant du bloc                      |
| `content`  | string | Paroles du couplet. Défaut : `歌詞を入力` |
| `x`        | real   | Position x du bloc dans la mise en page  |
| `y`        | real   | Position y du bloc dans la mise en page  |
| `width`    | real   | Largeur du bloc dans la mise en page     |
| `height`   | real   | Hauteur du bloc dans la mise en page     |
| `fontSize` | string | Taille de police du bloc. Ex. : `10pt`   |

TODO: préciser l'origine et l'unité des valeurs.

### Organisation des cellules par dan

Portama autorise deux réglages :

- `cellsPerDan` = `24` : 12 paires de cellules (24 cellules) par *dan* : utilisation indiquée pour le layout au format paysage
- `cellsPerDan` = `32` : 16 paires de cellules (32 cellules) par *dan* : utilisation indiquée pour le layout au format portrait

Les cellules sont organisées comme suit :

- Index pair (0, 2, 4, ...) = note principale
- Index impair (1, 3, 5, ...) = note à cheval (五分) sur deux cases

La combinaison d'une cellule paire et d'une cellule impaire donne les figures rythmiques suivantes.

| Paire                | Impaire  | Equivalent KKML | Ecriture en KKML |
|----------------------|----------|-----------------|------------------|
| note                 | vide     | Noire           | `A`              |
| note (isSmall=false) | note     | Croche          | `A/B`            |
| note (isSmall=true)  | note     | Shuffle ハネ (早弾き) = mode 半拍 `'50'` : deux notes dans le temps, agogic long/court (PAS croche pointée + double croche) | `A:B` |
| note (isSmall quelconque) + `rhythmMode` = `'50'` au niveau du morceau | note | Shuffle de temps (agogic long/court 5:3 dans chaque temps) | `A:B` |
| note (isSmall=true)  | vide     | Kuubanchi       | `As`             |
| vide                 | vide     | Case vide       | `-`              |
| vide                 | note     | Note à cheval seule (pas de note principale) | `-/B` |

NB: dans l'interface Portama, `rhythmMode` s'appelle 「 ハネの単位 」 avec les valeurs `なし` = `'0'` (pas de shuffle), `半拍` = `'50'` (shuffle de croches), `1拍` = `'100'` (shuffle de noires). `rhythmMode` n’est appliqué que sur les paires à 2 notes : `'50'` → `A:B`, `'0'`/`'100'` → `A/B` (`'100'` = agogic au niveau du temps sur 2 temps, non représentable dans une case, il reste en méta `@rythm_mode` verbatim). Règle de précédence (futur player appliquant `@rythm_mode`) : une subdivision explicite dans la case (`:` ou `/`) prime sur `@rythm_mode`.
NB: une cellule de KKML correspond donc à **deux** cellules de Portama : une cellule paire et une cellule impaire. Une cellule terminale impaire isolée (dan de longueur impaire) est convertie comme une note principale seule. Les paires vides terminales d'un dan (ni note ni marqueur de boucle) ne figurent pas dans la ligne `::tab` (mais restent dans `::vocal` si elles portent des marqueurs vocaux).

Codage KKML (portama2kkml.py) des champs de boucle/marqueurs : `repeatStart`/`repeatEnd` → `|:B` / `B:|`, `vocalRepStart`/`vocalRepEnd` → `(:B` / `B:)` dans `::tab` ; `vocalPosMarkers` → ligne `::vocal` de même index (une ligne par dan, complétée par des `-`), à la position de la paire : cellule **principale** → `(` (vocalStart) / `)` (vocalEnd), marqueur nu ; cellule **à cheval** (`isSmall`), seule dans la paire → le nombre de points encode la hauteur : `top` → `(` / `)` (nu), `mid` → `.(` / `.)` (1 point), `bot` → `..(` / `..)` (2 points) ; si la paire a aussi un marqueur principal, les deux se combinent en un token nu (ex. `()`) ; position inconnue non encodée (info stderr).

## Correspondance PUA → symboles

| PUA    | Symbole  | Commentaire            |
|--------|----------|------------------------|
| U+E000 | 合       |                        |
| U+E001 | 乙       |                        |
| U+E002 | 老       |                        |
| U+E003 | 下老      | glyphe composite 下+老 |
| U+E004 | ロ上      | glyphe composite ロ+上 |
| U+E005 | ロ中      | glyphe composite ロ+中 |
| U+E006 | ロ尺      | glyphe composite ロ+尺 |
| U+E007 | イ合      | glyphe composite イ+合 |
| U+E008 | イ乙      | glyphe composite イ+乙 |
| U+E010 | 四       |                       |
| U+E011 | 上       |                       |
| U+E012 | 中       |                       |
| U+E013 | 尺       |                       |
| U+E014 | 下尺      | glyphe composite 下+尺 |
| U+E015 | ロ五      | glyphe composite ロ+五 |
| U+E016 | イ老      | glyphe composite イ+老 |
| U+E017 | イ四      | glyphe composite イ+四 |
| U+E018 | イ上      | glyphe composite イ+上 |
| U+E020 | 工       |                       |
| U+E021 | 五       |                       |
| U+E022 | 六       |                       |
| U+E023 | 七       |                       |
| U+E024 | 八       |                       |
| U+E025 | 九       |                       |
| U+E026 | イ尺      | glyphe composite イ+尺 |
| U+E027 | イ工      | glyphe composite イ+工 |
| U+E028 | イ五      | glyphe composite イ+五 |
| U+E030 | ○        | silence               |
| U+E031 | kaki-utu | glyphe d'ornement     |
| U+E032 | uchi-utu | glyphe d'ornement     |
| U+E033 | nuki-utu | glyphe d'ornement     |
| U+E041 | ㊀       | yubii-1 (index)        |
| U+E042 | ㊁       | yubii-2 (majeur)       |
| U+E043 | ㊂       | yubii-3 (non spécifié) |
| U+E044 | ㊃       | yubii-4 (auriculaire)  |

Notes :

- Les PUA U+E009, U+E019, U+E029, et U+E034 à U+E040 ne sont pas utilisés. La liste de PUA s'arrête à U+E044.
- Portama utilise les webfonts [kk4font1.ttf](https://www.portama.com/editor/fonts/kk4font1.ttf) (mincho) et [kk4font2.ttf](https://www.portama.com/editor/fonts/kk4font2.ttf) (gothic) pour représenter ces symboles à l'écran et dans les PDF exportés. Ces fontes semblent avoir été composées sur mesure pour les besoins du kunkunshi. Elles sont marquées "Copyright (c) 2026, feava" et ne sont pas assorties d'une licence explicite, donc sont soumises aux règles standard du droit d'auteur du Japon. Nous ne les utilisons pas dans le projet kunkunshi_tools.

## Ornements (souhou)

Valeurs de `orn` possibles :

| orn   | PUA     | Correspondance en KKML | Description |
|-------|---------|------------------------|-------------|
| `k`   | U+E031  | `^`                    | kaki-utu    |
| `u`   | U+E032  | `'`                    | uchi-utu    |
| `nu`  | U+E033  | `"`                    | nuchi-utu   |

## Encodage

Le fichier JSON Portama est encodé en UTF-8. Les positions, ornements et yubii sont codés par des caractères PUA à 3 octets ; de fait, ces fichiers ne sont pas totalement lisibles dans un éditeur de texte, sauf à disposer des polices kk4font1.ttf et/ou kk4font2.ttf installées.

## Colonne marker et données vocales (`allRubyData`)

`allRubyData` contient le texte vocal affiché dans la colonne *marker*. Clé = numéro de page en string, valeur = tableau de lignes, 1 ligne par *dan*.

## Capacités audio

Portama peut jouer l'audio des tablatures en interprétant chaque kandokoro comme une hauteur sonore basée sur `choshi` (carte du décalage de chaque corde en demi-tons par rapport à la note de base) et `chogen` (décalage global en demi-tons de la note de base).
Le rendu audio se base sur `speed`, `rhythm` et `rhythmMode`. Les boucles instrumentales et vocales sont suivies ; `trackCount` indique le nombre de boucles à parcourir, et `currentTrack` l'indice actuel de répétition.
`puaAudioMap` de main.js donne les positions exactes par corde.

### Hauteur exacte d'une position (main.js V2.55 + audio.js, fournis par l'utilisateur le 2026-12-01)

- `puaAudioMap` (main.js) : PUA → échantillon `gen+NN` (`C` = corde grave/男弦, `B` = milieu/中弦, `A` = aiguë/女弦 ; `000` = silence). Lecture (main.js `playSingleNote`, audio.js `playTone` : `playbackRate = 2^(scaleVal/12)` sur le sample de base C05/B05/A05) :
  `scaleVal = (NN − 5) + (chogen − 5) + choshiOffset[gen]`, en demi-tons au-dessus de la corde à vide (ouvert : C01 = 合, B01 = 四, A03 = 工).
- `choshi` : **5 codes seulement** (liste `choshiOptions`) : `hon` = (0,5,12), `niage` = (0,7,12), `sansage` = (0,5,10), `ichiage` = (2,5,12), `ichiniage` = (2,7,12) — identiques à notre table calibrée `CHOSHI_OFFSETS` (recoupement automatisé : `tests/test_pitch.py` + fixture `tests/fixtures/portama/puaAudioMap.json`). Les 8 accordages « absolus » de l'éditeur (G-C-G … D-G-D) sont des valeurs de `chogen` (0..7), pas des `choshi`.
- `chogen` : **champ maître** — `maleBaseNote = 48 + (chogen − 5)` (main.js ; numérotation MIDI standard `getFreq(n) = 440·2^((n−69)/12)`), donc `chogen=5` → 合 = MIDI 48 = leur « C3 ». Chez nous, convention Yamaha C3 = 60 (calibré à l'oreille) : décalage d'octave +12 documenté ; nos outils appliquent `midi = 55 + chogen`.
- Divergences connues `puaAudioMap` vs notre règle (composites) : ロ尺, 下尺 et イ尺 sont joués **+1** chez Portama (son échelle de samples est diatonique : pas de position en 6/10 après 尺=5) ; notre calibration utilisateur 2026-12-01 fait foi (下=+1 partout, 下尺 = si3 = 71). Quirk : 七 (U+E023) jouée +1 en `niage`/`ichiniage`/`sansage`.

## Limitations de Portama vs. KKML

Portama ne connaît ni les positions イ non cartographiées (上半老, 上老, イ六, イ七, etc.) ni aucun kanji hors de sa carte PUA.

- Portama → KKML : sans perte (tout ce que Portama encode existe en KKML).
- KKML → Portama : impossible pour les pièces utilisant des positions en イ hors carte Portama ou tout kanji hors du sous-ensemble Portama. Par ailleurs, les fichiers KKML présentant des découpages de cellules complexes par les vocals seront rendus de manière imparfaite dans Portama (risque de débordements).

## Source

Ce document a été construit par analyse du moteur `main.js` V2.55 de Portama ([portama.com/editor/js/main.js?V=2.55](https://www.portama.com/editor/js/main.js?V=2.55)), recoupée avec celle de quelques paires de fichiers JSON/PDF et d'un morceau de test créé pour l'analyse : tests/fixtures/portama/テスト節.json / samples/portama-pdf/テスト節.pdf.
