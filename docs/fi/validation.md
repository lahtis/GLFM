# Tarkistukset ja raportit

- **Tarkistusputki:** Automaattiset tarkistukset ISO-koodeille, BCP-47-tunnisteille, varakielille, sanaluokkatilastoille, Glottologin datalle, aineistoille ja kielten tiedostoille.  

- **Tarkistusraportit:** Markdown- ja HTML-raporteissa kerrotaan, ovatko koodit luettelossa, mikä on ISO 639-5:n kattavuus, mitä Glottologin lähdettä käytettiin, mitä metatietojen tarkistuksissa löytyi ja kuinka monella kielellä on sukupuu.

Nämä [putken](pipeline.md) vaiheet tarkistavat datan ja raportoivat siitä:

| Vaihe | Moduuli | Kuvaus |
| :---- | :---- | :---- |
| bcp47 | `glfm.tools.validate_bcp47` | Tarkistaa BCP-47-tunnisteet |
| fallbacks | `glfm.tools.validate_fallbacks` | Tarkistaa varakielet |
| iso | `glfm.tools.validate_iso_consistency` | Tarkistaa ISO-koodit |
| pos | `glfm.tools.validate_pos_stats` | Tarkistaa sanaluokkatilastot |
| glotto | `glfm.tools.validate_glottolog` | Tarkistaa Glottologin datan |
| datasets | `glfm.tools.validate_datasets` | Tarkistaa aineistot ja niiden lähimmät kielet |
| files | `glfm.tools.validate_language_files` | Tarkistaa kirjoitustiedot, muotoilut, nimet, monikkosäännöt, merkit, aakkoset, kirjaimistot ja sukulaiskielet |
| report | `glfm.tools.generate_report` | Tekee raportit |
| output | `glfm.tools.copy_datasets` | Kopioi tarkistetut aineistot ja niiden raportit kansioon `~/.local/share/glfm/` |
| viz | `glfm.tools.visualize_fallbacks` | Piirtää varakielten kuvaajan (valinnainen) |

Tiedostot kirjoitetaan datakansion kansioon `validation/`, joka on oletuksena
`~/.cache/glfm/data/validation/`:

| Tiedosto | Sisältö |
| :---- | :---- |
| `unified_languages_validation_report.md`, `.html` | Tutkimusaineiston raportti |
| `languages_top20_validation_report.md`, `.html` | Kuluttaja-aineiston raportti |
| `validation_errors.json` | Molempien raporttien virheet ja kattavuusluvut kohdissa `research` ja `consumer` |
| `iso_errors.json`, `fallback_errors.json`, `glottolog_errors.json`, `pos_stats_errors.json`, `dataset_errors.json`, `language_file_errors.json` | Yhden tarkistuksen virheet. Tarkistus poistaa vanhan tiedostonsa, jos virheitä ei ole |
| `consumer_iso_errors.json`, `consumer_fallback_errors.json`, `consumer_glottolog_errors.json`, `consumer_pos_stats_errors.json` | Samat kuluttaja-aineistosta |
| `fallback_graph.dot` | Varakielten kuvaaja. Kirjoitetaan vain, jos jonkin kielen varakieli on toinen kieli |

Kummallakin aineistolla on oma raporttinsa, jossa ovat sen oma kielten määrä ja oma kattavuus.
Raporttivaihe ajaa BCP-47-tunnisteiden, varakielten, ISO-koodien, sanaluokkatilastojen ja
Glottologin tarkistukset molemmille aineistoille. Aineistojen ja kielten tiedostojen tarkistukset
ajetaan kerran, koska ne vertaavat aineistoja ja tiedostoja toisiinsa. Niiden tulokset ovat
molemmissa raporteissa merkinnöillä "both" ja "shared".

Kuluttaja-aineiston raportti kertoo myös, mitä siitä puuttuu tutkimusaineistoon verrattuna: montako
kieltä on jätetty pois ja miksi, mitkä kentät on jätetty pois ja monellako kielellä on vähemmän
sukulaiskieliä. Luvut lasketaan näistä kahdesta aineistosta.

Kun tarkistus on oma vaiheensa, se tarkistaa tutkimusaineiston.

Raporteissa on vain tiedostojen nimet eikä niiden kansioita, koska kansioista voi näkyä käyttäjän
nimi.

## Raportit aineistojen sisällä

Kummankin pakatun aineiston sisällä on sen oma raportti Markdown- ja HTML-muodossa, jotta raportti
kulkee aina datan mukana. Raportit ovat gzip-otsakkeen lisäkentässä alikenttinä `GM` ja `GH`. JSONia
lukevat ohjelmat ohittavat ne, joten niille mikään ei muutu. Jos tiedoston purkaa ja pakkaa
uudelleen, raportit häviävät siitä.

`glfm download --install` ja vaihe output kirjoittavat ne myös aineiston viereen, esimerkiksi nimellä
`languages_top20_validation_report.md`. Näin luet ne Pythonilla:

```python
from pathlib import Path

from glfm.packages import read_reports

dataset = Path.home() / ".local/share/glfm/languages_top20.json.gz"
reports = read_reports(dataset.read_bytes())
if ".md" in reports:
    print(reports[".md"].decode("utf-8"))
```

## Esimerkki raportista

Tutkimusaineiston raportti, tehty 1.1.2027:
```text
# GLFM Research Dataset – Validation Report
**Generated:** 2027-01-01 17:31:22 UTC

**Dataset:** unified_languages.json

## Summary
- Total languages: **7928**
- BCP‑47 validation: OK
- Fallback validation: OK
- ISO validation: OK
- ISO 639-5 registry check: OK
- POS statistics validation: OK
- Glottolog validation: OK
- Datasets (both) validation: OK
- Language files (shared) validation: OK
- Glottolog source: **glottolog_official**
- Glottolog source records: **7703**; source lineages: **7654**
- ISO 639-5 assignment: **5311/7928** (67.0%)
- ISO 639-5 registry codes: **115**
- Glottocode records: **7597/7928**; lineages: **7550/7928**

---

## BCP‑47 Validation Output
INFO Reading: unified_languages.json
BCP-47 validation OK

## Fallback Validation Output
INFO Reading: unified_languages.json
All fallback chains are valid.

## ISO Validation Output
INFO Reading: unified_languages.json
INFO Loaded 115 ISO 639-5 family/group codes
All ISO codes are valid.

## POS statistics Validation Output
INFO Reading: unified_languages.json
POS stats validation OK

## Glottolog Validation Output
INFO Reading: unified_languages.json
Glottolog validation OK

## Datasets (both) Validation Output
INFO Reading: unified_languages.json
INFO Reading: languages_top20.json
Datasets validation OK

## Language files (shared) Validation Output
INFO Reading: writing_status.json
INFO Reading: language_formats.json
INFO Reading: region_formats.json
INFO Reading: language_names.json
INFO Reading: plural_rules.json
INFO Reading: punctuation.json
INFO Reading: alphabets.json
INFO Reading: related_languages.json
INFO Reading: scripts.json
Language files validation OK

---
```

## Mitä tarkistetaan

- **BCP-47:** tunnisteen muoto, ja ettei siinä ole osaa `UNKNOWN` tai `001`.
- **Varakielet:** jokaisella kielellä on varakieli, joka on olemassa, eivätkä ketjut kierrä kehää.
- **ISO:** koodien muoto, ja että `iso639_5` on ISO 639-5:n luettelossa.
- **Sanaluokkatilastot:** määrät ovat kokonaislukuja eivätkä negatiivisia.
- **Glottolog:** makroalue, koordinaatit, Glottocode-koodit ja sukupuu.
- **Aineistot:** koodit, tunnisteet ja kirjaimistot vastaavat toisiaan, ja lähimmät kielet ovat
  olemassa, järjestyksessä ja vain kerran. Kuluttaja-aineistossa ovat täsmälleen oikeat kielet, ja
  niiden data on sama kuin tutkimusaineistossa ilman lang2vecin dataa. Pakatuissa tiedostoissa on
  sama data kuin muissa.
- **Kielten tiedostot:** tiedostoissa `writing_status.json`, `language_formats.json`,
  `region_formats.json`, `language_names.json`, `plural_rules.json`, `punctuation.json`,
  `alphabets.json` ja `related_languages.json` on jokainen kieli, ja niissä mainituilla lokaaleilla
  on dataa. Sukulaiskielet ovat olemassa, järjestyksessä ja vain kerran. Tutkimusaineistossa on sama
  data kuin näissä tiedostoissa ja tiedostossa `scripts.json`.
- **Kirjaimistot:** tiedoston `scripts.json` koodit ja arvot ovat oikeanlaisia, ja jokaisella
  kielellä on oletuskirjaimistonsa suunta.

Puuttuva kielten tai kirjaimistojen tiedosto ei ole virhe, koska sen tekevä vaihe on valinnainen,
mutta raportti kertoo, ettei sitä tarkistettu.

Tarkistukset testaavat, että data on ehjää eikä ole ristiriidassa itsensä kanssa. Ne eivät voi
kertoa, onko jonkin lähteen antama tieto totta.

Tarkistuksen voi ajaa myös yksin. Sen paluukoodi on 1, jos se löytää virheitä:
```bash
python3 -m glfm.tools.validate_bcp47 --input unified_languages.json
```

Varakielten kuvaajan piirtämistä varten asenna [Graphviz](https://graphviz.org/):
```bash
dot -Tsvg ~/.cache/glfm/data/validation/fallback_graph.dot -o fallback_graph.svg
```

---

[Takaisin sisällysluetteloon](README.md)
