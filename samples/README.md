# Samples

Echantillons de fichiers.

### Homologues et tests

- Les fichiers échantillons portant le même nom de base (sans suffixe) à travers `samples/kkml`,
`samples/portama-json`, `samples/portama-pdf` et `samples/svg` sont des
homologues : ils représentent la même chanson et peuvent donc être utilisés pour des tests.
- Un suffixe de variante après
`-` distingue des variantes (ex. `かぎやで風節-vocal.kkml`). Les segments ruby
entre crochets éventuels sont ignorés dans l'appariement (`国頭[くんじゃん]ジントヨー.pdf`
correspond à `国頭ジントヨー.kkml`).

### Forme canonique

- Les fichiers de `samples/kkml/` sont en **forme canonique** : ils ont été
  passés au nettoyeur (`kkml_clean.py`).
- Les versions « sales » d'origine sont conservées comme fixtures de test
  dans [tests/fixtures/dirty/](../tests/fixtures/dirty/).
- `samples/kkml/` ne contient que des **chansons/medleys réels**.
- De même, `samples/portama-json/` ne contient que des **chansons réelles** (8 fichiers, dont `九里山ユンタ.json` ajouté le 2026-12-12 avec son PDF et son KKML) ; les fixtures synthétiques
  `テスト節.json`, `テスト節-2.json`, `テスト節-3.json` sont dans
  [tests/fixtures/portama/](../tests/fixtures/portama/) (avec `danjukari-yushi.json`, `tenyo-bushi.json`, `puaAudioMap.json`).
  Le PDF `テスト節.pdf` est dans [tests/fixtures/portama/](../tests/fixtures/portama/) avec ses homologues JSON (2026-12-12) ; `samples/portama-pdf/` ne contient plus que des chansons réelles (7 PDF). Les fichiers
  synthétiques de test (`テスト節.kkml`, `テスト節-2.kkml`, `medley-samples.kkml`,
  et leurs rendus de référence `medley-samples-mega-p1/p2.svg`) sont dans
  [tests/fixtures/synthetic/](../tests/fixtures/synthetic/).
  Dans `tests/fixtures/synthetic/`, les SVG rendus suivent la convention `<nom du kkml>-<layout>-<font>.svg` (multi-page : `-N` en dernier), `<font>` = `@font_style` du kkml (défaut `mincho`) — voir AGENTS.md.
