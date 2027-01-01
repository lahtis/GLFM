# Nearest languages

GLFM has two lists of languages that are near a language:

| List | Near means | Source |
| :---- | :---- | :---- |
| `nearest_languages` | A similar structure. The languages can be unrelated | lang2vec / URIEL |
| [`related_languages`](#related-languages) | The same branch of the family tree, and then a short distance on the map | Glottolog |

- **Nearest Language Neighbors:** Languages covered by URIEL include typologically nearest languages based on lang2vec features (syntax, phonology, inventory, family).

The distance is the mean squared difference of the lang2vec features of two
languages: 0 means that all features are the same. When the features are only 0
and 1, as in `syntax_knn`, it is the share of the features that differ.

Only the features that are known for both languages are compared. The types with
missing values, such as `syntax_wals` and `syntax_average`, can therefore give a
small distance that is based on few features. Languages that have no known
features in common are not neighbors.

## Distance fields

- `distance_type` is the distance method used (`syntax_knn` by default).
  See [Distance types](#distance-types-and-their-use-cases) for available methods and their use cases.
  Languages that are not written get no neighbors: their `distance_type`,
  `distance_source` and `distance_bases` are empty, and they have no `distance_decimals`.
- `distance_source` is the upstream source of the distance computation (`lang2vec / URIEL`).
- `distance_bases` lists the data sources used for the distance calculation.
  The value depends on `distance_type` (see [`distance_bases`](#distance_bases)).
- `distance_decimals` lists the decimal precisions stored in `nearest_languages`.
  Currently `[4, 6]`: `distance` (4 decimals) and `distance_6` (6 decimals).
- `nearest_languages` ranks typologically nearest written languages by distance
  (up to `max_neighbors`, default 100 for research, 20 for consumer).
  Each entry contains `lang`, `distance` (4 decimals), and `distance_6` (6 decimals).
- Choose the research neighbor count with `--max-neighbors N` when running
  the full pipeline or the compute command. The default is 100; the consumer
  dataset keeps at most 20 of them. You can also set
  `max_neighbors` under `[nearest]` in `config.toml`.
- The computation still compares every eligible language pair to find the
  nearest neighbors. `max_neighbors` controls how many results are stored;
  `--matrix-chunk-size` controls how much of the distance matrix is in memory.
- `distance_6` is a 6-decimal version of `distance`. Use it for precise sorting,
  since 4-decimal values may tie.

## Choose how many nearest languages to store

```bash
python3 -m glfm.run_full_pipeline --max-neighbors 50
```
The default is 100 for the research dataset. Set `max_neighbors = 50` under
`[nearest]` in `config.toml` to make this the default for future runs. For a
direct compute run, use:
```bash
python3 -m glfm.tools.compute_nearest_languages --max-neighbors 50
```

In the full pipeline, the consumer dataset always has at most 20 neighbors. To
build another one, use `-k`, which also changes the name of the file:
```bash
python3 -m glfm.tools.build_consumer_dataset -k 10    # languages_top10.json.gz
```

## Choose the distance type

Set `distance_type` under `[nearest]` in `config.toml`, or use the option of the
compute command. The full pipeline has no option for it.
```bash
python3 -m glfm.tools.compute_nearest_languages --distance-type fam
```
The command replaces `unified_languages.json` and first
[copies the old files](pipeline.md#backups), if they have nearest languages. Use `--output` to write to another file and `--no-backup` to leave
out the copy.

## Memory use and checkpoints

Nearest-language computation requires the `data` extra. It calculates
pairwise distances in row chunks instead of keeping the full distance
matrix in memory. Reduce the chunk size on memory-limited machines; progress
is checkpointed so an interrupted run can resume:

```bash
python3 -m glfm.run_full_pipeline --matrix-chunk-size 16 --checkpoint-interval 100
```
`--matrix-chunk-size` defaults to 128 rows. Smaller values reduce peak
distance-matrix memory. `--checkpoint-interval` defaults to 1000 languages;
smaller values save progress more often. Both options are also available
when running `glfm.tools.compute_nearest_languages` directly.

The checkpoint is `nearest_languages.checkpoint.json` in the data directory. It
is used only with the same version of GLFM, the same languages in the same order, and
the same `distance_type`, `decimals` and number of neighbors. Otherwise the
computation starts from the beginning, and the log tells what has changed. The
checkpoint is removed when the computation is ready.

## Distance types and their use cases

GLFM provides nearest-language data using different distance types.
The `distance_type` field in each language entry tells which one was used.

| `distance_type` | Measures | Best for | Limitations |
|---|---|---|---|
| `fam` | Language family (Glottolog) | Family relationships, historical linguistics | Identical values for all languages in the same family; poor for isolates |
| `syntax_knn` | Syntactic similarity (WALS, SSWL, Ethnologue) | NLP transfer learning, typological comparison | Does not reflect cultural or geographic proximity |
| `phonology_knn` | Phonological similarity (WALS, PHOIBLE) | Speech technology, pronunciation modeling | Limited to languages in PHOIBLE |
| `inventory_knn` | Sound inventory (PHOIBLE) | Phoneme-level NLP | Limited coverage |
| `geo` | Geographic distance (Glottolog) | Localization, regional grouping | Not a linguistic measure |
| `learned` | Learned embeddings (Malaviya et al.) | General-purpose similarity | Requires more computation |

**Recommendation by use case:**

- **Localization:** Use `fam` or `geo` for cultural/regional proximity. `syntax_knn` may mislead (e.g. Estonian ranks 8th for Finnish).
- **Fallbacks, also for RSS:** Use `related_languages`, the [fallback chain](language-tags.md#fallback). `nearest_languages` can have unrelated languages.
- **NLP:** Use `syntax_knn` or `learned` for transfer learning and multilingual models.

## `distance_bases`

Lists the data sources used for the distance calculation.
The value depends on `distance_type`:

| `distance_type` | `distance_bases` |
|---|---|
| `fam` | `["Glottolog"]` |
| `geo` | `["Glottolog"]` |
| `syntax_knn` | `["WALS", "SSWL", "Ethnologue"]` |
| `phonology_knn` | `["WALS", "PHOIBLE", "Ethnologue"]` |
| `inventory_knn` | `["PHOIBLE", "Ethnologue"]` |
| `learned` | `["WALS", "SSWL", "PHOIBLE", "Ethnologue", "Glottolog"]` |
| `syntax_average` | `["WALS", "SSWL", "Ethnologue"]` (has missing values; prefer `syntax_knn`) |

## Coverage limitations

URIEL (the underlying database) covers 3,709 of the 7,205 written languages in GLFM.
Languages not in URIEL receive an empty `nearest_languages` list.

In the data of version 1.2.0:
- 7,205 written languages total
- 3,709 have URIEL feature vectors
- 3,496 written languages are missing from URIEL
- 3,030 of them are living languages, which have 0 neighbors in the consumer dataset

`build_consumer_dataset.py` also leaves out neighbors that are dead or
unwritten, so a language can have fewer than 20 neighbors.
  
This is a known limitation, and it applies to every `distance_type`, also to `fam`.
If you need related languages for a language that is not in URIEL, use
[`related_languages`](#related-languages).

## `distance_6`

A 6-decimal version of `distance`. Use it for precise sorting
(4-decimal values may tie) and for comparing distances across languages.

`distance` (4 decimals) is kept for backward compatibility.

## Related languages

The `related` step of the pipeline writes `related_languages.json`, and the `merge` step adds
its fields to the datasets. It does not need
lang2vec or other packages, and it does not change `nearest_languages`. Build only it with:
```bash
glfm pipeline --only related
```
The list is also the [fallback chain](language-tags.md#fallback) of the language.
`glfm show` shows the relatives after the nearest languages. The file has every language.
This example is made up:
```json
{
  "aaa": {
    "lineage_of": "aaa",
    "related_languages": [
      {"lang": "bbb", "group": "abcd1234", "shared_groups": 3, "distance_km": 120},
      {"lang": "ccc", "group": "efgh1234", "shared_groups": 2, "distance_km": 15}
    ],
    "region_language": "ddd"
  }
}
```

- `group` is the Glottocode of the smallest group that has both languages.
- `shared_groups` tells how many groups they share, counted from the family. The languages
  that share the most are first. Compare it only inside one family, because some families
  have been divided into more groups than others.
- `distance_km` is the distance of the coordinates of Glottolog along the surface of the
  Earth. It decides the order of the languages that share as many groups. It is `null` if a
  place is not known, and these languages are last. Each language has only one point on
  the map, also if it is spoken in a large area.
- `lineage_of` is the language whose place in the tree was used. It is usually the language
  itself. Glottolog does not have most of the macrolanguages, so they get the place of the language
  that CLDR uses for them, such as Standard Estonian (`ekk`) for Estonian (`est`). It is
  empty if the language is in no group of the tree.
- `region_language` is the main language of the region of the language, for example Spanish
  for the languages of Mexico. It is the most likely language of `default_region` in CLDR.
  CLDR gives English for the regions that it has no rule for, such as Australia. There is
  only one language for a region, and it can be the language itself. It is empty if the
  region is not known or is the whole world.

Only the languages of the consumer dataset are relatives of others. A
language without relatives in the tree, such as Basque, has an empty list. The order tells
about the history of the languages, and not how well their speakers understand each other.

The groups in the setting `related.ignored_groups` do not make languages relatives. They are
the groups of Glottolog that only tell that the languages are sign languages. The smaller
groups inside them do count. `related.max_languages` is the number of the nearest relatives. If fewer than
`related.two_letter_languages` of them have a code of two letters (`iso639_1`), the nearest
of the other relatives with such a code are added to the end, so the list can be a little
longer. Some families have no such languages.

---

[Back to the table of contents](README.md)
