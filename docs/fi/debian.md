# Debian-paketti ja PPA

Kansio `debian/` tekee paketin `glfm`. Siinä ovat Python-kirjasto sekä komennot `glfm` ja
`glfm-download`, mutta ei dataa: hae se komennolla `glfm download --install`. Lähimpien kielten laskenta
tarvitsee paketin `lang2vec`, jota ei ole Debianissa.

Rakentamiseen tarvittavat ohjelmat:
```bash
sudo apt install debhelper devscripts dh-python dput pybuild-plugin-pyproject python3-all python3-pytest python3-setuptools python3-wheel
```

## Versio

Tiedoston `debian/changelog` ylimmän version on oltava sama kuin tiedostossa
`src/glfm/_version.py`. Testi tarkistaa sen. Vaihda julkaisua varten molemmat ja kirjoita
julkaisun muutokset tiedostoon `debian/changelog`.

## Paketti tälle tietokoneelle

```bash
scripts/build-deb.sh
```
Ohjelma ajaa testit ja kirjoittaa paketin kansioon `dist/DEBIAN/<version>/`. Se käyttää työkansion
tiedostoja eikä korvaa pakettia, joka on jo olemassa.

## Paketit PPA:han

Kirjoita asetuksesi tiedostoon `scripts/ppa.conf`. Tiedosto ei ole gitissä:
```sh
# Launchpadin PPA, johon --upload lähettää paketit
ppa="ppa:owner/name"
# Ubuntun julkaisut, joille paketit tehdään. Niissä on oltava Python 3.11 tai uudempi.
series="noble resolute"
```
Ilman tiedostoa anna samat arvot valitsimilla `--ppa` ja `--series`.

Näytä, mitä rakennettaisiin:
```bash
scripts/publish-ppa.sh --dry-run
```
Rakenna ja allekirjoita paketit kansioon `dist/PPA/<version>/`:
```bash
scripts/publish-ppa.sh
```
Valitsimella `--upload` ohjelma myös lähettää ne Launchpadiin. Kerran lähetettyä versiota ei voi
lähettää uudelleen.

Paketit rakennetaan version tagista, esimerkiksi `v.1.2.0`, `v1.2.0` tai `1.2.0`. Tagissa on oltava
kansio `debian/`. Valitsin `--git-ref` rakentaa jonkin muun commitin, ja valitsimella `--unsigned`
voit kokeilla rakentamista ilman avainta.

---

[Takaisin sisällysluetteloon](README.md)
