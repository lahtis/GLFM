# Asetukset

Oletukset ovat ohjelmassa itsessään. Voit muuttaa niitä tiedostossa
`~/.config/glfm/config.toml` (tai XDG-määrityksen asetuskansiossa) ja ympäristömuuttujilla:

- `~/.config/glfm/config.toml`  
- `GLFM_CONFIG`: toisen asetustiedoston polku
- Ympäristömuuttujat: `GLFM_CACHE_DIR`, `GLFM_DATA_DIR`, `GLFM_ISO_639_3_URL` jne.

Esimerkki:
```toml
config_version = 23

[sources.iso_639_3]

url = "https://iso639-3.sil.org/sites/iso639-3/files/downloads/iso-639-3.tab"

[sources.cldr]

version  = "48.0.0"

[sources.wikidata]

endpoint = "https://query.wikidata.org/sparql"

[sources.glottolog]
tree_url = "https://zenodo.org/records/24104033/files/tree_glottolog_newick.txt?download=1"
csv_url = "https://zenodo.org/records/24104033/files/glottolog_languoid.csv.zip?download=1"

[sources.wiktextract]
url = "https://kaikki.org/dictionary/raw-wiktextract-data.jsonl.gz"
filename = "raw-wiktextract-data.jsonl.gz"
timeout = 3600

[paths]

data_dir = ""        # tyhjä  =  ~/.cache/glfm/data

cache_dir = ""       # tyhjä  =  ~/.cache/glfm

output_dir = ""      # tyhjä  =  ~/.local/share/glfm
```

Koodivaraston `config.toml` näyttää oletukset. GLFM ei lue sitä itsestään: kopioi se yllä
mainittuun paikkaan tai aseta sen polku muuttujaan `GLFM_CONFIG`.

- **Julkaistut aineistot:** niiden osoitteet, SHA-256-summat ja koot ovat tiedostossa
  [`src/glfm/download.conf`](../../src/glfm/download.conf), ja `glfm download` hakee siitä
  uusimman Codebergin haarasta `main`, tai GitHubista, jos Codeberg ei vastaa. Siellä tehty muutos
  vaikuttaa heti asennettuihin ohjelmiin. Jos kummassakaan ei ole kelvollista tiedostoa, käytetään
  GLFM:n mukana asennettua, ja jo ladattu data säilyy.
  - Kun julkaiset uutta dataa, julkaise ensin tiedostot. Muuta sitten `release`, summat ja koot
    Codebergissä. GitHubissa on vain kopio, ja siellä tehdyt muutokset häviävät.
  - Tiedostoa, jossa ei ole oikeanlaisia SHA-256-summia tai `https`-osoitteita, ei käytetä.
  - Summat paljastavat rikkinäiset lataukset, mutta ne eivät auta, jos joku muu pystyy muuttamaan
    koodivarastoa. Jos haluat käyttää vain asennetun version tiedostoa, aseta kohdan
    `[download_conf]` arvoksi `url` = `""`. Omat asetuksesi kohdissa `[download.consumer]` ja
    `[download.research]` korvaavat aina haetut arvot.
- **Latausten tarkistussummat:** asetuksissa ovat julkaistujen tiedostojen SHA-256-summat, ja
  tiedostoa, jonka summa on toinen, ei tallenneta. Jos vaihdat osoitteen `url` kohdassa
  `[download.consumer]` tai `[download.research]`, vaihda myös `sha256` tai aseta sen arvoksi
  `""`, jolloin summaa ei tarkisteta. Jos vanha asetustiedosto aiheuttaa ristiriidan, poista
  siitä `url`, `sha256` ja peilipalvelimet.

## Asetusten järjestys

1. Oletukset tiedostoissa `src/glfm/config.py` ja `src/glfm/download.conf`.
2. Asetustiedosto: `GLFM_CONFIG`, tai muuten `$XDG_CONFIG_HOME/glfm/config.toml`, tai muuten
   `~/.config/glfm/config.toml`. Siinä tarvitsee olla vain ne asetukset, joita haluat muuttaa.
3. Ympäristömuuttujat. Tyhjä muuttuja ei vaikuta.

Jos asetustiedostoa ei voi lukea, siitä tulee varoitus ja käytetään oletuksia. Myös puuttuvasta,
väärästä tai vanhemmasta `config_version`-arvosta tulee varoitus.

Väärän tyyppisestä arvosta, kuten `show = 5` tai negatiivinen luku, tulee varoitus, jossa kerrotaan
asetuksen nimi. Arvoa ei käytetä, mutta muita asetuksia käytetään. Jokainen ohjelma antaa saman
varoituksen vain kerran.

## Ympäristömuuttujat

`GLFM_CONFIG` on asetustiedoston polku. Muut korvaavat kukin yhden asetuksen:

| Muuttuja | Asetus |
| :---- | :---- |
| `GLFM_ISO_639_3_URL` | `sources.iso_639_3.url` |
| `GLFM_ISO_639_3_FALLBACK_URL` | `sources.iso_639_3.fallback_url` |
| `GLFM_ISO_639_2_URL` | `sources.iso_639_2.url` |
| `GLFM_ISO_639_1_URL` | `sources.iso_639_1.url` |
| `GLFM_ISO_639_3_NAMES_URL` | `sources.iso_639_3_names.url` |
| `GLFM_ISO_639_3_MACRO_URL` | `sources.iso_639_3_macrolanguages.url` |
| `GLFM_ISO_639_5_URL` | `sources.iso_639_5.url` |
| `GLFM_CLDR_VERSION` | `sources.cldr.version` |
| `GLFM_CLDR_URL` | `sources.cldr.url` |
| `GLFM_CLDR_LANGUAGE_DATA_URL` | `sources.cldr.language_data_url` |
| `GLFM_CLDR_ALIASES_URL` | `sources.cldr.aliases_url` |
| `GLFM_CLDR_PACKAGE_URL` | `sources.cldr_package.url` |
| `GLFM_CLDR_PACKAGE_SHA256` | `sources.cldr_package.sha256` |
| `GLFM_LANGTAGS_URL` | `sources.langtags.url` |
| `GLFM_LINGUAMETA_URL` | `sources.linguameta.url` |
| `GLFM_WIKIDATA_ENDPOINT` | `sources.wikidata.endpoint` |
| `GLFM_GLOTTOLOG_TREE_URL` | `sources.glottolog.tree_url` |
| `GLFM_GLOTTOLOG_CSV_URL` | `sources.glottolog.csv_url` |
| `GLFM_WIKTEXTTRACT_URL` | `sources.wiktextract.url` |
| `GLFM_WIKTEXTTRACT_FILENAME` | `sources.wiktextract.filename` |
| `GLFM_WIKTEXTTRACT_TIMEOUT` | `sources.wiktextract.timeout` |
| `GLFM_DOWNLOAD_CONF_URL` | `download_conf.url` |
| `GLFM_CONSUMER_URL` | `download.consumer.url` |
| `GLFM_CONSUMER_SHA256` | `download.consumer.sha256` |
| `GLFM_CONSUMER_TIMEOUT` | `download.consumer.timeout` |
| `GLFM_RESEARCH_URL` | `download.research.url` |
| `GLFM_RESEARCH_SHA256` | `download.research.sha256` |
| `GLFM_RESEARCH_TIMEOUT` | `download.research.timeout` |
| `GLFM_NEAREST_DISTANCE_TYPE` | `nearest.distance_type` |
| `GLFM_NEAREST_MAX_NEIGHBORS` | `nearest.max_neighbors` |
| `GLFM_NEAREST_DECIMALS` | `nearest.decimals` |
| `GLFM_NEAREST_CHECKPOINT_INTERVAL` | `nearest.checkpoint_interval` |
| `GLFM_NEAREST_MATRIX_CHUNK_SIZE` | `nearest.matrix_chunk_size` |
| `GLFM_CONSUMER_LEFT_OUT_GROUPS` | `consumer.left_out_groups` |
| `GLFM_CONSUMER_LANGUAGE_TYPES` | `consumer.language_types` |
| `GLFM_RELATED_MAX_LANGUAGES` | `related.max_languages` |
| `GLFM_RELATED_TWO_LETTER_LANGUAGES` | `related.two_letter_languages` |
| `GLFM_RELATED_IGNORED_GROUPS` | `related.ignored_groups` |
| `GLFM_POS_STATS_WORKERS` | `pos_stats.workers` |
| `GLFM_BACKUPS_KEEP` | `backups.keep` |
| `GLFM_SHOW_NEIGHBORS` | `show.neighbors` |
| `GLFM_SHOW_MATCHES` | `show.matches` |
| `GLFM_USER_AGENT` | `http.user_agent` |
| `GLFM_HTTP_TIMEOUT` | `http.timeout` |
| `GLFM_CACHE_DIR` | `paths.cache_dir` |
| `GLFM_DATA_DIR` | `paths.data_dir` |
| `GLFM_OUTPUT_DIR` | `paths.output_dir` |
| `GLFM_LOG_LEVEL` | `logging.level` |

- `logging.level` on `DEBUG`, `INFO`, `WARNING`, `ERROR` tai `CRITICAL`. Se ei vaikuta ohjelmien
  tulostamiin tuloksiin ja yhteenvetoihin.
- `GLFM_NEAREST_DECIMALS` on luettelo, esimerkiksi `4,6`.
- Wiktextractin muuttujien nimissä on kirjoitusasu `WIKTEXTTRACT`.
- `consumer.language_types` sisältää kuluttaja-aineiston kielten tyypit, kuten `L` (elävä) ja `C`
  (keinotekoinen). Tyypit ovat kentässä `language_type`.
- `consumer.left_out_groups` sisältää niiden ryhmien Glottocode-koodit, joiden kielet eivät ole
  [kuluttaja-aineistossa](datasets.md#kuluttaja-aineisto), välilyönnein erotettuina.
- `related.ignored_groups` sisältää niiden ryhmien Glottocode-koodit, jotka eivät tee kielistä
  [sukulaisia](nearest-languages.md#sukulaiskielet), välilyönnein erotettuina.
- `pos_stats.workers` on [sanaluokkatilastoja](pos-statistics.md#prosessien-määrä) laskevien
  prosessien määrä.
- `backups.keep` on säilytettävien [varmuuskopioiden](pipeline.md#varmuuskopiot) määrä. `0`
  säilyttää kaikki.
- `http.user_agent` lähetetään jokaisen latauksen mukana. Oletus on `GLFM/`, versio ja projektin
  osoite.
- Jos vaihdat CLDR:n version, muuta `sources.cldr.version`, `url`, `language_data_url` ja
  `aliases_url`, koska versiota ei lisätä osoitteisiin. Seuraava rakennusvaihe lataa tiedoston
  uudelleen, kun sen versio tai osoite on muuttunut. Jos lataus epäonnistuu, vaihe pysähtyy ja
  vanha tiedosto säilyy.
- `sources.cldr_package` koskee vain tiedostoja `language_formats.json`, `region_formats.json`,
  `language_names.json`, `plural_rules.json`, `punctuation.json`, `alphabets.json` ja
  `scripts.json`. Kun muutat sen osoitetta `url`, muuta myös `sha256`. Tyhjää `sha256`-arvoa ei
  tarkisteta. `max_size_mb` rajoittaa latauksen ja siitä luettavien tiedostojen kokoa.
- `sources.iso_639_1`, `sources.iso_639_2` ja `sources.iso_639_3.fallback_url` ovat vain ohjelman
  `glfm.tools.build_iso_data` käytössä. Putki ottaa nämä koodit kohdasta `sources.iso_639_3`.

## Kansiot

Välimuistikansio on `paths.cache_dir`, tai muuten `$XDG_CACHE_HOME/glfm`, tai muuten
`~/.cache/glfm`. Datakansio on `paths.data_dir`, tai muuten välimuistikansion `data/`.

Valmiit aineistot ovat kansiossa `paths.output_dir`, tai muuten `$XDG_DATA_HOME/glfm`, tai muuten
`~/.local/share/glfm`. Ne eivät ole välimuistissa, koska sen voi tyhjentää.
[Putki](pipeline.md#valmiit-aineistot) ja `glfm download --install` kirjoittavat ne sinne, ja `glfm show`
lukee ne sieltä.

GLFM ei koskaan kirjoita ohjelman omaan kansioon eikä etsi aineistoja sieltä. Kansio voi siis olla
kirjoitussuojattu, kuten Debian-paketissa.

---

[Takaisin sisällysluetteloon](README.md)
