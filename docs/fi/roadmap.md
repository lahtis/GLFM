# Suunnitelmat

GLFM:n suunnitelmat ja tunnetut viat. Kohta poistetaan, kun se on tehty, koska
[muutosloki](../../CHANGELOG.md) kertoo, mitä on tehty.

## Suunnitteilla

- **MCP-palvelin (myöhemmin):** myös tekoälyavustajat, jotka eivät voi ajaa komentoja, voisivat
  hakea kielitietoja. Komentoja ajavat avustajat käyttävät komentoa `glfm show --json`.

### CLDR:n data, jota ei aiota ottaa mukaan

- **Liput:** lippu kuuluu maalle eikä kielelle.
- **Näppäimistöasettelut ja syöttötapojen sanakirjat:** ne kuuluvat syöttötavalle, ja sanakirjoilla
  on omat lisenssinsä.
- **Sanastot ja käännösvihjeet:** ne kuuluvat projektiin
  [SHL](https://codeberg.org/lahtis/Self_Healing_Localization).

## Tunnetut viat

Ei yhtään tällä hetkellä.

## Siivottavaa

Ei mitään tällä hetkellä.

## Hyväksytyt rajoitukset

Näitä ei aiota muuttaa.

- **`lang2vec` tarvitsee vanhan `setuptools`-paketin:** se käyttää moduulia `pkg_resources`, jonka
  `setuptools`in uudemmat versiot ovat poistaneet. Siksi lisäosa `data` rajoittaa `setuptools`in
  versiota. Rajoitus on pysyvä, koska `lang2vec`iä ei enää kehitetä. Älä poista sitä.
- **DNS rebinding:** `glfm.utils.safe_http` selvittää palvelimen osoitteen kerran tarkistusta
  varten ja uudelleen yhteyttä varten. Tämä on hyväksytty, koska osoitteet tulevat tiedostosta
  `config.toml`, johon luotetaan. Katso
  [VENDORED.md](../../VENDORED.md#known-limitation--dns-rebinding).

---

[Takaisin sisällysluetteloon](README.md)
