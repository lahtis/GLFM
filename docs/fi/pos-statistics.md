# Sanaluokkatilastot

Sanaluokkatilastoihin tarvitaan noin 3 Gt Wiktextractin raakadataa. Ne **eivät** kuulu putken
oletusvaiheisiin.

1. Lataa Wiktextractin tiedosto:

```bash
python3 -m glfm.tools.download_wiktextract
```

2. Laske sanaluokkatilastot:
```bash
python3 -m glfm.tools.build_pos_stats
```
    
3. Aja putki. Rakennusvaihe lisää tiedoston `pos_stats.json` aineistoihin:
```bash
python3 -m glfm.run_full_pipeline
```

Valitsin `--with-pos` tekee kaikki kolme vaihetta yhdellä komennolla:
```bash
python3 -m glfm.run_full_pipeline --with-pos
```

Tiedostoa ei ladata uudelleen, jos se on jo olemassa. Ohjelman `download_wiktextract` valitsin
`--force` korvaa sen.

## Prosessien määrä

Rivejä lasketaan monessa prosessissa yhtä aikaa, ja yksi lisäprosessi purkaa tiedostoa. Prosessien
määrä ei vaikuta tulokseen.

- [Asetus](configuration.md) `pos_stats.workers` on laskevien prosessien enimmäismäärä,
  oletuksena `8`. Niitä ei ole koskaan enempää kuin tietokoneessa on ytimiä. `0` käyttää kaikkia
  ytimiä ja `1` vain yhtä.
- `--workers` antaa määrän yhdelle ajolle:
  ```bash
  python3 -m glfm.tools.build_pos_stats --workers 4
  ```
- Suuri määrä ei auta, koska gzip-tiedoston voi purkaa vain yhdessä prosessissa.
- Jokainen prosessi tarvitsee muistia muutamalle tiedoston lohkolle. Jos muisti loppuu, käytä
  vähemmän prosesseja tai pienennä asetusta `pos_stats.block_size_mb`.

## Mitä lasketaan

Hakusanat lasketaan Wiktextractin kenttien `lang_code` ja `pos` mukaan. Kaksikirjaimiset koodit
muutetaan ISO 639-3 -koodeiksi, kun aineistot rakennetaan.

Ilman sanaluokkadataa `pos_stats` on jokaisella kielellä tyhjä `{}`.

---

[Takaisin sisällysluetteloon](README.md)
