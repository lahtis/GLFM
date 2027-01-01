# Data Structure (`unified_languages.json`)

Each language is represented as a JSON object keyed by its ISO 639-3 code:
```json
"fin": {
  "bcp47": "fi-Latn-FI",
  "default_region": "FI",
  "default_script": "Latn",
  "distance_bases": ["WALS", "SSWL", "Ethnologue"],
  "distance_decimals": [4, 6],
  "distance_source": "lang2vec / URIEL",
  "distance_type": "syntax_knn",
  "fallback": "fin",
  "family": "Uralic",
  "glottocode": "finn1318",
  "glottolog": {  },
  "id": "fin",
  "iso639_1": "fi",
  "iso639_2B": "fin",
  "iso639_2T": "fin",
  "iso639_3": "fin",
  "iso639_5": "urj",
  "language_type": "L",
  "name": "Finnish",
  "nearest_languages": [
    {"lang": "izh", "distance": 0.0097, "distance_6": 0.009709},
    {"lang": "vep", "distance": 0.0097, "distance_6": 0.009709},
    ...
  ],
  "official_name": "Finnish",
  "pos_stats": {},
  "uralicNLP": true,
  "written": true,
  "written_scripts": ["Latn"]
}
```
> The example above is abbreviated for readability. The full JSON contains
> up to 20 neighbors (consumer) or 100 neighbors (research) per language.
> See `languages_top20.json.gz` and `unified_languages.json.gz` for the complete data.


- `bcp47` is automatically generated: `lang[-Script][-Region]`.
- `fallback` is the default fallback language.
- `uralicNLP` is true if the language belongs to the Uralic/Finno-Ugric family.
- `written_scripts` lists all known writing scripts.
- `language_type` is SIL Language Type (L = Living, E = Extinct, H = Historical, A = Ancient, C = Constructed).
  Note: `L` follows ISO 639-3 classification; some languages classified as `L` may have no native speakers (e.g. Yokuts).
- `family` is the Glottolog top-level family name (e.g. "Uralic"), not an ISO 639-5 code.
- `glottocode` is Glottolog language code (e.g. "finn1318").
- `iso639_5` is an ISO 639-5 family/group code when the Glottolog lineage
  maps to one (e.g. `urj` for Uralic); it is empty when the data has no
  unambiguous match.

See also [ISO 639-5 family and group assignment](iso-639-5.md) and the
[distance fields](nearest-languages.md#distance-fields).

---

[Back to the table of contents](README.md)
