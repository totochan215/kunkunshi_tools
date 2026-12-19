# Référence du format KKML

Le KKML (Kunkunshi Markup Language) est un format texte destiné à l'encodage informatique des tablatures Kunkunshi. L'objectif est de proposer une alternative au format JSON de Portama, qui réponde aux défis suivants :
- Simple et visuel,
- Facile à saisir à l'aide d'un éditeur de texte,
- Non dépendant de polices spécifiques (une police japonaise compatible UTF-8 suffit),
- Un musicien doit pouvoir exécuter le morceau en ayant le fichier KKML brut (non rendu) sous les yeux.

Par ailleurs, KKML tente de combler des certains manques inhérents au format JSON de Portama : support de positions étendues manquantes, de figures rythmiques non prises en charge, plus grande flexibilité dans le positionnement des syllabes vocales, variété des styles de mise en page, support de compilations, de parties de morceaux, possibilité d'opérations sur les fichiers telles que fusions, division, expansion des boucles, etc.

En développant KKML et ses outils, nous espérons rendre l'édition de tablatures Kunkunshi accessible à tous !

## Format source

KKML se base sur le format texte brut encodé en UTF-8, sans utilisation des extensions PUA (private use area).

## Structure générale

```
# commentaire (ignoré)
@meta valeur
@cells_per_dan 12

::compilation
<précisions sur le contenu d'une compilation>
@meta valeur
@name ma_compilation
::

::song
<précisions sur le contenu d'un morceau>
@meta valeur
@name mon_morceau
::

::part
<précisions sur le contenu d'une partie de morceau (mouvement)>
@meta valeur
@name ma_partie
::

::tab
<tablature sous forme de cellules représentant des temps, séparées par des espaces.
Au sein de chaque cellule, figures représentant des notes, leurs altérations et leurs
techniques de jeu. Ajout possible de boucles instrumentales ou vocales. 
Commandes de saut de bloc ou de page supportées.>
::

::vocal
<placement du chant sur les temps de la tablature : découpage en syllabes,
les points `.` et syllabes subdivisent chaque temps en parts égales. Chaque ligne de
::vocal correspond à la ligne de ::tab de même index. Ajout possible de marques de
début et de fin du chant.>
::

::melody
<mélodie de du chant alignée sur vocal::, en utilisant le même système de notation
musicale que la tablature. Système inspiré des ouvrages Nomura-ryu.>
::

::lyrics
<paroles en texte libre organisées par couplets, indépendamment des temps. 
Ruby supporté. Commandes de saut de ligne, couplet, bloc ou page supportées.>
::

```

Le fichier est composé d'un en-tête, de sections thématiques, de métadonnées, et de commandes. L'ordre n'est pas imposé. Les sections ne peuvent pas être imbriquées.

Les lignes précédées du symbole \# (commentaire) sont ignorées.

## Métadonnées

| Clé              | Défaut     | Description                       |
|------------------|------------|-----------------------------------|
| `@format`        | `KKML`     | Format de fichier                 |
| `@version`       | 0.1        | Numéro de version du format       |
| `@title`         | —          | Titre du morceau *(ruby supporté)*|
| `@genre`         | —          | Genre musical *(ruby supporté)*   |
| `@author`        | —          | Auteur du morceau *(ruby supporté)*|
| `@composer`      | —          | Compositeur *(ruby supporté)*     |
| `@lyricist`      | —          | Parolier *(ruby supporté)*        |
| `@origin`        | —          | Origine *(ruby supporté)*         |
| `@source`        | —          | Source de la version du morceau (recueil Chindami Kunkunshi, recueil Nomura-Ryu, site web, production personnelle, etc.). Texte libre.|
| `@copyright`     | —          | Précisions sur les droits de propriété intellectuelle. Texte libre. TODO: |
| `@comment`       | —          | Commentaire. Texte libre.        |
| `@choshi`        | `本調子`    | Accordage relatif. `本調子` : honchoushi, `二揚げ` : niage, `三下げ` : sansage, `一二揚げ` : ichiniage, `一揚げ`: ichisage. |
| `@base_note`     | `C3`       | Note de base : hauteur de la position 合 (accordages 本調子, 二揚げ, 三下げ) ou 合 + 1 ton (accordages 一揚げ, 一二揚げ). **Esclave de `@chogen`** : utilisé si `@chogen` est absent. `@chogen` = `5` équivaut à `@base_note` = `C3`. En cas d'incohérence : WARNING + `@chogen` retenu. `@chogen` est déduit à l'export Portama (`chogen` = midi − 55). |
| `@layout`        | `vertical` | Modèle de mise en page : `vertical`, `horizontal`, `nomura`, `chindami`, `tuto` ou `mega` (voir [svg-layout.md](svg-layout.md)) |
| `@page_base`     | `1`        | Numéro affiché sur la 1ère page (layouts à page fixe `nomura`/`chindami`/`mega`. Les pages suivantes s'incrémentent automatiquement. Entier >= 1 |
| `@tuto_page_size` | `1280x720` | Layout `tuto` uniquement : dimensions de la page en pixels (`LxH`) ; chaque page SVG fait exactement LxH. *Ancien nom `@tuto_block` accepté (alias).* |
| `@dans_per_block` | défaut du layout | Nombre de *dans* par bloc : surcharge le champ `dans_per_block` du `LayoutSpec` du layout courant — effectif en `mega` (défaut 32 ; 2 blocs/page A3, donc 64 dans/page par défaut, la largeur des cases s'adapte). La capacité de page dérivée (`tab_blocks × dans_per_block`) suit la valeur effective. Globale au fichier. |
| `@cells_per_dan` | —          | Nombre de cellules par *dan*. Utilisé par `kkml_clean.py` comme indice de repli pour ::tab, ::vocal et ::melody. Surcharge les valeurs par défaut des mises en page `vertical` et `horizontal` (défaut `12`) et `tuto` (défaut `8`), mais pas celles de `chindami`, `nomura` et `mega`, qui sont structurelles (`12`). `-c n` en CLI. *Ancien nom `@cols` accepté mais non canonique.* |
| `@marker`        | `on`       | Active/désactive les colonnes/lignes de marker : `on` : activé, `off`, désactivé. Certaines mises en pages surchargent cette valeur. |
| `@show_dots`     | `off`      | Affiche ou masque les points de positionnement des syllabes : `on` = affichés, `off` = masqués. Les syllabes conservent leur position dans tous les cas (le point occupe toujours sa sous-partie de case). |
| `@font_style`    | `mincho`   | Police de rendu : `mincho` (Hiragino Mincho ProN, YuMincho, MS PMincho, Noto Serif CJK JP) ou `gothic` (Hiragino Kaku Gothic ProN, Yu Gothic, Meiryo, MS Gothic, Noto Sans CJK JP). La police réelle dépend du système qui affiche le SVG ou qui créée le PDF. |
| `@shaku_circled` | `off`      | Rend les 尺 entourés d'un cercle : `on` : activé, `off` : désactivé      |
| `@shaku_sharp`   | `off`      | Rend les 尺♯ accompagnés du symbole ♯ : `on` : activé, `off` : désactivé |
| `@alt_pos`       | `right`    | Position des altérations ♯/♭ (toutes formes, y compris non canoniques `#`, `b`, `＃` normalisées) : `right` = à droite du kandokoro (défaut, haut-droite), `left` = à gauche (haut-gauche, symétrique) |
| `@lyrics_size`   | `medium`   | Taille de police des couplets : `small` : 50%, `medium` : 75%, `big` : 100% de la taille de base |
| `@lyr_blocks`    | `1`        | Nombre de **blocs de paroles** par page (unique à l'échelle d'une chanson ; peut varier d'une chanson à l'autre d'une compilation). Défaut du layout (`lyr_blocks`), plafonné à `lyr_blocks_max`. |
| `@kinsoku`       | `simple`   | Kinsoku (禁則処理, [JLREQ W3C](https://www.w3.org/TR/jlreq/)) au repli des paroles `::lyrics` quand une ligne est coupée au caractère (layout `chindami`) : `simple` = 行頭禁則 avec追い出し (fermetures, ponctuation 、。，・：；, 々〻, ー, petits kana) + 行末禁則 (ouvrantes), `strict` = ajoute ！？ en tête de ligne, `off` = coupe au caractère (comportement historique). En vertical, tête de ligne 行頭 = haut de la pile, fin de ligne 行末 = bas : le追い出し fait descendre le caractère interdit en fin de ligne courante, qui s'allonge d'une unité (ce n'est PAS un ぶら下げ組, non implémenté). Défaut `simple`, sauf `nomura` (`off` : pas de repli des paroles au caractère). `--kinsoku` en CLI. |
| `@text_color`    | défaut du layout | Couleur du texte, format HTML (`#rgb`, `#rrggbb` ou nom CSS, ex. `red`). Surcharge le défaut de la mise en page. |
| `@frame_color`   | défaut du layout | Couleur du filet de cadre de page, format HTML. |
| `@frame_width`   | défaut du layout | Épaisseur du filet de cadre, en pt (nombre positif ou nul). `0` : cadre non affiché. |
| `@cell_color`    | défaut du layout | Couleur des cases et de la bande marker, format HTML. |
| `@cell_width`    | défaut du layout | Épaisseur des filets de cases, en pt. |
| `@arrow_color`   | défaut du layout | Couleur des flèches de répétition (boucle instrumentale, boucle vocale) et des symboles vocaux (koedashi, koekiri), format HTML. |
| `@arrow_width`   | défaut du layout | Épaisseur des flèches de boucles, en pt. |
| `@rep_fill`      | `off`      | Remplissage des flèches de répétition instrumentale. `on` : remplies (couleur `@arrow_color`), `off` : creuses. |
| `@vrep_fill`     | `off`      | Remplissage des disques de répétition vocale. `on` : remplis (couleur `@arrow_color`), `off` : creux. |
| `@circle_width`  | défaut du layout | Épaisseur du cercle des 尺 (`@shaku_circled on`), nombre positif (pt). |
| `@ruby_size`     | `50`       | Taille de police du ruby, en % de la taille de police. **Non utilisé à ce jour** (50 gravé en dur) |
| `@musicno`       | —          | Numéro de morceau (champ Portama `musicno`, entier). Valeur stockée telle quelle ; affichée en layout `chindami` (tronquée mod 1000 si > 999) |
| `@chogen`        | `5`        | Accordage absolu (champ Portama `chogen`, chaîne, ex. `"5"`). Valeur stockée telle quelle. **Maître** pour les hauteurs : `midi = 55 + chogen` (`chogen = 5` ⇔ `C3` = 60, unité = demi-ton — validé 2026-12-01, cf. main.js Portama) ; `@base_note` esclave, utilisé si `@chogen` absent. |
| `@speed`         | 104        | Tempo en BPM. |
| `@rhythm`        | —          | Rythme (champ Portama `rhythm`, chaîne). Valeur stockée telle quelle          |
| `@rhythm_mode`   | —          | Mode rythmique (champ Portama `rhythmMode`, chaîne). Valeur stockée telle quelle |
| `@track_count`   | `2`        |  Nombre de passages de la boucle instrumentale (inspiré du champ Portama `trackCount`). **Portée hiérarchique** : peut aussi être placée dans un bloc `::song` — elle surcharge alors la valeur globale pour ce morceau seul. |
| `@vocal_track_count` | nb de couplets | Nombre de passages de la boucle vocale ; défaut : nombre de couplets de la section (hors hayashi), 1 si aucun couplet saisi dans ::lyrics ::. **Portée hiérarchique** comme `@track_count` (dans `::song`). |

Ces 10 attributs de design sont définis dans chaque mise en page (champs `text_color`, `frame_color`, `frame_width`, `cell_color`, `cell_width`, `arrow_color`, `arrow_width`, `rep_fill`, `vrep_fill`, `circle_width` du `LayoutSpec` de `kkml2svg.py`) ; la métadonnée KKML correspondante surcharge le défaut du layout. Une valeur invalide (couleur non HTML, épaisseur non positive, `rep_fill`/`vrep_fill` autre que `on`/`off`) est ignorée avec un `AVERTISSEMENT` et le défaut du layout s'applique. Chindami : `cell_width = arrow_width = 0.4` (filets 0,4 pt), `rep_fill = on` par défaut (flèches instrumentales pleines : seule la tête est remplie, la queue en L du path porte `fill="none"`), `vrep_fill = off` (disques vocaux creux), `circle_width = 0.5` (cercles de 尺).

Toutes les métadonnées sont optionnelles. L'ordre est sans importance. Les métadonnées peuvent être localisées à tout début de ligne. Toute métadonnée située en dehors des sections a une portée *globale* (elle  s'applique à l'ensemble du fichier). Toute métadonnée située à l'intérieur d'une section a une portée *locale* (elle s'applique uniquement à la section en question et à ses enfants.)

En cas de doublon, la section enfant prime sur la section parent, et la section parent prime sur le fichier. la première occurrence au sein d'un même niveau prime sur les autres occurrences.

Les mises en page et/ou la ligne de commande peuvent surcharger certaines métadonnées, qui sont alors ignorées. Les surcharges sont *globales* par construction.

## Sections

### Compilation nommée
`::compilation` 

`@title` my_compilation : nom de la compilation.

`::` ferme la section courante.
### Métadonnées locales d'un morceau/partie
Dans un bloc `::song` ou `::part`, les lignes `@clé valeur` en tête de bloc sont des métadonnées **locales** : elles s'appliquent à la section et à ses enfants (hiérarchique) ; un morceau sans méta locale retombe sur la valeur globale du fichier. Exemple :

```
::song Morceau 1
@rhythm 50
@rhythm_mode 50
::tab
...
::

::song Morceau 2
@rhythm 0
::tab
...
::
```

Le player applique `@rhythm`/`@rhythm_mode` **par morceau** sur la séquence expansée (agogic : mode `50` = long/court dans chaque temps, `100` = sur 2 temps ; ratio long:court = L:(1−L) avec L = 0,5 + 0,25×rhythm/100, défaut 50 → 5:3 ; durée totale invariante). Le rendu SVG, lui, rend le KKML tel quel (pas de conversion implicite). **Sont aussi à portée hiérarchique** : `@track_count` / `@vocal_track_count` (passages des boucles instrumentale/vocale — appliqués par le player, `--events-map` et le MIDI). **Restent globales au fichier** (dans un bloc = avertissement, ignorées) : `@choshi` (décision 2026-12-09), `@speed`, et toutes les métadonnées de mise en page/design (`@layout`, `@cells_per_dan`, couleurs, `@alt_pos`…).

**Sauts avant section** (2026-12-12) : `@page_break_before on|off` et `@block_break_before on|off` sont des métadonnées **strictement locales** de `::song`/`::part` (refusées au niveau global du fichier = avertissement ; valeur autre que `on`/`off` = avertissement, `off`). `on` force un **saut de page** / de **bloc avant la section**, même si la page/bloc courant n'est pas plein — le saut s'ajoute au flux automatique. **Pas d'héritage** : la valeur est lue directement sur le bloc (un `::part` ne reprend pas celle du `::song` englobant). Les deux actives ensemble = avertissement, seul le saut de page est appliqué. Effet par layout : nomura/chindami/tuto (1 bloc = 1 page) les deux valent « nouvelle page » ; mega distingue bloc (2 blocs/page) et page ; en layouts libres (vertical/horizontal), `@page_break_before` produit un **fichier SVG suivant** (même sans pagination `page_dans`) et `@block_break_before` un **nouveau bloc** — à gauche du précédent en vertical (ordre de lecture droite→gauche), en-dessous en horizontal, avec une marge interbloc de 30 pt. `kkml_clean` les conserve ; `kkml_split` ne les promeut pas (un saut avant le seul morceau d'un fichier individuel n'a pas de sens).

### Morceau nommé
`::song` (sous-section de `::compilation`).

`@title` my_song : nom du morceau.

`::` ferme la section courante.

### Partie de morceau nommée (mouvement)
`::part` — partie d'un morceau (sous-section de `::song`).

`@title` my_part : nom de la partie.

`::` ferme la section courante.

### Tablature
`::tab` — section de tablature, organisée en temps (figures), séparés par des espaces.
**Boucle vocale** : `(:` en début de token, `:)` en fin (ex. `(:合`, `中:)`), rendue comme marqueur de boucle dans la colonne marker. **Désambiguation** : les marqueurs de boucle (`|:`, `:|`, `(:`, `:)`) ne figurent QUE dans `::tab` ; les koedashi/koekiri (`(`, `)`) ne figurent QUE dans `::vocal`. Un `( )` dans `::tab` est ignoré avec un avertissement ; une boucle dans `::vocal` est ignorée avec un avertissement. Les sauts de lignes sont interprétés comme des espaces, ainsi les lignes ne correspondent pas obligatoirement aux dans de la mise en page.

`::` ferme la section courante.

### Alignement du chant
`::vocal` — chant syllabique aligné sur les temps de la tablature : un mot (séparé par des espaces) = une syllabe, les points `.` subdivisent le temps en parts égales. En mise en page verticale (`vertical`, `chindami`, `mega`), une syllabe en deux parties (grand kana + petit kana, ex. `ちゅ`) est rendue avec le petit kana tassé à droite du grand, à la même taille de police (le glyphe petit kana est nativement plus petit dans le cadratin : グヮ vs グワ — conforme JLREQ cl-11) ; `nomura`, `horizontal` et `tuto` ne changent pas. Chaque ligne de `::vocal` correspond à la ligne de `::tab` de même index (la syllabe i reste alignée sur la note i ; une ligne de chant plus courte est complétée par des cases vides). Un token `ー`/`ｰ`/`－` ISOLÉ vaut case vide ; collé à une syllabe (ex. `よー`) il reste la voyelle longue. Un choonpu isolé **littéral** (voyelle longue seule dans une case, ex. 唐船ドーイ) s'écrit échappé : `\ー` (antislash + `ー` ; variantes `ｰ` `－` acceptées, normalisées en `\ー`) — jamais pris pour une case vide, rendu `ー` (tourné à 90° en vertical, à plat en horizontal). Les `(` / `)` (koedashi/koekiri) sont rendues `○` / `□` dans la case, alignées sur la sous-partie (syllabe ou point `.`, même non affiché) à laquelle la borne est rattachée : `(` → élément juste après, `)` → élément juste avant (toutes les mises en page sauf `tuto`) ; en layout `horizontal`, alignées en y sur la centerline du tiers inférieur de la case. **Désambiguation** : `(` / `)` (koedashi/koekiri) ne figurent QUE dans `::vocal` ; les boucles `|: :| (: :) |( )|` y sont ignorées avec avertissement (réservées à `::tab`). Les anciennes sections `::tab-lyrics` et `::tab-vocals` sont des alias dépréciés de `::vocal` (acceptés avec une info stderr).

`::` ferme la section courante.

### Mélodie du chant

`::melody` — mélodie du chant, alignée sur `::vocal` (mêmes règles d'alignement :
aplatissement avec padding par ligne de `::tab`). 1 kandokoro par syllabe ; liste étendue
autorisée (positions de base, `下`, suffixes d'ornement/altération — dont les kandokoro
de chant de hauteur inférieure à 合) ; tout autre caractère → WARNING au parsing.
PAS de koedashi/koekiri `(` `)` dans `::melody` (WARNING + retirés).
Rendu : **layout `nomura` uniquement** pour l'instant — la colonne marker est divisée
en 3 tiers : `::vocal` dans le tiers GAUCHE, `::melody` dans le tiers DROIT (3e tiers),
centré horizontalement sur le milieu de son tiers et verticalement sur la syllabe
`::vocal` correspondante ; le tiers central est réservé à un futur codage de la technique de chant.

`::` ferme la section courante.

### Paroles
`::lyrics` — section de paroles, divisé en couplets. Séparateurs de couplets : ligne vide, OU marqueur de couplet en début de ligne (voir ci-dessous) — un marqueur force le changement de couplet même sans ligne vide, et donc un saut de ligne en layout vertical (nouvelle ligne 行, avance de ligne 行送り horizontale droite→gauche). Chaque caractère `|`, où qu'il soit dans la ligne source, ferme la ligne (行) courante et en ouvre une suivante ; `||` ferme la ligne et insère en plus une ligne blanche avant le contenu suivant. Une ligne source sans aucun `|` s'enchaîne dans la ligne courante (les segments se suivent sur la même ligne, 1 espace). Les espaces autour du `|` (simple ou pleine chasse, ex. `phrase|　奥ぬ…` ou `phrase | suite`) sont du formatage visuel du KKML brut et sont ignorés au rendu — `|` suivi d'espaces s'interprète comme `|` seul. Marqueurs de début de couplet reconnus :
  - `⚪︎` `⚫︎` `○` `●` `・` ou `、` — marqueur générique.
  - `一、` `二、` `三、` etc. — numéro de couplet (numéraux CJK + virgule japonaise pleine largeur `、`). 
  - `①` `②` `③` … jusqu'à `⑳` (U+2460–U+2473) — numéro de couplet (virgule `、` facultative après, ex. `①、`). 
  - `女` `男` `男女` suivis de `、` (virgule pleine chasse, ex. `女、`) ou d'un espace (ex. `女　`) — couplet chanté par les femmes `女`, les hommes `男` ou les deux `男女`. 
    Plusieurs types de couplets peuvent être mélangés dans un même morceau.

Variantes phonétiques des paroles : `::lyrics-kanji`, `::lyrics-ruby`, `::lyrics-romaji`, `::lyrics-kana` —
  pour les chansons dont on conserve plusieurs versions phonétiques (par ex. une en kanji pour les japonais,
  une en romaji pour les étrangers). Toutes ces variantes partagent la grammaire et le rendu de `::lyrics`
  (couplets, lignes `|`/`||`, rubys). `::lyrics` est un alias de `::lyrics-ruby` : kanji avec support des rubys.
  `::lyrics-kanji` désigne une version en kanjis seuls (sans rubys), `::lyrics-kana` une transcription en kanas,
  `::lyrics-romaji` une romanisation.

`::` ferme la section courante.

## Commandes

### Saut de bloc
`::block` : ferme le bloc de tablature courant et passe au bloc suivant ; le bloc sauté est rempli de *dans* vides jusqu'à son nombre de *dans* prévus (`dans_per_block`).

NB: actuellement supporté uniquement par le layout `mega`.

TODO: permettre de tronquer les blocs sur demande lors des sauts.

### Saut de page
`::page` : ferme la page courante et passe à la page suivante. Le ou les bloc(s) de tablatures de la page en cours sont complétés de *dans* vides à concurrence de leur nombre de *dans* prévus (`dans_per_block`).

NB: actuellement supporté uniquement par le layout `mega`.

TODO: permettre de tronquer les pages et blocs sur demande lors des sauts.

## Ruby

Le ruby (furigana) est un guide phonétique placé à droite du texte de base en écriture verticale, ou au-dessus en écriture horizontale. Il permet de préciser la lecture des caractères kanji ou kana, ce qui est particulièrement utile dans les langues Ryukyu, car leurs lectures dévient fréquemment du japonais standard, y compris les lectures de kanas dans certains cas (ex. の pouvant être lu ぬ). Même en japonais standard, le ruby reste utile pour les musiciens peu à l'aise avec la lecture des kanjis et/ou dans le cas des kanjis rares.

Trois syntaxes sont possibles pour encoder les rubys en KKML :

| Syntaxe          | Type       | Description | Exemple |
|------------------|------------|-------------|---------|
| ` X《a》`        | Mono-ruby   | Le dernier caractère avant `《》` est la base | ` 安《あ》` → 安+あ |
| `｛XYZ｝《abc》`  | Group-ruby  | Le texte entre `｛｝` est la base groupée | `｛安里屋｝《あさとや》` → 安里屋+あさとや |
| `｛X《a》Y《b》｝` | Jukugo-ruby | Groupe avec annotations individuelles | `｛安《あ》里《さと》屋《や》｝` → 安+あ, 里+さと, 屋+や |

Détails :
- `《》` (U+300A / U+300B) = chevrons japonais pleine largeur, délimitent l'annotation
- `｛｝` (U+FF5B / U+FF5D) = accolades pleine largeur, délimitent le groupe de base
- En mono-ruby sans `｛｝`, seul le caractère placé immédiatement avant `《》` est annoté. Le texte précédent est rendu sans ruby.
- Échappement : `\《` `\》` `\｛` `\｝` (antislash + délimiteur) produisent le caractère littéral, non interprété comme ruby/groupe (ex. `x\《y》` affiche `x《y》` sans ruby). L'antislash n'est retiré que devant ces 4 caractères ; ailleurs il reste littéral. Valable dans les métadonnées et les paroles.
- En KKML, le ruby peut être utilisé dans les métadonnées affichées `@title` `@author`, `@composer`, `@lyricist`, `@origin`, `@genre` ainsi que dans les sections `::lyrics` (et ses variantes `::lyrics-kanji` `::lyrics-ruby` `::lyrics-kana` et `::lyrics-romaji`). Il n'est pas utilisable pour les autres métadonnées et sections. En particulier, `::tab` est basé sur une syntaxe qui ne doit pas être altérée par un ruby,  et `::vocal` est par construction déjà écrit en phonétique.

### Liens hypertexte
- Les liens hypertextes sont encodés en syntaxe Markdown : `[label](url)` — seul le `label` est affiché, rendu cliquable (`<a xlink:href="url">`) dans le format SVG. 
- Ils peuvent figurer notamment dans les valeurs des métadonnées typées en texte (`@title`, `@author`, `@composer`, `@lyricist`, `@origin`, `@genre`, `@copyright` etc.). Ex. `@source [Portama](https://exemple.jp/)`.
- Le `label` peut contenir du ruby (`《》` `｛｝`) ; l'`url` ne doit pas contenir de parenthèses ni ruby et n'est jamais affichée.
- `\[` et `\]` produisent un crochet littéral (pour écrire `[x](y)` en clair).
- Les liens ne sont PAS interprétés au sein des sections `::tab`, `::vocal` et `::melody`, sauf s'ils figurent dans
la valeur d'une métadonnée.
- Leur usage au sein de la section `::lyrics` hors valeur des métadonnées est possible, mais à envisager avec précaution.

## Cellules de tablature

Chaque cellule de tablature correspond à un temps. Les tablatures Kunkunshi ignorent la notion de mesure (regroupement de temps tels que 3/4 ou 4/4).

Séparateurs à l'intérieur d'une figure (dans une cellule) :

| Séparateurs  | Figure rythmique                        | Exemple              |
|--------------|-----------------------------------------|----------------------|
| (sans objet) | Une noire                               | `合`                  |
| `/`          | Deux croches                            | `合/工`               |
| `//`         | Quatre doubles croches                  | `合//工//中//上`       |
| `/` `//`     | Une croche et deux double croches       | `合/工//中`           |
| `//` `/`     | Deux double croches et une croche       | `合//工/中`           |
| `/` avec `-` à gauche | Note à cheval seule (pas de note principale)  | `-/合` |
| `/` en tête de bloc   | Note de tête (anacrouse)                      | `/六`  |
| `:`          | Shuffle (ハネ) (agogique long/court) de croches. | `合:工` |
| `::`         | Shuffle inversé (agogique court/long) de croches. | `合::工`              |
| `+` `=` `-`  | Accord (notes simultanées, max 3) — `+` canonique, `=` et `-` variantes acceptées | `四+工`, `四=工` ou `合+四+工` |
| (aucun)      | Position étendue, altération, etc.      | `下老`, `イ尺`, `尺♯`… |

Suffixes accolés à la note (techniques de jeu `souhou`, doigtés `yubii`) : voir [notation.md](notation.md). En particulier, les doigtés se notent ㊀㊁㊂㊃ (U+3280-U+3283) en suffixe de la note (ex. `合㊀`) — jamais seuls dans une case (confusion avec le silence ◯).

TODO: risque de collision entre :: et la fin de section.

En cas de figure non reconnue (ni position, ni séparateur, ex. `合工尺`), le convertisseur émet une alerte sur stderr (une seule fois par figure unique) et applique un rendu dégradé — les 3 premiers caractères au maximum, condensés en largeur comme `イ中` (2 caractères) ou `イ下尺` (3 caractères). L'ancien comportement « ornement » (empilement vertical de tous les caractères) est déprécié : il n'a pas de sémantique musicale (les kanji empilés réels sont des croches `A/B`, du hayabiki `A:B` ou des accords `A+B`, chacun ayant son séparateur).

Boucle vocale `(: ... :)` — répétition du chant (section reprise au chant/à la piste suivante, mécanique Portama `vocalRepStart/End`). Contrairement aux suffixes `(` `)` 声だし/声切り, les marqueurs `(:` `:)` ne sont pas attachés à une note et peuvent occuper une case vide. **Les anciens marqueurs autonomes `|(` / `)|` ont été supprimés le 2026-12-10** : ils ne sont plus reconnus (WARNING « token non reconnu »).

Rendu : les marqueurs `(:` et `:)` vivent dans la colonne marker (comme les flèches de `|:` / `:|`) — les kanjis de notes ne sont JAMAIS décalés, le contenu de la case est rendu centré normalement.

Composition : le marqueur partage librement sa case avec du contenu, rendu centré sans décalage. Exemples : `(:中` = début de boucle vocale + 中 ; `中:)` = 中 + fin de boucle vocale.

| `ー` `ｰ` `－` (symbole isolé) | `-` | case vide (dans `::tab` comme dans `::vocal`). Un ー collé à un kanji (ex. `中ー`) reste une figure non reconnue dans `::tab` ; dans `::vocal`/`::lyrics` collé à une syllabe il reste la voyelle longue, on ne devine pas l'intention |

L'espace séparateur entre une clé de métadonnée et sa valeur est lui aussi toléré absent : `@title｛安波節｝《あはぶし》` (sans espace après `@title`) est reconnu comme `@title ｛安波節｝…`, avec une info stderr par clé concernée.

Les espaces multiples et l'espace pleine chasse `　` (U+3000) sont de toute façon des séparateurs de figures valides. Dans les sections `::lyrics`, `｜` (U+FF5C) est normalisé en `|` — les sauts de ligne (`|` / `‖`) et séparateurs de couplets s'écrivent indifféremment en simple ou double largeur. Dans `::vocal`, un token `ー`/`ｰ`/`－` ISOLÉ est normalisé en `-` (case vide) ; collé à une syllabe, le ー reste une voyelle longue. Dans `::lyrics`, aucune normalisation (le ー y reste une voyelle longue).

Rendu vertical des paroles : une ligne de couplet (行) qui commence par un marqueur de couplet (一、二、… ①②③… 女　男　) est alignée en haut de la zone de paroles (行頭) ; les lignes de continuation (après `|`) s'indentent sous le marqueur, le long de la ligne ; une ligne blanche (après `||`) réinitialise l'indentation. La hauteur du canevas couvre la ligne de paroles la plus longue (longueur de ligne 行の長さ), même si elle dépasse la grille.

## Tolérances

### Sections

Si aucune section n'est déclarée, les lignes hors métadonnées et commentaires sont considérées comme une section `::tab` implicite.

### Noms de sections
`::songs nom` et `::section nom` sont d'anciens noms acceptés comme alias de `::song nom` (renommés avec une info stderr) — `::part` désignait le morceau du 2026-11-23 au 2026-12-07, il désigne désormais une sous-section de `::song` ; `::section` était trop générique, `::tab` étant déjà une section. `::parts` (pluriel) est l'alias de `::part`.

Les fautes de frappe usuelles sont acceptées comme alias et rectifiées en nom canonique par `kkml_clean.py` :

`::tabs` → `::tab`
`::vocals` → `::vocal`
`::lyric` → `::lyrics`
`::songs`/`::section` → `::song`.
`::parts` → `::part`.


### Lignes vides

Au sein des sections `::tab` et `::vocal`, ainsi que hors des sections, les lignes vides sont ignorées.

### Réduction de caractères vers leur forme canonique

#### Caractères en double largeur vers caractères en simple largeur

Au sein des sections `::tab` et `::vocal`, les équivalents pleine largeur des signes en demie-largeur ci-dessous sont tolérés. C'est toutefois la forme en demie-largeur qui est canonique. 

| Double largeur  | Demie-largeur | Usage (pour mémoire)  |
|-----------------|---------------|-----------------------|
| `　` (U+3000)   | ` `           | séparateur de temps   |
| `／` (U+FF0F)   | `/`           | deux croches          |
| `：` (U+FF1A)   | `:`           | shuffle de croches, marques de répétition |
| `｜` (U+FF5C)   | `\|`          | marques de répétition |
| `＋` (U+FF0B)   | `+`           | accord (taachi / tsuiri-bichi), forme canonique |
| `＝` (U+FF1D)   | `=`           | accord (taachi / tsuiri-bichi), variante de +   |
| `ー` (U+30FC)   | `-`           | case vide uniquement - ne pas normaliser sinon  |
| `｀` (U+FF40)   | `'`           | uchi-utu (打音) |
| `＊` (U+FF0A)   | `*`           | uchi-utu (打音), variante de `｀` et `'` |
| `＂` (U+FF02)   | `"`           | uchi-nuchi-utu (打ち抜き音) |
| `〃` (U+3003)   | `"`           | uchi-nuchi-utu (打ち抜き音) |
| `＾` (U+FF3E)   | `^`           | kaki-utu (掛音) |
| `＜` (U+FF1C)   | `<`           | kachi-utu (掻音) |
| `（` (U+FF08)   | `(`           | koedashi, début de boucle vocale |
| `）` (U+FF09)   | `)`           | koekiri, fin de boucle vocale  |

#### Altérations

Au sein des sections `::tab` et `::vocal`, les équivalents UTF-8 des signes ASCII ci-dessous sont tolérés. C'est toutefois la forme ASCII qui est canonique. 

| UTF-8           | ASCII | Usage (pour mémoire) |
|-----------------|-------|----------------------|
| `♯` (U+266F)    | `#`   | Dièse                |
| `♭` (U+266D)    | `b`   | Bémol                |

En **suffixe d'une note quelconque** (ex. `合♯`, `合♭`), `♯`/`♭` denote une altération (champ `acc` de Portama : `sharp`/`flat`), rendue en haut-droite de la note à ≈ 48 % de sa taille (`@alt_pos left` : en haut-gauche, symétrique). Cas spécial : `尺♯` (U+5C3A U+266F) reste indivisible au format, mais est décomposé au rendu (note + marque ♯ standard) ; `@shaku_sharp off` masque le ♯, et un shaku altéré n'est jamais cerclé (`@shaku_circled`).

#### Caractères graphiquement similaires

Au sein des sections `tab::`, certains symboles/caractères graphiquement similaires à leur forme canonique sont tolérés.

| Symbole       | Forme canonique | Usage (pour mémoire) |
|---------------|-----------------|----------------------|
| `○` (U+25CB)  | `◯` (U+25EF)   | Repos                |
| `〇` (U+3007) | `◯` (U+25EF)   | Repos                |
| `⚪` (U+26AA) | `◯` (U+25EF)   | Repos (les sélecteurs de variante U+FE00-FE0F sont retirés des tokens, ex. `⚪︎` = U+26AA U+FE0E) |

Préfixe `口` (U+53E3, radical) accepté comme variante de `ロ` (U+30ED) dans les positions hautes à 2 caractères (ex. `口上` = `ロ上`).

#### Kandokoro en romaji vers kandokoro en kanji

Au sein des sections `tab::`, les kandokoro exprimés en romaji sont tolérés ; c'est toutefois la forme en kanji qui est canonique. Cette tolérance vise à permettre la saisie de tablatures par un utilisateur qui ne disposerait pas d'un système de saisie en japonais.

| Romaji   | Kanji<br>(Canonique) |
|----------|---------|
| `ai`     | `合`    |
| `otsu`   | `乙`    |
| `ro`     | `老`    |
| `rou`    | `老`    |
| `rō`     | `老`    |
| `shi`    | `四`    |
| `yon`    | `四`    |
| `jo`     | `上`    |
| `jou`    | `上`    |
| `jō`     | `上`    |
| `jyo`    | `上`    |
| `jyou`   | `上`    |
| `jyō`    | `上`    |
| `naka`   | `中`    |
| `chu`    | `中`    |
| `chuu`   | `中`    |
| `chū`    | `中`    |
| `shaku`  | `尺`    |
| `ko`     | `工`    |
| `kou`    | `工`    |
| `kō`     | `工`    |
| `go`     | `五`    |
| `roku`   | `六`    |
| `shichi` | `七`    |
| `nana`   | `七`    |
| `hachi`  | `八`    |
| `kyu`    | `九`    |
| `kyuu`   | `九`    |
| `kyū`    | `九`    |
| `ju`     | `十`    |
| `juu`    | `十`    |
| `jū`     | `十`    |
| `jyu`    | `十`    |
| `jyuu`   | `十`    |
| `jyū`    | `十`    |
| `sai`    | `才`    |
| `bon`    | `凡`    |
| `dshaku` | `勺`    |

NB: dshaku pour "down shaku". sai, bon et dshaku ne peuvent pas être utilisés dans les sections existantes ; ils auront leur place dans une future section dédiée à la hauteur de chant, nécessaire pour pouvoir rendre complètement les recueils nomura-ryu.

TODO: séparer explicitement les méthodes Hepburn et Kunrei (et Nippon-shiki ?)

#### Kandokoro en chiffres romains vers kandokoro en kanji

Au sein des sections `tab::`, les kandokoro exprimés en chiffres romaji sont tolérés ; c'est toutefois la forme en kanji qui est canonique. 

| Chiffre  | Kanji<br>(Canonique) |
|----------|---------|
| `4`      | `四`    |
| `5`      | `五`    |
| `6`      | `六`    |
| `7`      | `七`    |
| `8`      | `八`    |
| `9`      | `九`    |
| `10`     | `十`    |

#### Positions étendues en kanji composite vers positions étendues en katakana + kanji

Au sein des sections `tab::`, les kandokoro étendus exprimés sous la forme d'un kanji composite sont tolérés ; c'est toutefois la forme katakana + kanji qui est canonique.

| Kanji          | Katakana + Kanji<br>(Canonique) |
|----------------|------------------|
| `佮` (U+4F2E)  | `イ合`            |
| `亿` (U+4EBF)  | `イ乙`            |
| `佬` (U+4F6C)  | `イ老`            |
| `伵` (U+4F75)  | `イ四`            |
| `仩` (U+4EE9)  | `イ上`            |
| `仲` (U+4EF2)  | `イ中`            |
| `伬` (U+4F2C)  | `イ尺`            |
| `仜` (U+4EDC)  | `イ工`            |
| `伍` (U+4F0D)  | `イ五`            |
| `仈` (0x4EC8)  | `イ八`            |
| `仇` (U+4EC7)  | `イ九`            |
| `㕶` (U+3576)  | `ロ五`            |
| `呎` (U+544E)  | `ロ尺`            |
| `叿` (U+53FF)  | `ロ工`            |
| `呬` (U+546C)  | `ロ四`            |
| `哈` (U+54C8)  | `ロ合`            |
| `咾` (U+54BE)  | `ロ老`            |
| `𠮟` (U+20B9F) | `ロ七`            |
| `叱` (U+53F1)  | `ロ七`            |
| `叭` (U+53ED)  | `ロ八`            |
| `㕤` (U+3564)  | `ロ九`            |

#### Alias de métadonnées rattrapés (fautes de saisie courantes)

Ces graphies sont **acceptées au parsing** (INFO stderr) et **rectifiées par `kkml_clean`** en la forme canonique — elles ne figurent volontairement PAS dans les tableaux principaux :

| Alias (typo) | Forme canonique |
|---|---|
| `@base_page` | `@page_base` |


## Carte d'événements et focus (`kkml2svg.py`)

`kkml2svg.py` construit au chargement une **carte d'événements** ordonnée selon l'ordre de lecture du layout `tuto` (dans 1→7 de gauche à droite, cases de haut en bas dans chaque dan ; page 1 = page de titre). C'est l'unique point de traduction **n↔t** pour la CLI, le futur lecteur, le futur MIDI et la génération vidéo : chaque note a un numéro **n** (rang 1-based dans l'ordre de lecture ; silences et accords inclus) et un **onset t** (en temps).

Règles de temps :

- chaque case non vide = 1 temps ;
- note seule, accord (`A+B` / `A=B` / `A-B`), silence `◯` : 1 événement à t entier de la case ;
- **五分 (gobu)** `A/B` (note à cheval sur le filet) : 2 événements à t et t+0,5 — A et B ont 2 numéros distincts ;
- shuffle `A:B` (ハネ, 早弾き ; ≡ Portama mode 半拍 `'50'`, deux notes dans le temps, agogic long/court) : t et t+0,625 (ratio 5:3, amplitude 0,75) ;
- shuffle à 3 notes et plus (`A:B:C…`) : N événements répartis sur la grille 4 positions intra-case (拍子 0, 二分五厘 0,25, 五分 0,5, 七分五厘 0,75) ;
- case vide (`-`, ou `ー` / `ｰ` / `－` normalisés) : **aucun rôle musical** — ni événement ni temps (y compris en fin de chanson et entre deux morceaux d'une compilation).

**Les événements sont exclusivement des notes ou des silences** : un tenu (`.`) ou un marqueur pur (`|:`, `:|`, `(:`, `:)` seuls dans leur case) avance le temps d'1 temps **sans événement** (pas de n) ; une sous-partie vide d'un gobu (`-/B`) n'a pas d'événement non plus (seule la sous-note B en a un, à t+0,5). Un **straddle de tête** `/B` (tout premier token d'un bloc `::tab`) est une **anacrouse** : 1 événement à **t−0,5** (case 0, avant le temps 1 si 1re section), qui ne consomme pas de temps ; le focus est supporté (rectangle sur le bord gauche de la 1re case en layout `tuto`). `n` = rang parmi les événements (notes/silences) ; `t` avance sur toute case non vide, donc n et t peuvent diverger.

Chaque entrée de la carte : `{n, t, dan, case, page, section, token, nature, part}` — `nature` = `note` | `accord` | `repos` | `gobu` | `hayabiki` | `shuffle` ; `part` = `A`/`B` pour gobu/hayabiki, `1..N` pour un shuffle, `null` sinon.

**Tempo** : `@speed` en BPM, **défaut 104** si absent, exporté dans le JSON de la carte (champ `"speed"`). Les `t` sont en **temps = beats** (1 temps = 1 beat) : `secondes = t × 60 / speed`.

**Événements de contrôle (B2)** : la carte reste **linéaire** — les boucles et fins de morceau sont exportées à part, dans le champ `"controls"` du JSON (pas de `n` : les événements restent exclusivement des notes/silences). Entrée : `{kind, t, dan, case, page, section, token}` (+ `passes` sur les `*_start`) ; `kind` = `loop_start` (`|:`) | `loop_end` (`:|`) | `vocal_loop_start` (`(:`) | `vocal_loop_end` (`:)`) | ``song_end` (fin de morceau de chaque section `::song`, y compris en compilation). Un moteur de navigation (lecteur/MIDI/vidéo) expansionne les boucles à partir de ces marques, comme Portama (`trackCount`/`currentTrack`). **Passages par défaut** (arbitrage 2026-12-01) : boucle instrumentale `|: :|` = **2 passages en tout**, puis le reste de la chanson et arrêt — si la boucle couvre tout le morceau (`|:` en 1re case, `:|` en dernière), le morceau est joué **intégralement 2 fois** (ex. テンヨー節) ; boucle vocale `(: :)` = **nombre de couplets de la section, hors hayashi** — couplets au sens du découpage `::lyrics` (ligne vide OU marqueur de couplet `一、`/`①`/`女　`… en début de ligne ; une ligne entièrement entre parenthèses = hayashi, exclue) — **1 seul passage** (lecture simple) si aucun couplet n'est renseigné. Ex. 安波節 : 6 couplets `一、…六、` → la boucle vocale passe **6 fois**, même si l'export Portama a `trackCount=1`. Les deux nombres de passages sont des **defaults surchargeables** : `@track_count N` (boucle instrumentale) et `@vocal_track_count N` (boucle vocale), métadonnées inspirées du champ Portama `trackCount`). **Portée hiérarchique** (comme `@rhythm`) : placés dans un bloc `::song`, ils ne s'appliquent qu'à ce morceau (méta globale surchargée par la méta locale du bloc).

Options CLI (layout `tuto` uniquement pour l'instant) :

- `--events-map FICHIER.json` : exporte la carte complète (triée par n) en JSON, + `controls` (B2) et `sequence` (lecture expansée, boucles déroulées) ;
- `--player` : lecteur HTML **autonome** (layout `tuto`) — pages SVG + carte + contrôles + séquence expansée embarquées dans un seul fichier HTML. **Un seul fichier en sortie** (le player, pas de SVG en même temps) : nom = `-o FICHIER.html` si présent, sinon `<base>-player.html` déduit du fichier d'entrée. Navigation en **n** : position 0 = page de titre, `n` = événement de la carte (rectangle de focus sur la note), n > dernier événement = page de fin (dernière page) ; bascule de page automatique ; clavier `←`/`→`/`espace`, `↑`/`↓` = navigation par page (curseur sur la 1re note de la page, hors anacrouse ; `↑` depuis le milieu d'une page atterrit d'abord sur cette 1re note avant de remonter), molette. **Barre de transport** : `⏮` retour au début, `|◀` pas à pas arrière, `▶` lecture continue, `▶|` pas à pas avant, `⏭` aller à la fin. **Lecture au tempo** : `secondes = t × 60 / @speed` (défaut 104 BPM) ; la vitesse se règle **à la volée** dans le HUD (champ `♩=`) ; **count-in au métronome** (LED clignotante seule, en haut à gauche), activable/désactivable par le bouton **`♩ on/off`** du HUD (défaut **on**) : quand il est actif, **4 temps** avant le départ de ▶ — depuis la position 0, affiché sur la **1re page de tablature, pas sur la page de titre** ; en reprise (position > 0), sur la **page courante** (pas de saut de page) ; pendant la lecture, la LED clignote **à chaque temps (beat)** : métronome calé sur la grille t=0, 1, 2… via `metroStart`/`metroStep`, **même horloge absolue `t0`/`at(t)` que l'affichage des notes** (aucun décalage ni dérive) ; les **clics du métronome sont programmés en absolu** sur cette grille via `acAt(t)` (grille `at(t)` → horloge AudioContext, jamais dans le passé), tout comme les notes (`pluckAt`) — même approche que Portama (`plannedTime` sur l'horloge AC) : plus de jitter entre clic et note quand un temps coïncide avec un onset, indépendant des onsets des notes — les 4 clics de count-in sont les temps t=-4…-1, **tous accentués** (grille de la séquence). **Son du métronome** : bouton **`🔊 on/off`** du HUD (défaut **on**) — clic synthétisé par Web Audio (aucun fichier son, fonctionne en `file://`), pendant le count-in les 4 clics sont accentués (2500 Hz) ; ensuite **fréquence normale à chaque temps** (1800 Hz — pas de temps fort/faible en musique okinawaïenne), sur la même horloge `t0`/`at(t)`. **Son du sanshin (B4)** : pendant la lecture, chaque note de la séquence est jouée à son onset — synthèse **Karplus-Strong** par Web Audio (aucun fichier son), une corde grave/milieu/aiguëe par buffer selon le kandokoro, hauteur = `@base_note` (défaut `C3` = MIDI 60) ou `@chogen` + offsets de cordes de l'`@choshi` (accordages calibrés 2026-12-01, offsets grave/milieu/aiguë en demi-tons — règle « N » = corde N (1=grave, 2=milieu, 3=aiguë), 揚げ = +2, 下げ = −2 : 本調子 +0/+5/+12, 二揚げ +0/+7/+12, 三下げ +0/+5/+10, 一揚げ +2/+5/+12, 一二揚げ +2/+7/+12 ; échelle 本調子 : 合=do3 乙=ré3 老=mi3 / 四=fa3 上=sol3 中=la3 尺=sib3 / 工=do4 五=ré4 六=mi4 七=fa4 八=sol4 九=la4 十=si4 ; accordage inconnu = WARNING + 本調子) — sur la même horloge `t0`/`at(t)` que la LED et les rectangles ; l'accordage du KKML (`@choshi`, défaut 本調子, et `@base_note`/`@chogen`) est embarqué (champs `choshi`/`base`) et affiché dans le HUD à côté de `♩=` ; le bouton **`🔊 on/off`** coupe aussi ce son. **B10 : articulation des ornements à la lecture** — le suffixe technique est transmis dans le DATA (`notes[n] = [midi, corde, orn]`) et appliqué dans `pluck()` comme Portama (`audio.js playTone`) : `'`/`"` (uchi/nuchi-utu, orn u/nu) → lowpass 1200 Hz + attaque 35 ms + volume 0,5 ; `^` (kaki-utu, orn k) → volume 0,8 ; en Karplus-Strong comme en `--samples`. **B11 v1 : barre karaoké** — overlay HTML au-dessus du HUD (CSS pur) affichant les syllabes `::vocal` : 1 span par syllabe (point `・` pour un battement sans syllabe), la **syllabe courante surlignée (gras + couleur `#ffd166`)** et auto-centrée (scroll horizontal), à chaque rendu + intervalle de 100 ms (synchro fine entre les onsets, ex. gobu `A/B`), même horloge `t0`/`at(t)` que les notes ; la série vocale `[t, d, s, b]` est embarquée (champ `vocal` du DATA, aussi exportée par `--events-map`) : dérivée de l'alignement `::vocal` ↔ cases de `::tab` (éléments du token posés sur les offsets des sous-parties de la case), **temps expansés** des boucles (même moteur qu'`expand_playback`, comme la séquence) ; sans `::vocal`, la barre est masquée. Les points `・` des battements sans syllabe sont désactivables à la volée par le bouton **`・ on/off`** du HUD (défaut **on** ; masquage par `visibility: hidden` sur les spans `.dot` — la largeur des spans est conservée, la synchro karaoké est inchangée). v2 prévue : surbrillance dans le SVG embarqué. Sur un layout non `tuto` : `kkml2svg: WARNING: --player non supporté pour ce layout, rendu SVG normal` + rendu normal, exit 0 ;
- `--samples DIR` : banque de sons **sanshin réel** pour `--player` — dossier contenant `C05.mp3`, `B05.mp3`, `A05.mp3` (les 3 échantillons Portama `/editor/MP3/CFC/`, cordes grave/milieu/aiguë). Les MP3 sont **embarqués en base64 dans le HTML** (toujours un seul fichier autonome en `file://` : décodage par `atob` + `decodeAudioData`, **aucun fetch**, rien n'est lu à l'exécution, rien n'est versé au dépôt) et joués par `playbackRate = 2^((midi − hauteur de l'échantillon)/12)` — les échantillons sont les positions **gen05** de la `puaAudioMap` Portama (老/中/五, pas les cordes à vide C01/B01/A03), enregistrés en 本調子 chogen 5 (C3 = 60) : hauteurs fixes **64/69/74** embarquées (champ `sample`) ; le midi de la note inclut déjà `@base_note`/`@chogen` + offsets de `@choshi`, donc le rate = `scaleVal = (NN−5)+(chogen−5)+choshiOffset`, exactement comme `audio.js` de Portama. **Attaque calée sur l'onset** : au décodage, le pré-attaque du buffer (silence / delay encodeur MP3) est détecté (`sampleTrim`, seuil 0,02 dans les 250 premières ms) et retiré du buffer au décodage (slice : l'attaque tombe au sample 0, `start(when)` sans offset — `start(when, offset)` combiné à `playbackRate != 1` produit une lecture hachée dans Safari/WebKit) — Portama ne fait pas ce trim (`bufferSource.start(count)` brut ; seule marge fixe de 100 ms au démarrage dans `start()`), d'où un léger retard perçu des MP3 sans ce calage. Échantillon absent ou sans synchro MPEG (`FF Ex`) = `kkml2svg: WARNING:` + corde en Karplus-Strong. Sans `--samples` (défaut) : synthèse Karplus-Strong, aucun fichier son. Ignoré sans `--player` (WARNING) ;
  - **Produire ses propres échantillons** (`--samples` en local, ex. enregistrements personnels — aucun échantillon n'est embarqué dans le dépôt) : créer un dossier contenant exactement 3 fichiers MP3 — `C05.mp3` (corde grave), `B05.mp3` (corde du milieu), `A05.mp3` (corde aiguë). Ce ne sont **pas les cordes à vide** : ce sont les positions **gen05** 老/中/五, enregistrées en 本調子 chogen 5 (C3 = MIDI 60), dont les hauteurs sont **fixées dans le code** (`SAMPLE_MIDI` = C:64 = 老 mi3, B:69 = 中 la3, A:74 = 五 ré4) — le player ajuste la hauteur par `playbackRate = 2^((midi − hauteur)/12)`, donc enregistrer un seul coup de corde à exactement ces 3 hauteurs (pour d'autres hauteurs, modifier `SAMPLE_MIDI` dans `kkml2svg.py`). MP3 valide avec synchro MPEG (`FF Ex`) et attaque franche : au décodage, le player cale le trim d'attaque (silence/delay encodeur). Fichier absent ou invalide = `WARNING` + corde en Karplus-Strong ; sans `--samples` = Karplus-Strong sur les 3 cordes.
- `kkml2mid.py` (C1) : convertit le KKML en **fichier MIDI standard (SMF, format 1, 2 pistes)** à partir de la même carte + `controls`/`sequence` : piste 0 = tempo (`@speed` BPM, défaut 104, 1 temps = 1 beat = 1 noire) + mesure 4/4 ; piste 1 = notes avec **program change GM n°107 (Shamisen)** (valeur 106 en 0-based) canal 0, hauteur par kandokoro via l'accordage du KKML (`@choshi` + `@base_note`/`@chogen`, embarqués ; accordage inconnu = WARNING + 本調子). PPQ 480 (`--ppq`), `tick = round(t×PPQ)`, anacrouse (t<0) décalée pour 1er onset à tick 0, durées = écart inter-onset (1 temps pour la dernière), silences ignorées (le temps passe), accords = plusieurs note-on au même tick, ornements (suffixes) = vélocité 112. CLI : `python3 kkml2mid.py chanson.kkml [-o chanson.mid]` (défaut `<base>.mid` ; stdin `-` -> stdout), `-c`, `--ppq`, `--program`, `--channel`, `--speed` ; voir README.md ;
- `-F ADRESSE` / `--focus ADRESSE` : rend, avec un rectangle autour de la note, la page contenant l'événement adressé — **toujours en mono-page** (un seul fichier SVG, jamais de suffixe `-N`, pas de multi-page en cas de focus) :
  - `--focus 0` : page de titre seule (page 1), sans rectangle ;
  - `--focus 23` ou `--focus n:23` : événement n=23 (`n:` est le préfixe par défaut, pas d'ambiguïté — seul `t:` porte un préfixe) ;
  - `--focus t:4` ou `--focus t:1.5` : adresse temporelle (entier ou décimal, éventuellement négatif — anacrouse `t:-0.5` — valides après `t:`), résolue sur l'événement dont l'onset est le plus proche à ±0,25 temps ;
  - sans `-o` : `<base>-focus-<n>.svg`, où **n est le numéro de focus résolu** (seul le numéro compte dans le nom, jamais de n° de page — ex. `--focus t:7.5` se résout en n=9 et donne `…-focus-9.svg`) ; `-o` explicite = nom exact ;
  - `--focus-color COULEUR` : couleur du rectangle (défaut `#e63946`) ;
  - aucune correspondance (n hors bornes, t sans onset dans la tolérance) : **aucun fichier écrit**, `kkml2svg: ERROR: …` sur stderr, exit 1 ;
  - n strictement supérieur au dernier événement : la **page de fin** est rendue sans rectangle + INFO stderr, exit 0 — en layout `tuto`, c'est la dernière page de l'export multipage : `ご清聴ありがとうございました` centrée, seule sur la page (voir [svg-layout.md](svg-layout.md#mise-en-page-pour-tutoriel-vidéo-layout-tuto)) ; la position reste virtuelle dans la carte d'événements (hors carte, le mapping n est inchangé) ;
  - sur un layout non supporté (autre que `tuto`) : `kkml2svg: WARNING: --focus non supporté pour ce layout, rendu sans rectangle` sur stderr + rendu normal complet, exit 0.

## Bonnes pratiques

Ces bonnes pratiques visent à faciliter l'exécution du morceau en ayant le fichier KKML brut sous les yeux.
- Il est **recommandé** de faire figurer la section tab:: en haut, juste sous les métadonnées, et plus généralement, de placer les sections dans l'ordre suivant `::tab` `::vocal` `::lyrics`
- Il est **recommandé** d'adopter le même découpage en lignes dans `tabs::` et `tabs-lyrics::`

## Pour en savoir plus

Voir [notation musicale](notation.md) pour le détail des figures, modes rythmiques, suffixes de technique, positions étendues et options d'en-tête.
