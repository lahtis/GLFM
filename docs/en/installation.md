# Requirements and installation

## Requirements

- **Python 3.11+** (tested through Python 3.14.7)
- **Core dependencies:** none (pure stdlib)  
- **Data extra:** `numpy`, `requests`, `msgpack`, `graphviz`, `lang2vec`, `setuptools<80.9`
- **Development extra:** `pytest`, `pytest-cov`, `ruff`, `mypy`, `build`, `twine`

## Installation

### 1. For users (PyPI)
If you only need the package and pre-built data:
```bash
pip install glfm
```
Then download the data (see [Quick Start](quick-start.md)).

To generate datasets or compute nearest-language data from sources, install
the optional data dependencies:
```bash
pip install "glfm[data]"
```

### 2. For developers (from source)

```bash
git clone https://codeberg.org/lahtis/GLFM.git
cd GLFM
python3 -m venv venv
source venv/bin/activate    # Linux/macOS
# venv\Scripts\activate     # Windows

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
