# GLFM:n dokumentaatio

JSON-muotoinen kielitietokanta ja sen tarkistusputki. Kuluttaja-aineistossa on 5 816 kieltä ja
tutkimusaineistossa 7 928 (datan versio 4.1.0), ja uralilaiset kielet ovat mukana erityisen
kattavasti. GLFM ei tarvitse muita paketteja edes datan rakentamiseen.
Tehty RSS-syötteitä, lokalisointia ja kieliteknologiaa varten.

> Muutokset ovat tiedostossa [CHANGELOG.md](../../CHANGELOG.md) (englanniksi).

Tämä on käännös [englanninkielisestä dokumentaatiosta](../en/README.md). Jos ne eroavat
toisistaan, englanninkielinen on oikea.

## Alkuun

| Sivu | Sisältö |
| :---- | :---- |
| [Ominaisuudet](features.md) | Mitä GLFM tarjoaa |
| [Vaatimukset ja asennus](installation.md) | Pythonin versiot, lisäosat, asennus PPA:sta, Debian-paketista, PyPI:stä tai lähdekoodista |
| [Pikaopas](quick-start.md) | Asenna, hae data ja lue se Pythonilla |

## Data

| Sivu | Sisältö |
| :---- | :---- |
| [Kuluttaja- ja tutkimusaineisto](datasets.md) | Valmiiden aineistojen lataaminen ja lukeminen |
| [Datan rakenne](data-structure.md) | Tiedoston `unified_languages.json` kentät |
| [Kielitunnisteet, kirjaimistot ja varakielet](language-tags.md) | Miten kirjaimistot, alueet, tunnisteet ja varakielet valitaan |
| [ISO 639-5 -koodien valinta](iso-639-5.md) | Miten kielikuntien ja ryhmien koodit valitaan |
| [Sukulaiskielet](related-languages.md) | Sukulaisten järjestys, kentät ja asetukset |
| [Sanaluokkatilastot](pos-statistics.md) | Valinnaiset tilastot Wiktextractista |
| [Tietolähteet](data-sources.md) | Lähteet ja kiitokset |

## Putki

| Sivu | Sisältö |
| :---- | :---- |
| [Putken yleiskuva](pipeline.md) | Vaiheet ja moduulit |
| [Komentorivi](cli.md) | Komento `glfm` ja putken valitsimet |
| [Käyttö tekoälyavustajien kanssa](ai.md) | Miten tekoälyavustaja hakee kielitietoja |
| [Työkalut](tools.md) | Hakutyökalu ja apuohjelmat |
| [Tarkistukset ja raportit](validation.md) | Mitä tarkistetaan ja mitä raportoidaan |
| [Asetukset](configuration.md) | `config.toml` ja ympäristömuuttujat |
| [Kansiorakenne](directory-structure.md) | Missä tiedostot ovat |

## Kehitys

| Sivu | Sisältö |
| :---- | :---- |
| [SLSA-alkuperätodistus](provenance.md) | Valinnainen todiste siitä, missä paketti on rakennettu |
| [Debian-paketti ja PPA](debian.md) | Paketin rakentaminen Debianille ja Ubuntulle |
| [Suunnitelmat](roadmap.md) | Suunnitelmat ja tunnetut viat |

## Tärkeimmät linkit

- [Varsinainen koodivarasto (Codeberg)](https://codeberg.org/lahtis/GLFM)
- [Kopio GitHubissa](https://github.com/lahtis/GLFM)
- [GLFM-lang2vec](https://codeberg.org/lahtis/GLFM-lang2vec): typologisesti lähimmät kielet omassa
  projektissaan ([miksi](related-languages.md#lähimmät-kielet-glfm-lang2vec))

## Osallistuminen ja vikailmoitukset

[https://codeberg.org/lahtis/GLFM](https://codeberg.org/lahtis/GLFM)

## Lisenssi

Copyright © 2026 Tuomas Lähteenmäki  
MIT-lisenssi. Lue lisää tiedostosta [LICENSE](../../LICENSE).
