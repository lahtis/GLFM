# Nearest languages

- **Nearest Language Neighbors:** Languages covered by URIEL include typologically nearest languages based on lang2vec features (syntax, phonology, inventory, family).

## Distance fields

- `distance_type` is the distance method used (`syntax_knn` by default).
  See [Distance types](#distance-types-and-their-use-cases) for available methods and their use cases.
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
  dataset keeps at most its configured top-20 entries. You can also set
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
- **RSS:** Use `fallback` chains (already provided). `nearest_languages` is supplementary.
- **NLP:** Use `syntax_knn` or `learned` for transfer learning and multilingual models.

## `distance_bases`

Lists the data sources used for the distance calculation.
The value depends on `distance_type`:

| `distance_type` | `distance_bases` |
|---|---|
| `fam` | `["Glottolog"]` |
| `syntax_knn` | `["WALS", "SSWL", "Ethnologue"]` |
| `phonology_knn` | `["WALS", "PHOIBLE", "Ethnologue"]` |
| `inventory_knn` | `["PHOIBLE", "Ethnologue"]` |
| `learned` | `["WALS", "SSWL", "PHOIBLE", "Ethnologue", "Glottolog"]` |
| `syntax_average` | `["WALS", "SSWL", "Ethnologue"]` (may produce `NaN` due to missing values; prefer `syntax_knn`) |

## Coverage limitations

URIEL (the underlying database) covers 3,709 of the 7,205 written languages in GLFM.
Languages not in URIEL receive an empty `nearest_languages` list.

As of the current release:
- 7,205 written languages total
- 3,709 have URIEL feature vectors
- 3,030 living written languages have 0 neighbors, because:
  - the language is not in URIEL (3,496 written languages total are missing from URIEL), OR
  - all neighbors were filtered out by `build_consumer_dataset.py` (e.g. neighbors are dead or unwritten).
  
This is a known limitation. If you need nearest-language data for a language not in URIEL,
consider using Glottolog-based family distance (`fam`) as a fallback.

## `distance_6`

A 6-decimal version of `distance`. Use it for precise sorting
(4-decimal values may tie) and for comparing distances across languages.

`distance` (4 decimals) is kept for backward compatibility.

---

[Back to the table of contents](README.md)
