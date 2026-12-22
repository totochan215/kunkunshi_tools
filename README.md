# kunkunshi_tools

Outils d'édition de tablatures 工工四 (kunkunshi) pour le sanshin d'Okinawa.
Python 3 autonome, aucune dépendance hormis *stdlib*.
En bref, un outil pour sanshin 🪕 ... sous python ! 🐍 😂

- Pipeline 1 : Saisie graphique dans l'éditeur Portama → JSON Portama → KKML
- Pipeline 2 : Saisie/mise à jour texte en KKML → SVG / PDF → Impression ou finalisation dans un logiciel d'édition
- Pipeline 3 : Saisie/mise à jour texte en KKML → fichier MIDI
- Pipeline 4 : Saisie/mise à jour texte en KKML → Jouer le morceau dans un lecteur HTML interactif
- Pipeline 5 : Saisie texte en KKML → JSON Portama → Finalisation dans l'éditeur Portama

Etat d'avancement : `Proof of Concept`. Le but est de parvenir à une spécification cohérente et englobante du format KKML et de ses outils.

Projet réalisé en partie par intelligence artificielle (https://chat.mistral.ai/code/)

## Le format KKML

Format texte permettant de saisir et mettre en forme des tablatures 工工四 (kunkunshi) sous une forme simple et intuitive. KKML pour KunKunshi Markup Language (*langage de balisage pour KunKunshi*). Et si ça marche pas, c'est 💩.

Exemple :

    @title かぎやで風節
    @choshi 本調子
    @cells_per_dan 12

    ::tab
    |:工 五 四 工 四 乙 四 合/尺#:| 工 ◯ 工 五
    工 尺# 工 合/尺# 工 五 工 尺# 工 合/尺# 工 五
    工 尺#/工 上 尺#* 上 老/四 上 尺# 上 老 四 老
    ::

    ::vocal
    - - - - - - - - きゆ - ぬ -
    - ふ - - - - く - - - ら -
    しゃ - - - - - - - や - - -
    ::

    ::lyrics
    一、｛今日｝《きゆ》の《ぬ》誇《ふく》らしゃや　何をにぎやなたてる　莟で居る花の　露行逢たごと
    ::

*Extrait de かぎやで風節 (Kajadifu bushi)*

- Métadonnées : `@title`, `@choshi`, `@cells_per_dan`, `@layout`, `@marker`, `@show_dots`, `@page_base`, `@speed`, `@author`,
  `@source`, `@shaku_circled`, `@shaku_sharp`, `@lyrics_size`, `@source` etc.
- Sections :
    - `::song` — morceau nommé au sein d'une compilation,
    - `::part` — partie nommée au sein d'un morceau,
    - `::tab` — tablature, 1 figure par temps. `A` = 1 noire, `A/B` = 2 croches, `A:B` = shuffle de croches, `/B` note de tête, 
      `|:` `:|` = boucle instrumentale, `(:` `:)` = boucle vocale, `' " ^ v < s` = ornements (technique de jeu),
    - `::vocal` — chant en phonétique aligné sur la tablature,
    - `::melody` — mélodie du chant alignée sur la tablature,
    - `::lyrics` — paroles complètes avec support éventuel du guide phonétique (ruby), sans alignement sur la tablature.
      Variantes : `::lyrics-kanji`, `::lyrics-ruby`, `::lyrics-kana`, `::lyrics-romaji`. `::lyrics` est un alias de `::lyrics-ruby`.
- Instructions : saut de page, saut de bloc, etc.

Détail complet : [docs/notation.md](docs/notation.md) et [docs/kkml-format.md](docs/kkml-format.md).

## Les scripts

### portama2kkml.py

Convertit un fichier **JSON [Portama](https://portama.com/)** en **KKML**.

    python3 portama2kkml.py chanson.json -o chanson.kkml
    python3 portama2kkml.py chanson.json                        # -> chanson.kkml
    cat chanson.json | python3 portama2kkml.py - > chanson.kkml

Options CLI : `-o/--output`

Gère : kandokoro simples (合, 乙, 老 etc.), kandokoro composites (下老, ロ上, イ合, 下尺, イ五 etc.), ornements (uchi-utu, kaki-utu, nuchi-utu), altérations (dièse, bémol), figures rythmiques (noire, deux croches, croche pointée + double croche, silence, demi silence + croche, croche + demi-silence), styles rythmiques (standard, hayabichi), repères de répétition (instrumental, chant), repères de respiration (koedashi, koekiri), yubii (㊀, ㊁, ㊂, ㊃), accordage relatif (`本調子`, `二揚げ`, `三下げ`, `一揚げ`, `一二揚げ`), accordage absolu (`@chogen`), hauteur de base (`@base_note`), numéro de morceau (`@musicno`), rythme (`@rhythm`), mode rythmique (`@rhythmMode`), tempo (`@speed`), autres métadonnées, transcription vocale, paroles, etc.

### kkml2svg.py

Rend un fichier **KKML** sous forme d'**un ou plusieurs fichier(s) SVG**, en appliquant les options de mise en page stockées dans les métadonnées ou forcées en ligne de commande. En option, le script peut également générer un lecteur interactif en HTML incorporant les fichiers SVG produits.

    python3 kkml2svg.py chanson.kkml -o chanson.svg
    python3 kkml2svg.py chanson.kkml                  # -> chanson.svg
    cat chanson.kkml | python3 kkml2svg.py -          # stdin -> stdout

Options CLI : `-o/--output`, `-c/--cells-per-dan`, `-l/--layout vertical|horizontal|nomura|chindami|tuto|mega`, `--kinsoku simple|strict|off`, `-F/--focus 0|n|t:x` (layout `tuto` uniquement : produit un seul fichier `<base>-focus-<n>.svg` avec un rectangle autour de la note sélectionnée), `--focus-color COULEUR`, `--events-map FICHIER.json` (produit une carte d'événements n↔t, voir [docs/kkml-format.md](docs/kkml-format.md#carte-dévénements-et-focus-kkml2svgpy)), `--player` (produit un lecteur interactif en HTML), `--samples DIR` (banque de sons de sanshin à embarquer dans le player).

Banque de sons personnelle pour le player (`--samples DIR`) : un dossier contenant `C05.mp3`, `B05.mp3`, `A05.mp3` (cordes grave/milieu/aiguë) — ce sont les positions gen05 老/中/五 (pas les cordes à vide), enregistrées en 本調子 chogen 5 aux hauteurs fixes MIDI 64/69/74 ; sans `--samples`, le player synthétise le son en Karplus-Strong. Détail du format attendu : [docs/kkml-format.md](docs/kkml-format.md).

### kkml_gui.py

Petite **interface graphique à onglets** (tkinter, bibliothèque standard) pour piloter les outils KKML sans ligne de commande, avec le journal en direct :

- onglet **kkml2svg** : choix du fichier .kkml, de la sortie, du layout, des cellules par dan, du kinsoku, et des options `--player` / `--samples` / `--focus` / `--focus-color` / `--events-map` (cocher `--player` force le layout `tuto` et la sortie `.html`) ;
- onglets **kkml2pdf** et **kkml2mid** (juste après kkml2svg) : export PDF (layout page fixe, `--engine`, `--merger`, `--keep-temp`) et MIDI (`--ppq`, `--channel`, `--speed`, instrument GM choisi dans une liste déroulante pour `--program`) ;
- onglet **KKML -> KKML** : `kkml_clean`, `kkml_beautify`, `kkml_double`, `kkml_halve`, `kkml_expand` (entrée, `-o`, `-n`) ;
- onglet **split / merge** : `kkml_split` (medley -> un .kkml par morceau) et `kkml_merge` (plusieurs .kkml -> compilation, `-t`) ;
- onglet **Portama <-> KKML** : `portama2kkml` (JSON -> KKML) et `kkml2portama` (KKML -> JSON).

    python3 kkml_gui.py

Une version **portable en un seul fichier** est générée automatiquement dans `dist/kunkunshi_gui_portable.py` par le bot GitHub (workflow `build-portable.yml`, sur chaque push sur `main`) : `python3 build_portable.py` la régénère localement. Le fichier embarque les scripts des onglets (`kkml2svg.py`, `kkml_clean.py`) et les écrit dans `%TEMP%` au lancement. `dist/` est ignoré par git localement (`git add -f` côté bot).

### kkml2pdf.py

Rend un fichier **KKML** sous forme d'un **PDF multipage**, en appelant `kkml2svg.py` (cf. ci-dessus) et en assemblant les pages produites.
Réservé aux layouts dont le format de page est fixe et prédéfini en cm :
`chindami` (23 × 15 cm), `nomura` (A4 portrait 21 × 29,7 cm), `mega` (A3 paysage 42 × 29,7 cm). 
Les layouts à taille libre `vertical` et `horizontal` de même que le layout à taille en px `tuto` sont refusés.

    python3 kkml2pdf.py chanson.kkml -o chanson.pdf
    python3 kkml2pdf.py chanson.kkml                  # -> chanson.pdf
    cat chanson.kkml | python3 kkml2pdf.py -          # stdin -> output.pdf

Options CLI : `-o/--output`, `-c/--cells-per-dan`, `-l/--layout nomura|chindami|mega`, `--engine auto|rsvg-convert|inkscape|cairosvg`, `--merger auto|pypdf|pdfunite|gs`, `--keep-temp DIR` (conserve les SVG/PDF intermédiaires).

La taille de page PDF (MediaBox) est celle du SVG en cm. Dépendances externes
optionnelles (hors *stdlib*) : un moteur SVG→PDF détecté automatiquement
(`rsvg-convert`, `inkscape`, ou module python `cairosvg`) et un outil de fusion
(`pypdf`, `pdfunite` ou `gs`). L'incorporation des polices CJK est du ressort du moteur.
Préférer le moteur `rsvg-convert` sur Mac.

### kkml2mid.py

Convertit un fichier **KKML** en **fichier MIDI standard (SMF, format 1)** : la carte d'événements de `kkml2svg.py` (layout `tuto`) sert de pivot — les boucles sont développées et chaque événement devient une note dont la hauteur vient de l'accordage du KKML (`@choshi` et `@base_note`/`@chogen`).

    python3 kkml2mid.py chanson.kkml -o chanson.mid
    python3 kkml2mid.py chanson.kkml                  # -> chanson.mid
    cat chanson.kkml | python3 kkml2mid.py - > chanson.mid   # stdin -> stdout

Fichier produit : 2 pistes — tempo (`@speed` BPM, défaut 104, 1 temps = 1 beat = 1 noire, mesure 4/4) et notes avec **program change GM n°107 Shamisen (valeur 106 en 0-based)** canal 0. PPQ 480 ticks/noire, durées = écart entre onsets (1 temps pour la dernière note), anacrouse (`/B` en tête de bloc `::tab`, t négatif) décalée pour que le 1er onset soit à tick 0, silences ignorées, accords = plusieurs note-on au même tick, ornements = vélocité 112.

Options CLI : `-o/--output`, `-c/--cells-per-dan`, `--ppq N` (défaut 480), `--program N` (0-based, défaut `106` = GM n°107 "Shamisen" ; `107` = GM n°108 "Koto"), `--channel N` (défaut 0), `--speed BPM` (surcharge `@speed`).

### kkml2portama.py

Convertit un fichier **KKML** en **JSON [Portama](https://portama.com/)** (sens inverse de `portama2kkml.py`). 
En cas de compilation (multi-chansons), le fichier passe d'abord par `kkml_split.py` car les compilations
ne sont pas supportées par Portama. Dans ce cas, un JSON Portama est produit par chanson (`<filename>-<n>.json`).

    python3 kkml2portama.py morceau.kkml               # -> morceau.json
    python3 kkml2portama.py morceau.kkml -o out/x.json
    python3 kkml2portama.py medley.kkml                # -> medley-1.json, ...
    cat morceau.kkml | python3 kkml2portama.py -       # stdin -> stdout

Gère : cellules -> paires de cellules (principale/straddle, `isSmall`), notes (PUA U+E000+),
altérations, ornements uchi-utu/kaki-utu/nuchi-utu (`'`, `^`, `"`), yubii (㊀-㊃),
accords (`note2`), silences, tenus, répétitions `|: :|` / `(: :)`, shuffle `A:B`
(1re paire : principale isSmall ; au-delà de 2 notes : WARNING, 2 premières conservées),
`::vocal` -> `allRubyData` (1 ligne par dan, 3 caractères par paire, complété d'U+3000)
+ `vocalPosMarkers` (`(`/`)` -> principale `mid`, `.(` -> straddle `mid`, `..(` -> straddle `bot`),
`::lyrics` -> `allLyricsData` (1 frame par couplet ; placeholder `歌詞を入力` sans paroles),
métadonnées (`@title` ruby -> `base[lecture]`, `@choshi`, `@speed`, `@rhythm`, `@rhythm_mode`,
`@musicno`, `@base_note` <-> `chogen`, `@cells_per_dan` -> `cellsPerDan`, `@track_count` /
`@vocal_track_count` -> `trackCount`), `orientation` forcé « landscape ».

Limites v1 (WARNING + meilleure approximation) : straddle de tête `/B` (anacrouse, non représentable
en Portama), `@track_count` instrumental non représentable, ornements hors grille (`v`, `<`),
positions des 6 sous-positions vocales réduites à 3 (perte documentée), layouts KKML ignorés.
Round-trip vérifié : `portama2kkml` -> `kkml2portama` redonne score + métadonnées identiques
(sur les 12 JSON du dépôt, après normalisation des cellules vides terminales).

Options CLI : `-o/--output`

### kkml_clean.py

**Normalise** un fichier KKML sous sa forme canonique. 
(idempotent : `clean(clean(x)) == clean(x)`) :

    python3 kkml_clean.py dirty.kkml                      # réécrit le fichier en place
    python3 kkml_clean.py -n dirty.kkml                   # mode test (dry run)
    python3 kkml_clean.py -n -o clean.kkml dirty.kkml     # écrit dans un autre morceau

Options CLI : `-n/--dry-run`, `-o/--output`

### kkml_beautify.py

**Embellit** un fichier KKML pour l'édition en **chasse fixe** : dans les sections `::tab`, `::vocal` et `::melody`, les tokens sont d'abord normalisés (comme dans `kkml_clean.py`) puis complétés d'espaces pour que les débuts de chaque cellule soient alignés en colonnes. Le reste du fichier est inchangé. Idempotent, sans impact sur les rendus et exports.

    python3 kkml_beautify.py morceau.kkml                  # réécrit le fichier en place
    python3 kkml_beautify.py -n morceau.kkml               # mode test (dry run)
    python3 kkml_beautify.py -n -o beau.kkml m.kkml

Options CLI : `-n/--dry-run`, `-o/--output`

### kkml_double.py / kkml_halve.py

**Déforme temporellement** un fichier KKML en utilisant le moteur commun `kkml_timewarp.py` :

- `kkml_double.py` : croches → noires, toutes les durées ×2 en temps (`A` → `A .`,
  `A/B` → `A B`, `A:B` → `A -/B`), `::vocal` réaligné, `@speed` ×2 ; si `@rhythm` et `@rhythm_mode`
  sont définis à 50 alors ils passent à 100, sinon inchangés.
- `kkml_halve.py` (inverse de `kkml_double.py`) : noires → croches, durées ÷2 (`A B` → `A/B`,
  `A/B C/D` → `A:B:C:D`), `::vocal` réaligné, `@speed` ÷2 ; si `@rhythm` et `@rhythm_mode`
  sont définis à 100 alors ils passent à 50, sinon inchangés. 
  Opération pas toujours possible : si la fusion conduit à une granularité non supportée (offsets hors grille intra-case
  `0, 0,25, 0,5, 0,75`, ex. hayabiki `A:B` 0,75 → 0,375), WARNING + paire laissée telle quelle.

Dans les deux cas la **durée absolue est conservée** (`@speed` ajusté ; inséré avec le
défaut 104 BPM × facteur s'il est absent). Case vide `-` (0 temps) et straddle de tête
`/B` (anacrouse) : conservés tels quels (WARNING pour le straddle). Le reste du fichier
(`::lyrics`, métadonnées, commentaires) est inchangé, ligne par ligne.

    python3 kkml_double.py morceau.kkml                # réécrit le fichier en place
    python3 kkml_double.py -n morceau.kkml             # mode test (dry run)
    python3 kkml_double.py -n -o double.kkml m.kkml
    python3 kkml_halve.py -n -o mita.kkml m.kkml

Options CLI : `-n/--dry-run`, `-o/--output`

### kkml_expand.py

**Développe** un fichier KKML (boucles complètement déroulées), en utilisant le même
moteur que le player (`expand_playback` + carte des contrôles B2) appliqué aux **cases** de chaque
bloc `::tab` : boucle instrumentale `|: ... :|` = corps × `passes` (défaut 2, `@track_count`) puis on
continue ; boucle vocale `(: ... :)` = × nombre de couplets de la section hors hayashi (défaut 1,
`@vocal_track_count`). Le bloc `::vocal` attenant est déroulé en même temps ; les marqueurs de boucle
sont retirés des tokens émis (un pur marqueur devient un tenu `.` qui garde le temps) ; case vide `-`
rattachée à sa case précédente ; straddle de tête `/B` conservé. Le reste du fichier (métadonnées —
`@speed` inchangé, la durée absolue croît, c'est le but — `::lyrics`, `::song`, commentaires) est
conservé tel quel. Sans boucle : texte inchangé (INFO). Note : expansion au niveau des cases, donc une
sous-partie à cheval (gobu `A/B`) de la case de fin de boucle est répétée à chaque passage — comme dans
le player (niveau événements) : la case de fin [t_end, t_end+1[ est incluse en entier dans chaque passage.

    python3 kkml_expand.py morceau.kkml                  # réécrit le fichier en place
    python3 kkml_expand.py -n morceau.kkml               # mode test (dry run)
    python3 kkml_expand.py -n -o developpe.kkml m.kkml

Options CLI : `-n/--dry-run`, `-o/--output`

### kkml_split.py

**Sépare** une compilation KKML en **un fichier KKML par morceau**.

- les métadonnées sont copiées en en-tête de chaque fichier ; leur ordre est conservé ;
- le label de `::song` devient le `@title` du fichier produit ;
- un fichier sans `::song` est laissé inchangé ;
- les lignes vides de fin de morceau sont supprimées (forme canonique).

    python3 kkml_split.py medley.kkml                  # -> medley-1.kkml, medley-2.kkml, ...
    python3 kkml_split.py medley.kkml -o out/base      # -> out/base-1.kkml, ...
    python3 kkml_split.py -n medley.kkml               # mode test : affiche les morceaux sur stdout

Options CLI : `-n/--dry-run`, `-o/--output`

### kkml_merge.py

**Fusionne** plusieurs morceaux KKML en une **compilation KKML** (inverse de `kkml_split.py`) : 
chaque fichier devient un morceau `::song <label>` (label = `@title` du fichier, ou son nom de fichier sans
extension sans `@title`). En-tête commun = métadonnées du 1er fichier, ordre conservé (même clé, valeurs différentes
→ WARNING, le 1er fichier fait foi) ; `-t` donne un `@title` à la compilation elle-même.

    python3 kkml_merge.py m1.kkml m2.kkml                  # -> stdout
    python3 kkml_merge.py -o medley.kkml m1.kkml m2.kkml
    python3 kkml_merge.py -t "Mon medley" -o out.kkml *.kkml

Options CLI : `-o/--output`, `-t/--title`

Round-trip **byte-identique sur fichiers canoniques** (`kkml_clean.py`) : `kkml_merge(kkml_split(c))` == c
(avec `-t` = `@title` de la compilation) et `kkml_split(kkml_merge(parts))` == parts — vérifié sur
`samples/kkml/園田エイサーメドレー（PSC版）.kkml` (10 parts), en API et en CLI ; sur fichier non canonique,
égalité à lignes vides près.

## Documentation

- [docs/kkml-format.md](docs/kkml-format.md) — syntaxe et règles du format KKML
- [docs/notation.md](docs/notation.md) — notation musicale kunkunshi (positions, modes rythmiques, technique, vocal etc.)
- [docs/portama-format.md](docs/portama-format.md) — description du format JSON Portama
- [docs/svg-layout.md](docs/svg-layout.md) — description des mises en page SVG (dimensions, constantes, etc.)

La roadmap du projet et le contexte technique pour contributeurs/agents IA sont dans [AGENTS.md](AGENTS.md). Les agents IA écrivent exclusivement dans ce fichier.

## Echantillons de fichiers

### Matériel de référence et de démonstration
- [samples/kkml/](samples/kkml/) — fichiers KKML de référence : de **chansons/compilations réelles uniquement**, en forme canonique.
- [samples/portama-json/](samples/portama-json/) — fichiers Portama bruts en JSON de **chansons réelles uniquement**.

### Matériel de test
- [tests/fixtures/dirty/](tests/fixtures/dirty/) — fichiers originaux KKML « salis » pour les besoins des tests.
- [tests/fixtures/synthetic/](tests/fixtures/synthetic/) — fichiers synthétiques KKML construits pour les besoins des tests.
- [tests/fixtures/portama/](tests/fixtures/portama/) — fichiers synthétiques Portama construits pour les besoins des tests.
- [samples/portama-pdf/](samples/portama-pdf/) — fichiers Portama de chansons réelles rendus au format PDF
- [samples/svg/](samples/svg/) — rendus SVG de référence

TODO: à réordonner (échantillons destinés aux utilisateurs humains, *golden* tout au long des pipelines, etc.)
