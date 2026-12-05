# Notation musicale 工工四 (kunkunshi)

## Le sanshin et la tablature 工工四

Le [sanshin (三線)](https://fr.wikipedia.org/wiki/Sanshin) est un luth à trois cordes originaire d'[Okinawa](https://fr.wikipedia.org/wiki/Préfecture_d'Okinawa), dérivé du sanxian chinois importé au royaume de Ryūkyū aux XIVe-XVe siècles. Il comprend un long manche sans frettes et une caisse en peau de python. Il est joué avec un plectre en corne de buffle (爪, tsumé). Instrument central de la [musique classique Ryūkyū (琉球古典音楽)](https://ja.wikipedia.org/wiki/琉球古典音楽), de la musique folklorique Ryūkyū (琉球民謡) et de la danse Eisa, il est l'ancêtre du [shamisen (三味線)](https://fr.wikipedia.org/wiki/Shamisen), introduit à Osaka au XVIe siècle depuis le port de Sakai.

Comme le manche est sans frettes, la musique ne se note pas en hauteurs absolues mais en positions de doigts : c'est le [工工四 (kunkunshi)](https://ja.wikipedia.org/wiki/工工四), système de tablatures créé au XVIIIe siècle par [屋嘉比朝寄 (Yakabi Chōki)](https://ja.wikipedia.org/wiki/屋嘉比朝寄), qui a adapté la notation chinoise [工尺譜 (gongchepu)](https://fr.wikipedia.org/wiki/Gongchepu) en caractères représentant des positions sur le manche du sanshin, ou 勘所 (kandokoro). A l'instar d'une tablature de guitare, chaque caractère indique où poser le doigt, et non pas quelle note sonnera. Les trois cordes sont accordées différemment selon les 調子 (chōshi, accordages), le système de notation s'appliquant à n'importe quel accordage. La transmission s'est longtemps faite oralement ; le kunkunshi imprimé, normalisé par l'école Nomura-ryū (野村流) au XIXe siècle, reste aujourd'hui le support standard de l'enseignement.

## Cordes

Les cordes du sanshin sont nommées comme suit.

| Corde   | Nom de corde            | Abréviation |
|---------|-------------------------|-------------|
| Grave   | 男絃 ou 男ジル (uojiru)   | 男          |
| Médiane | 中絃 ou 中ジル (nakajiru) | 中          |
| Aiguë   | 女絃 ou 女ジル (miijiru)  | 女          |

## Doigtés de la main gauche (yubii)

En principe, le sanshin se joue avec l'index, le majeur et l'auriculaire. Toutefois, certains artistes utilisent également l'annulaire, notamment dans les musiques actuelles jouées au sanshin. 
Les tablatures peuvent préciser le doigté (指位 - yubii) lorsque nécessaire.

| Symbole   | Variante 1 | Variante 2 | Japonais | Doigté                               |
|-----------|----------|--------------|----------|--------------------------------------|
| ○         | (　)     |               | 開弦     | Pas de doigté (Corde à vide)        |   
| ㊀        | (一)     | ㈠            | 人差指    | Index                               |
| ㊁        | (二)     | ㈡            | 中指      | Majeur                              |
| ㊂        | (三)     | ㈢            | 無名指    | Non précisé (majeur ou auriculaire) |
| ㊃        | (四)     | ㈣            | 小指      | Auriculaire                         |

**Encodage KKML** : le doigté est un **suffixe de note dans `::tab`** — ㊀㊁㊂㊃ (U+3280-U+3283) accolés au token (ex. `合㊀`). Les variantes parenthésées ㈠㈡㈢㈣ (U+3220-U+3223) sont normalisées en ㊀㊁㊂㊃. Les ㊀㊁㊂㊃ ne sont **jamais des positions autonomes** dans la grille (confusion avec le silence ◯ : un token composé uniquement de ㊀㊁㊂㊃ est refusé avec un avertissement). Rendu SVG (calibrage PDF Portama テスト節.pdf) : glyphe à gauche de la note dans la case, même baseline, taille ≈ 73 % de la note (`kkml2svg.py`, `TECHNIQUE_SUFFIXES`, pos `left`). Côté Portama : champ `cell.yubii` 1-4 (PUA U+E041-E044). Dans les recueils Nomura-ryu, les ㊀㊁㊂㊃ figurent en marge gauche (colonne dédiée) — rendu en marge non implémenté à ce jour (voir P4 dans AGENTS.md).

## Positions de base

Les caractères de position, ou kandokoro (勘所), représentent les positions sur le manche du sanshin. Les 14 positions de base sont, dans l'ordre croissant des hauteurs de notes :

合 乙 老 四 上 中 尺 工 五 六 七 八 九 十

Lecture usuelle, position sur le manche à partir de l'utaguchi (唄口), corde, doigté standard :

| Position | Lecture   | Distance de l'utaguchi (cm) | Corde | Doigté | Variante |
|----------|-----------|---------------------|--|-----|----------|
| 合       | あい (ai)   | 0,0 | 男 | ○ | |
| 乙       | おつ (otsu) | 6,5 | 男 | ㊀ | |
| 老       | ろう (rō)   | 12,4 | 男 | ㊁ | |
| 四       | し (shi)   | 0,0 | 中 | ○ | Rarement lu よん (yon) |
| 上       | じょう (jō) | 6,5 | 中 | ㊀ | |
| 中       | なか (naka) | 12,4 | 中 | ㊁ | Lu ちゅう (chū) par certaines écoles et dans certains manuels récents |
| 尺       | しゃく (shaku) | 15,1 | 中 | ㊃ | |
| 工       | こう (kō)     | 0,0 | 女 | ○ | |
| 五       | ご (go)      | 6,5 | 女 | ㊀ | |
| 六       | ろく (roku)   | 12,4 | 女 | ㊁ | |
| 七       | しち (shichi) | 15,1 | 女 | ㊃ | Occasionnellement lu なな (nana) |
| 八       | はち (hachi)  | 20,0 | 女 | ㊃ | |
| 九       | きゅう (kyū)  | 24,3 | 女 | ㊃ | |
| 十       | じゅう (jyū)  | 26,3 | 女 | ㊃ | |

\* Doigtés des positions au-delà du majeur à confirmer : selon les écoles et la position de la main (上部/中部), 尺 et 七 peuvent se jouer index ou majeur (traité 野村流, position médiane : 老中六 index, 尺七 majeur, 八九 auriculaire). Les cordes à vide (合四工) et les doigtés index/majeur sont établis.

\** Sur la base d'un positionnement du koma (駒) à 60 cm de l'utaguchi. Dans la variante 2尺, le koma est à 60,6 cm de l'utaguchu, et les distances doivent toutes être multipliées par 1,01.

Notation 野村流 des doigtés (指位記号) : les kanji numéraux encerclés sont utilisés dans la marge gauche des kunkunshi 野村流 pour indiquer le doigté et les changements de position de la main gauche — ㊀ (一) = 人差指 (index), ㊁ (二) = 中指 (majeur), ㊂ (三) = 無名指 (annulaire), ㊃ (四) = 小指 (auriculaire). Bloc Unicode U+3280–U+3283 (Enclosed CJK Letters and Months), la série complète allant jusqu'à ㊉ (十). NB : ces caractères ne doivent pas apparaître comme positions dans la grille — ils y seraient confondus avec le silence ◯.

Wikipédia JA signale des variations de lecture selon la région et l'école. Aucun impact en KKML : les kanji sont identiques quelle que soit la lecture.

Le caractère 下 n'est pas une position autonome : c'est un préfixe de demi-ton, quasi-équivalent du dièse ♯, combiné à un caractère de base. 下老 (シタロウ) = demi-ton au-dessus de 老 ; 下尺 = demi-ton au-dessus de 尺. Exception : 下八, qui n'est pas un demi-ton au-dessus de 八 mais un kandokoro propre — sur la 女絃 (corde aiguë), une case sous 八, doigté annulaire (無名指) selon la table 野村流 (source : 世禮國男, 増訂琉球音樂樂典, p. 14 : octave de 中, alias 仲). Les sources traditionnelles (école 野村流) traitent 下老 et 下尺 comme des 勘所 à part entière, avec lectures et doigtés propres ; la pratique moderne écrit aussi 尺♯ pour 下尺 (d'où l'option `@shaku_sharp`). Terminologie retenue dans ce projet : « position de base » pour les 14 caractères ci-dessus, « préfixe » pour 下 (demi-ton), イ (octave supérieure) et ロ (même hauteur, autre corde).

### Positions étendues

| Position | Lecture    | Distance de l'utaguchi (cm) | Corde | Commentaire          |
|----------|------------|-----------------------------|-------|----------------------|
| 下老     | shita-rō (したろう)         | 15,1                        | 男     | Parfois appelé ge-rō |
| 尺♯      | shaku-sharp (しゃくシャープ)　| 17,6                       | 中     |                      |
| 下尺     | shita-shaku （したしゃく）    | 17,6                        | 中    | Synonyme de shaku-sharp |
| 下八     | shita-hachi （したはち）     | 24,3                        | 女    |                      |

\* Même remarque que ci-dessus concernant la distance à l'utaguchi.

### Positions hautes (préfixes イ et ロ)

Deux systèmes de préfixes indiquent des positions hautes sur le manche. Le préfixe en katakana est accolé au kanji de position (figure à deux caractères).

| Préfixe | Lecture                | Signification |
|---------|------------------------|---------------|
| イ       | i- (い)                |1 octave au-dessus du kanji de droite, joué sur la même corde |
| ロ       | ro- (ろ), ou kō- (こう) | Même hauteur que le kanji de droite mais joué sur une autre corde | 

#### Combinaisons valides avec イ (1 octave au-dessus)

##### 2 caractères (préfixe + kanji)

| Position | Lecture  | Corde | Position              |
|----------|----------|-------|-----------------------|
| イ合      | i-ai     | 男    | 1 octave au-dessus de 合 |
| イ乙      | i-otsu   | 男    | 1 octave au-dessus de 乙 |
| イ老      | i-rō     | 男    | 1 octave au-dessus de 老 |
| イ四      | i-yon    | 中    | 1 octave au-dessus de 四 |
| イ上      | i-jō     | 中    | 1 octave au-dessus de 上 |
| イ中      | i-naka   | 中    | 1 octave au-dessus de 中 ; en pratique souvent remplacé par 九 |
| イ尺      | i-shaku  | 中    | 1 octave au-dessus de 尺 |
| イ工      | i-kō     | 女    | 1 octave au-dessus de 工 |
| イ五      | i-go     | 女    | 1 octave au-dessus de 五 |
| イ六      | i-roku   | 女    | 1 octave au-dessus de 六 |
| イ七      | i-shichi | 女    | 1 octave au-dessus de 七 |

イ六 et イ七 sont rares : attestés comme noms de 勘所 (kandokoro) dans la nomenclature 野村流 (nomura-ryū), mais sans occurrence connue dans des kunkunshi réels ; la plupart des ressources ne les mentionnent pas.

##### 3 caractères (préfixe + 下 + kanji)

| Position | Lecture       | Corde | Position                  |
|----------|---------------|-------|---------------------------|
| イ下老    | i-shita-rō    | 男    | 1 octave au-dessus de 下老 |
| イ下尺    | i-shita-shaku | 中    | 1 octave au-dessus de 下尺 |

L'existence de イ下八 n'est pas attestée.

#### Combinaisons valides avec ロ (même hauteur, autre corde)

| Position | Lecture           | Corde | Position                   |
|-------|----------------------|-------|----------------------------|
| ロ上   | ro-jō ou kō-jō       | 男     | Même hauteur de son que 上 |
| ロ中   | ro-naka ou kō-naka   | 男     | Même hauteur de son que 中 |
| ロ尺   | ro-shaku ou kō-shaku | 男     | Même hauteur de son que 尺 |
| ロ五   | ro-go ou kō-go       | 中     | Même hauteur de son que 五 |

Les positions ロ sont rares en pratique : ロ尺 et ロ五 n'apparaissent que selon les pièces ; ロ上 est utile dans les pièces jouées en position moyenne du manche (中位), où il remplace 上 sans déplacer la main gauche. Bien que d'autres combinaisons soient théoriquement possibles, seules les quatre formes ci-dessus sont attestées en usage. La lecture du préfixe ロ varie selon l'école : ro- ou kō- (kō- pour 野村流, Nomura-ryu).

#### Kanjis composés (pour information)

Certains composites préfixe + kanji existent comme caractères Unicode. Ce sont des caractères chinois et/ou japonais préexistants, souvent rares ou dialectaux, réutilisés graphiquement dans certains recueils de kunkunshi parce que le radical gauche évoque le préfixe. 
Le mécanisme lui-même (radical 亻 accolé = octave supérieure) vient du 工尺譜, où le gongchepu cantonais écrit l'octave haute 仩 (上), 伬 (尺), 仜 (工), 伍 (五) et 亿 (乙).

##### Composites en イ

| Caractère | Équivalent | Usqge linguistique  |
|-----------|------------|---------------------|
| 佮        | イ合        | Caractère courant cantonais (« ensemble »), pas attesté comme signe de position |
| 亿        | イ乙        | Gongchepu cantonais ; caractère courant (亿 = simplifié de 億, « cent millions ») |
| 佬        | イ老        | |
| 伵        | イ四        | |
| 仩        | イ上        | Gongchepu cantonais uniquement |
| 仲        | イ中        | |
| 伬        | イ尺        | Gongchepu cantonais uniquement |
| 仜        | イ工        | Gongchepu cantonais uniquement |
| 伍        | イ五        | Gongchepu cantonais ; caractère courant chinois (« compagnie », rang militaire) |
| 仈        | イ八        | | 
| 仇        | イ九        | |

Pas de caractère composite en イ trouvé pour イ六, イ七 et イ十.

##### Composites en 口

(Source : [inventaire R. López García, email W3C public-music-notation 0005, 2017](https://lists.w3.org/Archives/Public/public-music-notation/2017Feb/0006.html)) :

| Caractère | Équivalent | Usqge linguistique    |
|-----------|------------|-----------------------|
| 㕶        | ロ五        | Non attesté           |
| 呎        | ロ尺        | Unité « pied » (feet) |
| 叿        | ロ工        | Non attesté           |
| 呬        | ロ四        | Non attesté           |
| 哈        | ロ合        | Noms propres, par ex. la ville de Harbin 哈爾浜 |
| 咾        | ロ老        | Non attesté           |
| 𠮟        | ロ七        | Variante de 叱 : « réprouver, gronder » |
| 叭        | ロ八        | Trompette : 喇叭       |
| 㕤        | ロ九        | Non attesté           |

Note historique : イ est un raccourci du radical 人偏 (亻), forme gauche du kanji 人. ロ est un raccourci du radical 口偏 (口). Les composites précomposés qui existent en Unicode sont listés plus haut à titre d'information ; le KKML utilise les préfixes katakana (2 caractères) comme forme canonique.

### Caractères de hauteur vocale

才 (sai) = sol, 凡 (bon) = la, 勺 (shaku) = si — représentent des hauteurs de note inférieures à 合, n'apparaissent que dans la transcription vocale, notamment dans certaines tablatures Nomura-ryu.

Elles ne correspondent pas à une position réelle sur le manche du sanshin (une telle position serait à une distance négative de l'utagichi !).

#### Positions de base

| Position | Lecture      | Hauteur (demi-tons)   | Corde | Doigté | Variante |
|----------|--------------|-----------------------|-------|--------|----------|
| 才       | さい　 (sai)   | -5                   | —     | —      | 毛（もう） |
| 凡       | ぼん　(bon)    | -3                   | —     | —      | —　　     |
| 勺       | しゃく (shaku) | -2                   | —     | —      | 厘 (りん)  |

#### Positions étendues

| Position | Lecture                 | Hauteur (demi-tons) | Corde | Doigté | Variante |
|----------|-------------------------|---------------------|-------|--------|-----------|
| 下勺     | したしゃく (shita-shaku) | -1                  | —     | —      | 尺♯       |     

## Symboles spéciaux

- `◯` — repos.
- `-` — case vide, en fin de morceau, pour remplir le dernier dan. Rien n'est rendu. Note : `四+五` (avec `+` entre deux notes) est un accord, pas une case vide — le `-` seul est la case vide.
- `|:` — début de boucle instrumentale. Peut être utilisé comme symbole autonome ou préfixé à une note (ex. `|:工`). Une flèche vectorielle descendante est rendue dans la colonne marker à droite de la case : trait horizontal depuis la bordure gauche, trait vertical descendant, triangle creux pointant vers le bas.
- `:|` — fin de boucle instrumentale. Peut être utilisé comme symbole autonome ou suffixé à une note (ex. `尺:|`). Une flèche vectorielle montante est rendue dans la colonne marker à droite de la case : trait horizontal depuis la bordure gauche, trait vertical montant, triangle creux pointant vers le haut.
- `(:` — début de boucle vocale.
- `:)` — fin de boucle vocale.
- - `|(` — début de boucle vocale. **Déprécié (2026-11-01)**
- `|)` — fin de boucle vocale. **Déprécié (2026-11-01)**

Les boucles de répétition (`|:` … `:|`) ne sont pas limitées au début d'une chanson (le terme « intro » est trompeur). Elles peuvent apparaître à n'importe quel endroit, et une chanson peut en contenir plusieurs. Les boucles ne peuvent pas être imbriquées.

## Alignement du chant

Des syllabes vocales peuvent être placées dans la colonne marker (à droite de chaque pile de cases) pour indiquer le placement des syllabes du chant sur le rythme. Règle : 1 mot (séparé par des espaces) = 1 syllabe. Un mot peut faire plusieurs caractères (consonnes complexes de l'uchi-na-guchi, voyelles longues). Au moins 4 syllabes par case sont acceptées, et les syllabes peuvent chevaucher la bordure inférieure.

### Syllabes spécifiques aux langues Ryukyu

Certaines syllabes des langues Ryukyu n'ont pas d'équivalent en japonais standard et sont représentées ici pour mémoire :

| Syllabe | Lecture | Structure               |
|---------|---------|-------------------------|
| ぐゎ     | gwa     | ぐ + petit ゎ            |
| くゎ     | kwa     | く + petit ゎ            |
| てぃ     | ti      | て + petit ぃ            |
| でぃ     | di      | で + petit ぃ            |
| とぅ     | tu      | と + petit ぅ            |
| どぅ     | du      | ど + petit ぅ            |
| づぅ     | dū      | づ + petit ぅ            |
| ふぁ     | fa      | ふ + petit ぁ            |
| ふぃ     | fi      | ふ + petit ぃ            |
| ふぇ     | fe      | ふ + petit ぇ            |
| よー     | yō      | よ + ー (voyelle longue) |

Ex. てぃんさぐぬ花 "Tinsagu nu hana" et non "Teinsagu nu hana" 

Petits kana combinants reconnus : ぁぃぅぇぉゃゅょゎ (hiragana) et ァィゥェォャュョヮ (katakana), plus ー (chōonpu, voyelle longue).

### Syntaxe KKML

```kkml
::tab
|:中 合/工 尺/中' 上 四 合/老' 四 工:|
(:中 合/工 尺/中' 上 四 合/老' 四 工
中 合/工 六 合 七 合 六　七
::

::vocal
ー ー ー ー ー ー ー ー
.(てぃ んさ .ぐ .ぬ .は .な ー .や
.ち　みさ　ち.　.に　.す　ー .み　.てぃ
::
```

Chaque ligne dans une section `::vocal` correspond à la ligne de `::tab` de même index. Les temps (cases) sont séparés par des espaces. L'ajout de points permet de répartir les syllabes au sein d'un temps (le temps est divisé par le nombre de points et de syllabes).
Des koedashi et koekiri peuvent être ajoutés ; ils n'ont pas d'impact sur la répartition dans la case et ne sont PAS rendus dans la colonne marker (la parenthèse sert uniquement à positionner le ○/□ dans la case de `::tab`). La parenthèse ouvrante du koedashi s'associe à l'élément situé juste après elle, qui peut être un point. La parenthèse fermante du koekiri s'associe à l'élément situé juste avant elle, qui peut être un point.

### Découpage commun des tokens vocaux
Tous les layouts utilisent `_vocal_elements` : chaque `.` = un élément (rendu `・` gris), chaque run de caractères est découpé en syllabes (`_split_syllables`, petits kana et `ー` rattachés). En horizontal/tuto, les éléments sont répartis en x dans la case (`_draw_vocal_cell`, `x_i = cx + cell_w·i/n`) ; en vertical, répartis en y dans la colonne marker (bloc centré dans la case).

### Alignement ligne par ligne

- La syllabe i de la ligne vocale j s'aligne sur la note i de la ligne de tablature j
- Si une ligne vocale a moins de syllabes que la ligne de tab (ex. notes d'intro uta-mochi sans chant), le reste est complété par des vides (`-`) : l'alignement des lignes suivantes est préservé
- Si une ligne vocale a plus de syllabes que la ligne de tab, l'excédent est ignoré

TODO: risque de collision entre - et les choonpu (ー) de la voyelle longue.

### Comportement

- Si `@marker` est désactivé mais qu'une section `::vocal` existe, la colonne marker est automatiquement activée
- Les syllabes vides (`-`, ou `ー`/`ｰ`/`－` isolés) ne sont pas rendues ; `ー` collé à une syllabe (ex. `よー`) reste la voyelle longue
- Jusqu'à 4 syllabes ou plus peuvent être empilées verticalement dans une seule case

## Modes rythmiques

Le format d'une figure encode son rythme :

### Une noire (A)
- Format : un seul caractère (ex : `中`)
- Rendu : caractère plein taille, parfaitement centré dans la case

### Deux croches (A/B) — 五分 (gobu)
- Format : `合/工` (séparateur `/`)
- Rendu : note principale `合` centrée en pleine taille (comme une noire) + note secondaire `工` plus petite (62% de la taille), positionnée sur le bord inférieur de la case (à cheval entre la case courante et la case du dessous)
- La note principale est le premier temps, la note à cheval est le deuxième temps de la croche

- **五分 (gobu)** : la note à cheval `B` est posée **sur le filet** entre la case courante et la suivante — c'est un **demi-temps** : en temps, `A` tombe sur le temps de la case (t) et `B` à t+0,5 (五分). Attestations : le traité 世禮, la grille à 4 positions intra-case (拍子 0, 二分五厘 0,25, 五分 0,5, 七分五厘 0,75) et la convention 五分 en pratique.

### Shuffle (ハネ / 早弾き) (A:B)
- Format : `合:工` (séparateur `:`)
- Rendu : deux notes égales empilées verticalement, taille 72% de la noire
- La note supérieure est au-dessus du centre, la note inférieure en dessous
- Sémantique : c'est le **shuffle** tel que Portama le joue en mode 半拍 `'50'` (「 ハネの単位 」) : deux notes dans le temps de la case avec agogic long/court — PAS une croche pointée + double croche. En temps : `A` à t, `B` à t+0,625 (ratio 5:3).

### Accord (notes simultanées) (A+B)
- Format : `四+工` ou `合+四+工` (séparateur `+`)
- Rendu : caractères empilés verticalement, taille 72%, centrés sur l'axe vertical de la case
- Maximum 3 notes (le sanshin n'a que 3 cordes)
- Forme canonique : `+` (`＋` pleine chasse normalisé en `+`). Variantes acceptées au même titre : `=` (`＝` pleine chasse normalisé en `=`) et `-` (forme graphique en barre, sauf `-` seul = case vide). Aucune n'est normalisée en `+` au parsing ; le rendu les traite toutes comme des accords.
- Terminologie : en okinawaïen, l'accord se dit **taachi** (二弾, « deux cordes ») ou **tsuiri-bichi** (列弾, plusieurs cordes jouées ensemble).
- Cas d'usage : par exemple dans ヒヤミカチ節 (Hiyamikachibushi) : 四+工 et 合+四+工

### Figure non reconnue
- Toute figure sans séparateur qui n'est pas une position (simple ou étendue) est non reconnue
- Condensation des positions étendues : règle unique pour tous les préfixes (`下`, `イ`, `ロ`) — 2 caractères : `textLength` 120 % de fs ; 3 caractères : 180 % de fs (`CONDENSE_W` dans kkml2svg.py). Rendu dégradé : 3 premiers caractères au maximum, condensés selon la même règle.
- Alerte sur stderr à la première occurrence de chaque figure unique
- Historique : l'ancien « ornement » (empilement vertical de tous les caractères) est déprécié le 19 sept. 2026 — sans sémantique musicale ; les kanji empilés réels sont des croches (`A/B`), du hayabiki (`A:B`) ou des accords (`A+B`)

### Positions hautes 3-caractères

| Figure | Lecture      | Rendu |
|-------|---------------|-------|
| イ下尺 | i-shita-shaku | イ下尺 condensés (3 caractères), textLength 180% de fs, sans cercle |

Large mais fonctionnel. Le code traite ce cas dans une branche dédiée (3 caractères, `base_tok[1:] == "下尺"`).

## Suffixes de technique (走法, souhou)

Apposés après le caractère de position dans la figure KKML. Peuvent se combiner (ex : `中s'` = jeu faible + hammer-on).
Rendu (calibrage Inkscape nov. 2026) : chaque marque a sa **propre position** (plus de position moyenne `'`/`^`). Le positionnement horizontal est relatif à la **taille réelle de la note** (`note_fs`) : la marque reste collée au coin du kanji, note pleine ou petite (croche à cheval, `s`). Détail des formules dans `_tech_char_pos` (kkml2svg.py) et dans `docs/svg-layout.md`.

| Suffixe | Nom                    | Rendu SVG | Description |
|---------|------------------------|-----------|-------------|
| `'`     | uchi-utu (打音)         | ｀ («accent grave») en haut-droite, même police et taille que la note | Presser la corde sans gratter (hammer-on) et tenir la note. Alias : `｀` (pleine chasse), `*` et `＊` (dépréciés) |
| `"`     | uchi-nuchi-utu (打ち抜き音) ou nuchi-utu (抜き音) | ゜ (U+309C, «apostrophe vide») en haut-droite, même police et taille que la note | Hammer-on sans tenir la note. Suffixe `"` jumeau de `'` (uchi-utu tenu) |
| `^`     | kaki-utu (掛音)        | ⌝ (U+231D, «coin haut-droite») en haut-droite | Upstroke (gratter de bas en haut avec le bachi) |
| `v`     | aki-utu (開音)         | ∨ (U+2228, chevron sans serif) en bas-gauche, même police et taille que la note | Relâcher le doigt (pull-off) |
| `<`     | kachi-utu (掻音)       | ⌞ (U+231E, «coin bas-gauche») en bas-gauche, même police et taille que la note | Gratter la corde avec la main gauche |
| `s`     | kuubanchi (小弾)       | kanji rendu à 67% de la taille (−33%), centrage inchangé | Jeu faible |

### Altérations en suffixe (Portama `acc`)

`♯` (U+266F) et `♭` (U+266D) accolés à n'importe quelle note (ex. `合♯`, `合♭`) : altération (dièse/bémol) rendue en haut-droite de la note, taille ≈ 48 % de la note (calibrage PDF Portama テスト節.pdf : fs ≈ 0,53 × fs note, dx ≈ +0,87 × note_fs, baseline ≈ −0,2 × fs). Variantes de saisie : `#` (ASCII) → `♯`, `b` → `♭`. Cas spécial : `尺♯` (U+5C3A U+266F) reste un token indivisible au format KKML, mais il est décomposé au rendu comme toute note altérée (la note garde sa position/taille, le ♯ est la marque standard haut-droite) ; l'option `@shaku_sharp off` masque le ♯ (rendu en 尺 simple) et un shaku altéré n'est jamais cerclé par `@shaku_circled`.

## Contrôle du chant

| Suffixe       | Nom               | Rendu SVG | Description |
|---------------|-------------------|-----------|-------------|
| `(` (préfixe) | koe-dashi (声だし) | petit ○ dans la case, côté droit (42% de fs) ; ne rétrécit JAMAIS le kanji de la note | Début de chant sans respiration |
| `)` (suffixe) | koe-kiri (声切り)  | petit □ dans la case, côté droit (42% de fs) ; ne rétrécit JAMAIS le kanji de la note | Fin de chant sans respiration |

`(` et `)` sont des bornes de chant, pas des techniques de main : elles s'adressent au chanteur pour placer ses respirations. Source : 世禮國男, 増訂琉球音樂樂典, p. 9 ((10) ○ 声だし, 区画中右方) et p. 26 ((ホ)(1) ○□ 声出 声切) — le ○ marque le début du chant, le □ la fin. Elles se placent DANS la case (côté droit), pas dans la colonne marker — le traité précise qu'elles devraient être en colonne vocale mais sont dans la case par manque de place. Syntaxe mnémotechnique : `(` ouvre la bouche — c'est un PRÉFIXE, placé avant le kanji (ex. `(中`) car on ouvre la bouche avant la note ; `)` la ferme — c'est un SUFFIXE, placé après (ex. `尺)`) car on ferme la bouche après la note. Les deux bornes peuvent cohabiter sur une même note : `(中)` = 声だし + 中 + 声切り. Variantes pleine chasse （ ） acceptées (tolérance IME). Se combinent avec les autres suffixes (ex. `(尺)'`).

DÉPRÉCIÉ : `|(`, `)|` — anciennement symboles autonomes occupant leur case (comme `|:` et `:|`) — ils représentent la répétition du chant (vocalRepStart/vocalRepEnd de Portama), section reprise au chant ou à la piste suivante. Rendu : ○ et □ à 75% de fs, centrés dans la case. Ils ne sont pas attachés à une note, contrairement aux suffixes `(` `)`.
Rendu : les parenthèses `(`/`)` sont du *inline formatting* — interprétées au parse, **jamais rendues** comme caractères dans le layout (horizontal et vertical). En layout `tuto`, les symboles ○/□ eux-mêmes ne sont pas rendus pour le moment.

## Options d'en-tête KKML

| Métadonnée          | Défaut | Effet |
|---------------------|--------|-------|
| `@shaku_circled on` | off    | Rend tous les 尺 en 尺 entourés d'un cercle, y compris 尺 dans les croches (note principale ou note à cheval). 尺♯ et 下尺 ne sont pas affectés (下尺 est toujours entouré). |
| `@shaku_sharp on`   | off    | Rend les 尺♯ explicitement avec le symbole ♯. Sinon, 尺♯ est rendu comme 尺. |
