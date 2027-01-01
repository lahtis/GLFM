# Kuluttaja- ja tutkimusaineisto

Kumpikin aineisto on yksi pakattu JSON-tiedosto, jossa on kaikki sen kielten data: myös aakkoset,
muotoilut, omakieliset nimet, monikkosäännöt ja [varakieliketjut](language-tags.md#varakielet).
Kentistä kerrotaan sivulla [Datan rakenne](data-structure.md#liitetyt-kentät). Lang2vecin
[lähimmät kielet](nearest-languages.md) ovat vain tutkimusaineistossa.

## Aineistojen lataaminen

Valmiin aineiston lataaminen ei tarvitse valinnaista lisäosaa `data`.

```bash
python3 -m glfm.download                    # kuluttaja-aineisto (1 104,3 kt versiossa 1.2.0)
python3 -m glfm.download --tier research    # tutkimusaineisto (2 528,4 kt versiossa 1.2.0)
```

> `download` **ei** kuulu putken oletusvaiheisiin.
> - `download`: aja erikseen `python3 -m glfm.download --tier consumer|research`.

- **Epäonnistuneet lataukset:** keskeytynyttä latausta, virhesivua tai tiedostoa, jossa ei ole
  kieliä, ei tallenneta. Seuraavaksi kokeillaan peilipalvelinta, ja jos sekin epäonnistuu,
  vanha tiedosto säilyy.
- **Latausten tarkistussummat:** asetuksissa ovat julkaistujen tiedostojen SHA-256-summat, ja
  tiedostoa, jonka summa on toinen, ei tallenneta. Jos vaihdat osoitteen `url` kohdassa
  `[download.consumer]` tai `[download.research]`, vaihda myös `sha256` tai aseta sen arvoksi
  `""`, jolloin summaa ei tarkisteta. Jos vanha asetustiedosto aiheuttaa ristiriidan, poista
  siitä `url`, `sha256` ja peilipalvelimet.

Komennot `glfm download` ja `glfm-download` tekevät saman kuin `python3 -m glfm.download`.

- Olemassa oleva tiedosto ladataan uudelleen vain, jos asetuksissa oleva osoite on muuttunut,
  esimerkiksi koska GLFM:n uudessa versiossa on uudempi data.
- Putken rakentamaa aineistoa ei korvata. Ei myöskään tiedostoa, jonka on ladannut niin vanha
  GLFM:n versio, ettei se tallentanut osoitetta. Valitsin `--force` korvaa ne.
- Kohdan `[download.<tier>.mirrors]` peilipalvelimia kokeillaan, kun ensimmäinen osoite ei
  toimi.
- Tiedostot tallennetaan pakattuina [aineistojen kansioon](configuration.md#kansiot), joka on
  oletuksena `~/.local/share/glfm/`. Niiden sisällä olevat
  [tarkistusraportit](validation.md#raportit-aineistojen-sisällä) kirjoitetaan niiden viereen.

Lataaminen Pythonista:

```python
from glfm.download import download_data
from glfm.errors import OperationalError

try:
    directory = download_data(tier="consumer")
except OperationalError as error:
    print(error, error.retryable)
```

`download_data` palauttaa tiedoston kansion. `retryable` kertoo, kannattaako myöhemmin yrittää
uudelleen.

## Kuluttaja-aineisto

Kuluttaja-aineistossa on vain eläviä ja keinotekoisia kirjoitettuja kieliä, ja myös niiden
sukulaiskielinä on vain sellaisia. Siitä on jätetty pois:
- kielet, joiden `language_type` ei ole asetuksessa `consumer.language_types`. Oletuksena siinä
  ovat `L` (elävä) ja `C` (keinotekoinen), joten kuolleet, muinaiset ja historialliset kielet
  jäävät pois
- kielet, joiden kirjaimistoa ei tiedetä (`written` on `false`)
- kielet, joita ei kirjoiteta tiedoston
  [`writing_status.json`](language-tags.md#kirjoitetut-ja-kirjoittamattomat-kielet) mukaan. Jos
  tila on tyhjä, kieli on mukana, koska asiaa ei tiedetä. Jos tiedosto puuttuu, varoitus
  kertoo, ettei näitä kieliä ole jätetty pois.
- viittomakielet eli asetuksessa `consumer.left_out_groups` olevan Glottologin ryhmän kielet

Siinä ovat kaikki tutkimusaineiston kentät paitsi lang2vecin kentät `nearest_languages`,
`distance_type`, `distance_source`, `distance_bases` ja `distance_decimals`. Käytä niiden sijasta
kenttää `related_languages`. Nimessä `languages_top20.json` oleva luku on ajalta, jolloin
aineistossa olivat lähimmät kielet.

```python
import gzip
import json
from pathlib import Path

cache = Path.home() / ".local/share/glfm"
with gzip.open(cache / "languages_top20.json.gz", "rt") as f:
    languages = json.load(f)

fin = languages["fin"]
print(f"bcp47: {fin['bcp47']}")           # fi-Latn-FI
print(f"family: {fin['family']}")         # Uralic
print(f"glottocode: {fin['glottocode']}") # finn1318
print(f"language_type: {fin['language_type']}")  # L

# Varakieliketju: sukulaiset ja sitten alueen pääkieli
for relative in fin["related_languages"]:
    print(relative["lang"], relative["distance_km"])
print(fin["region_language"])
```

> Julkaistussa datassa, jonka versio on 1.2.0, ei ole [liitettyjä kenttiä](data-structure.md#liitetyt-kentät),
> kuten `related_languages` ja `region_language`. Itse rakentamassasi datassa ne ovat.

## Tutkimusaineisto (enintään 100 lähintä kieltä)

Tutkimusaineistossa ovat kaikki ISO 639-3:n kielet, myös kuolleet, historialliset,
keinotekoiset ja kirjoittamattomat kielet sekä viittomakielet.

Yhden kielen tiedot näet komennolla [`glfm show`](cli.md#kielen-tietojen-näyttäminen).

```python
import gzip
import json
from pathlib import Path

# Sekä `glfm download --tier research` että `glfm pipeline`
# kirjoittavat tiedoston tänne
cache = Path.home() / ".local/share/glfm"

with gzip.open(cache / "unified_languages.json.gz", "rt") as f:
    languages = json.load(f)

fin = languages["fin"]
print(f"neighbors: {len(fin['nearest_languages'])}")  # 100

for nb in fin["nearest_languages"]:
    print(f"{nb['lang']}: {nb['distance']:.4f}")
```

---

[Takaisin sisällysluetteloon](README.md)
