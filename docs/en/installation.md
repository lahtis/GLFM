# Requirements and installation

## Requirements

- **Python 3.11+** (tested through Python 3.14.7)
- **Core dependencies:** none (pure stdlib)  
- **Data extra:** `numpy`, `msgpack`, `lang2vec`, `setuptools<80.9`
- **Development extra:** `pytest`, `pytest-cov`, `ruff`, `mypy`, `build`, `twine`

## Installation

### 1. Ubuntu (PPA)
```bash
sudo add-apt-repository ppa:lahtis/glfm
sudo apt update
sudo apt install glfm
```
Then download the data (see [Quick Start](quick-start.md)).

### 2. Debian package
The package is also for Linux Mint. Download the file `glfm_VERSION_all.deb` from the
[releases on Codeberg](https://codeberg.org/lahtis/GLFM/releases) and install it:
```bash
sudo apt install ./glfm_*_all.deb
```
To build the package yourself, see [Debian package and PPA](debian.md).

### 3. Development and building the data (PyPI)
Use PyPI if you develop programs with GLFM:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install glfm
```

To generate datasets or compute nearest-language data from sources, install
the optional data dependencies. `lang2vec` is not in Debian or Ubuntu.
```bash
pip install "glfm[data]"
```

### 4. For developers of GLFM (from source)

```bash
git clone https://codeberg.org/lahtis/GLFM.git
cd GLFM
python3 -m venv .venv
source .venv/bin/activate    # Linux/macOS
# .venv\Scripts\activate     # Windows

# Install package in editable mode
pip install -e .

# Install development dependencies (optional)
pip install -e ".[dev]"

# Optional: dependencies for data generation and nearest-language computation
pip install -e ".[data]"
```
> Note: pip install glfm installs the published PyPI version.
> pip install -e . installs the local repository in editable mode.
> Do not mix them in the same environment unless you know what you are doing 

---

[Back to the table of contents](README.md)
