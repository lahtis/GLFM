# Datan rakenne (`unified_languages.json`)

Jokainen kieli on JSON-objekti, jonka avain on kielen ISO 639-3 -koodi:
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
> Esimerkki on tutkimusaineistosta, ja sitä on lyhennetty. Koko JSON-tiedostossa on enintään 100
> lähintä kieltä kullekin kielelle. Kuluttaja-aineistossa ei ole kenttää `nearest_languages`
> eikä kenttiä, joiden nimen alussa on `distance_`.
> Täydellinen data on tiedostoissa `languages_top20.json.gz` ja `unified_languages.json.gz`.


- `bcp47` muodostetaan automaattisesti: `lang[-Script][-Region]`.
- `fallback` on oletusvarakieli. Se on kieli itse, jos lähteissä ei ole sille pääkieltä.
- `uralicNLP` on tosi, jos kieli kuuluu uralilaisiin kieliin.
- `written` on tosi, jos kielellä on lähteiden mukaan kirjaimisto.
- `written_scripts` sisältää kaikki kirjaimistot, jotka lähteet antavat kielelle. Ensimmäisenä
  on oletuskirjaimisto ja viimeisinä harvinaisemmat ja historialliset. Luettelo on tyhjä, jos
  kielellä ei ole oletuskirjaimistoa.
- `language_type` on SIL:n kielityyppi (L = elävä, E = kuollut, H = historiallinen, A = muinainen, C = keinotekoinen, S = erityinen).
  Huomaa: `L` noudattaa ISO 639-3:n luokitusta, ja joillakin `L`-kielillä ei ehkä ole äidinkielisiä puhujia (esimerkiksi yokuts).
- `family` on Glottologin ylimmän tason kielikunnan nimi (esimerkiksi "Uralic"), ei ISO 639-5 -koodi.
- `glottocode` on Glottologin kielikoodi (esimerkiksi "finn1318").
- `iso639_5` on kielikunnan tai ryhmän ISO 639-5 -koodi, jos Glottologin sukupuulle löytyy
  sellainen (esimerkiksi `urj` uralilaisille kielille). Se on tyhjä, jos datassa ei ole
  yksiselitteistä vastinetta.

- `official_name` on tiedostossa `wiktionary_languages.json` oleva nimi, tai muuten `name`.
- `glottolog` sisältää Glottologin metatiedot: `glottocode`, `iso639_3`, `family`, `macroarea`,
  `latitude`, `longitude`, `lineage`, `lineage_names` ja `status`. `lineage` alkaa lähimmästä
  ryhmästä ja päättyy kielikuntaan.
- `pos_stats` kertoo, montako Wikisanakirjan hakusanaa kussakin sanaluokassa on.
  Katso [Sanaluokkatilastot](pos-statistics.md).

Tekstin suunnat, muotoilut, omakieliset nimet, aakkoset, sukulaiskielet ja muu data, jonka putki
kerää omiin tiedostoihinsa, ovat [liitetyissä kentissä](#liitetyt-kentät).

Tuntematon tieto on tyhjä merkkijono, tyhjä luettelo, tyhjä objekti tai `null`.

Katso myös [Kielitunnisteet, kirjaimistot ja varakielet](language-tags.md), [ISO 639-5 -koodien valinta](iso-639-5.md) ja
[etäisyyskentät](nearest-languages.md#etäisyyskentät).

## Liitetyt kentät

Putken vaihe `merge` lisää nämä kentät jokaiseen kieleen. Kenttä puuttuu, jos sen tiedoston
tekevää vaihetta ei ole ajettu. Julkaistussa datassa, jonka versio on 1.2.0, niitä ei ole.

| Kentät | Putken tiedosto |
| :---- | :---- |
| `writing_status`, `sil_unwritten`, `scripts_in_use`, `main_script` | [`writing_status.json`](language-tags.md#kirjoitetut-ja-kirjoittamattomat-kielet) |
| `text_direction`, `date_locale`, `date_formats`, `date_numbers` | [`language_formats.json`](language-tags.md#tekstin-suunta-ja-päivämäärät) |
| `native_name`, `name_locale` | [`language_names.json`](language-tags.md#kielten-omakieliset-nimet) |
| `plural_locale`, `plural_rules` | [`plural_rules.json`](language-tags.md#monikkosäännöt) |
| `punctuation_locale`, `punctuation` | [`punctuation.json`](language-tags.md#lainausmerkit-ja-välimerkit) |
| `alphabet_locale`, `alphabets` | [`alphabets.json`](language-tags.md#aakkoset) |
| `lineage_of`, `related_languages`, `region_language` | [`related_languages.json`](nearest-languages.md#sukulaiskielet) |
| `region_formats` | [`region_formats.json`](language-tags.md#alueiden-muotoilut). Avaimet ovat lokaaleja |
| `script_properties` | [`scripts.json`](language-tags.md#kirjaimistojen-taulukko). Avaimet ovat kentän `written_scripts` kirjaimistoja |

Kenttien sisältö on sama kuin tiedostojen. `glfm show --json` näyttää kentät `punctuation`,
`alphabets` ja `region_formats` vain oletuslokaalista.

---

[Takaisin sisällysluetteloon](README.md)
