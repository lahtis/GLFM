# Vaatimukset ja asennus

## Vaatimukset

- **Python 3.11 tai uudempi** (testattu versioon 3.14.7 asti)
- **Ytimen riippuvuudet:** ei yhtään (pelkkä standardikirjasto)  
- **Lisäosa `data`:** `numpy`, `msgpack`, `lang2vec`, `setuptools<80.9`
- **Lisäosa `dev`:** `pytest`, `pytest-cov`, `ruff`, `mypy`, `build`, `twine`

## Asennus

### 1. Ubuntu (PPA)
```bash
sudo add-apt-repository ppa:lahtis/glfm
sudo apt update
sudo apt install glfm
```
Lataa sitten data (katso [Pikaopas](quick-start.md)).

### 2. Debian-paketti
Paketti sopii myös Linux Mintiin. Lataa tiedosto `glfm_VERSION_all.deb`
[Codebergin julkaisuista](https://codeberg.org/lahtis/GLFM/releases) ja asenna se:
```bash
sudo apt install ./glfm_*_all.deb
```
Jos haluat rakentaa paketin itse, katso [Debian-paketti ja PPA](debian.md).

### 3. Kehitys ja datan luonti (PyPI)
Käytä PyPI:tä, jos kehität ohjelmia, jotka käyttävät GLFM:ää:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install glfm
```

Jos haluat rakentaa aineistot tai laskea lähimmät kielet itse lähteistä, asenna myös datan
valinnaiset riippuvuudet. Pakettia `lang2vec` ei ole Debianissa eikä Ubuntussa.
```bash
pip install "glfm[data]"
```

### 4. GLFM:n kehittäjille (lähdekoodista)

```bash
git clone https://codeberg.org/lahtis/GLFM.git
cd GLFM
python3 -m venv .venv
source .venv/bin/activate    # Linux/macOS
# .venv\Scripts\activate     # Windows

# Asenna paketti niin, että muutokset tulevat heti käyttöön
pip install -e .

# Asenna kehityksen riippuvuudet (valinnainen)
pip install -e ".[dev]"

# Valinnainen: aineistojen rakentamisen ja lähimpien kielten laskennan riippuvuudet
pip install -e ".[data]"
```
> Huomaa: `pip install glfm` asentaa PyPI:ssä julkaistun version.
> `pip install -e .` asentaa paikallisen koodivaraston niin, että muutokset tulevat heti käyttöön.
> Älä sekoita niitä samassa ympäristössä, ellet tiedä, mitä teet.

---

[Takaisin sisällysluetteloon](README.md)
