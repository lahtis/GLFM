# Käyttö tekoälyavustajien kanssa

Tekoälyavustaja, joka osaa ajaa komentoja, voi hakea kielitiedot `glfm`-komennolla eikä vastaa
muistinsa varassa. Haku lukee ladatun aineiston eikä käytä verkkoa.

## Käyttöönotto

1. Asenna `glfm` niin, että avustaja löytää sen. Koodivaraston kansiossa
   [pipx](https://pipx.pypa.io/) tuo komennon käyttöön kaikissa projekteissa:
   ```bash
   pipx install --editable .
   ```
   Jos asennat sen virtuaaliympäristöön, käynnistä avustaja samassa ympäristössä. Jos `glfm show`
   on tuntematon komento, asennettu versio on liian vanha.
2. Lataa data kerran. Kuluttaja-aineisto riittää useimpiin tarpeisiin:
   ```bash
   glfm download --install
   ```
3. Tarkista, että se toimii toisen projektin kansiossa:
   ```bash
   glfm show fi --json --neighbors 5
   ```
4. Kopioi alla olevat ohjeet toiseen projektiin.

## Kopioitavat ohjeet

Lisää tämä tiedostoon, jonka avustaja lukee projektissa, esimerkiksi `AGENTS.md` tai `CLAUDE.md`.
Ohjeet ovat englanniksi, koska ne on tarkoitettu avustajalle:

```markdown
## Language data

Use the `glfm` command for facts about languages: ISO 639 codes, BCP 47 tags,
default scripts and regions, language families, related languages, plural rules and
alphabets. Do not answer them from memory.

- Look up one language: `glfm show "LANGUAGE" --json --neighbors 5`
- LANGUAGE is an ISO 639 code (`fi`, `fin`), a tag (`fi-Latn-FI`), a Glottocode
  (`finn1318`) or an English name (`Finnish`). Always put it in quotes.
- The answer is one JSON object. If it has no `error` field, it is the data of the
  language.
- `"error": "not_found"` or `"ambiguous"`: choose the right language from `matches`
  and look it up again by its `code`. If none of them is clearly right, ask the user.
- `"error": "dataset"`, or the command is missing: tell the user. Do not download or
  install anything without asking.
- An empty value means that the fact is unknown. Say so, and do not guess it.
- `related_languages` has the nearest relatives. Use them, and then `region_language`, when
  you need a fallback language. Each relative has `lang` (ISO 639-3) and `iso639_1`, which is
  empty if the language has no code of two letters.
- `default_script` and `default_region` are the most likely ones, not the only ones.

### Translating a language that you do not know well

1. Look it up without `--neighbors`, because a relative that you know can be far down the
   list: `glfm show "LANGUAGE" --json`
2. To understand the text, go through `related_languages` from the beginning and choose the
   first one that you know well. Those with `iso639_1` are the most likely ones. Use its
   words and grammar as help, but do not take the text to be in that language.
3. A small `shared_groups`, compared with the first ones of the list, means a distant
   relative, which may not help.
4. If you need a language between the two, use the relative that you chose or
   `region_language`, which often has more dictionaries and translations. It is usually not
   a relative, so it does not help to understand the words.
5. Tell the user which language you used as help, and that the translation is uncertain.
   Mark the words that you did not understand, and do not guess them. If neither field
   has a language that you know, say that you cannot translate the text.
```

## Usein tarvittavat kentät

| Kenttä | Sisältö |
| :---- | :---- |
| `iso639_1`, `iso639_2B`, `iso639_2T`, `iso639_3` | ISO 639 -koodit |
| `bcp47` | Kielitunniste, jossa ovat oletuskirjaimisto ja oletusalue |
| `name` | Englanninkielinen nimi |
| `default_script`, `default_region` | ISO 15924 -kirjaimisto ja alue |
| `written_scripts` | Kielen kaikki kirjaimistot, oletus ensimmäisenä |
| `plural_locale`, `plural_rules` | CLDR:n monikkosäännöt. Vain jos ne ovat aineistossa tai `plural_rules.json` on olemassa |
| `punctuation_locale`, `quotation_marks`, `punctuation_marks` | CLDR:n merkit. Vain jos ne ovat aineistossa tai `punctuation.json` on olemassa |
| `writing_status`, `sil_unwritten`, `scripts_in_use`, `main_script` | [Kirjoitetaanko](language-tags.md#kirjoitetut-ja-kirjoittamattomat-kielet) kieltä ja millä kirjaimistoilla. Tyhjä tila tarkoittaa, ettei asiaa tiedetä. Vain jos ne ovat aineistossa tai `writing_status.json` on olemassa |
| `alphabet_locale`, `letters`, `other_letters`, `index_letters` | CLDR:n kirjaimet välilyönnein erotettuina. Vain jos ne ovat aineistossa tai `alphabets.json` on olemassa |
| `native_name` | Nimi kielellä itsellään. Vain jos se on aineistossa tai `language_names.json` on olemassa |
| `text_direction` | `ltr` tai `rtl`. Vain jos se on aineistossa tai `language_formats.json` on olemassa |
| `date_formats` | CLDR:n päivämäärämuodot. Vain jos ne ovat aineistossa tai `language_formats.json` on olemassa |
| `time_formats` | CLDR:n kellonaikamuodot. Vain jos ne ovat aineistossa tai `region_formats.json` on olemassa |
| `format_locales` | Kielen lokaalit tiedostossa `region_formats.json` |
| `family`, `glottocode` | Glottologin kielikunta ja koodi |
| `language_type` | `L` elävä, `E` kuollut, `H` historiallinen, `A` muinainen, `C` keinotekoinen, `S` erityinen |
| `lineage_of`, `related_languages` | [Lähimmät sukulaiset](related-languages.md) lähimmästä alkaen. Vain jos ne ovat aineistossa tai `related_languages.json` on olemassa |
| `region_language` | Alueen pääkieli, joka ei yleensä ole sukulainen. Vain jos se on aineistossa tai `related_languages.json` on olemassa |

Kaikki kentät ovat sivulla [Datan rakenne](data-structure.md), ja virheet ja paluukoodit kohdassa
[Tulostus ohjelmille ja tekoälylle](cli.md#tulostus-ohjelmille-ja-tekoälylle).

## Hyvä tietää

- Ohjeen osa kääntämisestä on kieliä varten, joita avustaja ei osaa hyvin. Esimerkiksi saksa on
  sveitsinsaksan (`gsw`) sukulaisten luettelossa, mutta ei viiden ensimmäisen joukossa.
- Valitsin `--neighbors` pitää vastauksen lyhyenä. Ilman sitä `--json` antaa kaikki aineiston
  sukulaiskielet.
- `glfm show` käyttää tutkimusaineistoa, jos se on olemassa, ja muuten kuluttaja-aineistoa.
  `glfm --research` käyttää vain tutkimusaineistoa.
- Avustaja, joka ei voi ajaa komentoja, ei voi käyttää `glfm`-komentoa.

---

[Takaisin sisällysluetteloon](README.md)
