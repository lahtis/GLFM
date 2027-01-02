# Sukulaiskielet

Putken vaihe `related` kirjoittaa tiedoston `related_languages.json`, ja vaihe `merge` lisää sen kentät
aineistoihin.
Näin rakennat vain sen ja lisäät sen aineistoihin:
```bash
glfm pipeline --only related merge consumer report output
```
Luettelo on myös kielen [varakieliketju](language-tags.md#varakielet). `glfm show` näyttää
ensimmäiset sukulaiskielet. Tiedostossa on jokainen kieli. Tämä esimerkki on keksitty:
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

- `group` on pienimmän sellaisen ryhmän Glottocode, jossa ovat molemmat kielet.
- `shared_groups` kertoo, montako yhteistä ryhmää kielillä on kielikunnasta alkaen. Ensimmäisinä ovat
  kielet, joilla niitä on eniten. Vertaa lukuja vain saman kielikunnan sisällä, koska jotkin kielikunnat
  on jaettu useampiin ryhmiin kuin toiset.
- `distance_km` on Glottologin koordinaattien välinen matka maan pintaa pitkin. Se ratkaisee niiden
  kielten järjestyksen, joilla on yhtä monta yhteistä ryhmää. Se on `null`, jos jommankumman paikkaa ei
  tiedetä, ja nämä kielet ovat viimeisinä. Jokaisella kielellä on kartalla vain yksi piste, vaikka sitä
  puhuttaisiin laajalla alueella.
- `glfm show --json` lisää jokaiseen sukulaiseen kaksikirjaimisen koodin `iso639_1`. Aineistoissa sen
  saa hakemalla kielen koodilla `lang`.
- `lineage_of` on kieli, jonka paikkaa sukupuussa käytettiin. Yleensä se on kieli itse. Useimpia
  makrokieliä ei ole Glottologissa, joten ne saavat sen kielen paikan, jota CLDR käyttää niistä,
  esimerkiksi viro (`est`) yleisviron (`ekk`) paikan. Se on tyhjä, jos kieli ei ole missään sukupuun
  ryhmässä.
- `region_language` on kielen alueen pääkieli, esimerkiksi espanja Meksikon kielille. Se on kentän
  `default_region` todennäköisin kieli CLDR:ssä. CLDR antaa englannin alueille, joille sillä ei ole
  sääntöä, kuten Australialle. Alueella on vain yksi pääkieli, ja se voi olla kieli itse. Se on tyhjä,
  jos aluetta ei tiedetä tai se on koko maailma.

Muiden kielten sukulaisina on vain kuluttaja-aineiston kieliä. Kielellä, jolla ei ole sukupuussa
sukulaisia, kuten baskilla, on tyhjä luettelo. Järjestys kertoo kielten historiasta eikä siitä, kuinka
hyvin puhujat ymmärtävät toisiaan.

Asetuksen `related.ignored_groups` ryhmät eivät tee kielistä sukulaisia. Ne ovat Glottologin ryhmiä,
jotka kertovat vain, että kielet ovat viittomakieliä. Niiden sisällä olevat pienemmät ryhmät otetaan
huomioon. `related.max_languages` on lähimpien sukulaisten määrä. Jos niistä harvemmalla kuin
`related.two_letter_languages` kielellä on kaksikirjaiminen koodi (`iso639_1`), luettelon loppuun
lisätään muista sukulaisista lähimmät, joilla on sellainen, joten luettelo voi olla hieman pidempi.
Joissakin kielikunnissa ei ole sellaisia kieliä.

## Lähimmät kielet (GLFM-lang2vec)

Sukulaiset kertovat kielten historiasta. Typologisesti lähimmät kielet ovat rakenteeltaan
samanlaisia, vaikka ne eivät olisi sukua toisilleen. Ne lasketaan `lang2vec`-paketilla omassa
projektissaan: [GLFM-lang2vec](https://codeberg.org/lahtis/GLFM-lang2vec).

Ne olivat GLFM:ssä ennen versiota 4.0.0. Ne siirrettiin näistä syistä:

- Arvot eivät olleet oikeita käännösrajapinnoille. Ne vertaavat kielten rakenteita, joten lähin kieli
  saattoi olla sellainen, joka ei ole lainkaan sukua, eikä se kerro, mitä kieltä voi käyttää toisen
  sijasta. Käytä siihen kenttiä `related_languages` ja `region_language`.
- `lang2vec`-pakettia ei enää kehitetä. Se toimii vain vanhan `setuptools`-version kanssa, koska se
  käyttää `pkg_resources`-moduulia, joka on poistettu uudemmista versioista.
- Sen takia aineistojen rakentamiseen tarvittiin muita paketteja, kuten `numpy`. Nyt GLFM rakentaa
  aineistot ilman niitä, ja myös Debian-paketti pystyy siihen.

Molemmat projektit asentavat paketin, jonka nimi on `glfm`, joten asenna GLFM-lang2vec omaan
virtuaaliympäristöönsä. `pip install glfm` asentaa GLFM:n.

---

[Takaisin sisällysluetteloon](README.md)
