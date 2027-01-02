# Related languages

The `related` step of the pipeline writes `related_languages.json`, and the `merge` step adds
its fields to the datasets. Build only it, and add
it to the datasets, with:
```bash
glfm pipeline --only related merge consumer report output
```
The list is also the [fallback chain](language-tags.md#fallback) of the language.
`glfm show` shows the first relatives. The file has every language.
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
- `glfm show --json` adds `iso639_1`, the code of two letters, to each relative. In the datasets,
  look it up with `lang`.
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

## Nearest languages (GLFM-lang2vec)

The relatives tell about the history of the languages. The typologically nearest languages, which
have similar structures even if they are not related, are computed with `lang2vec` in a project of
its own: [GLFM-lang2vec](https://codeberg.org/lahtis/GLFM-lang2vec).

GLFM had them before version 4.0.0. They were moved for these reasons:

- The values were not right for translation APIs. They compare the structures of the languages, so
  the nearest language could be one that is not related at all, and it does not tell which language
  to use instead of another. For that, use `related_languages` and `region_language`.
- `lang2vec` is not being developed further. It works only with an old version of `setuptools`,
  because it imports `pkg_resources`, which the newer versions have removed.
- It was the reason why building the data needed other packages, such as `numpy`. Now GLFM builds
  the data without them, and the Debian package can also do it.

Both projects install a package with the name `glfm`, so install GLFM-lang2vec in a virtual
environment of its own. `pip install glfm` installs GLFM.

---

[Back to the table of contents](README.md)
