# Debian package and PPA

The folder `debian/` makes the package `glfm`. It has the Python library and the
commands `glfm` and `glfm-download`, but not the data: fetch it with `glfm download --install`.
Computing the nearest languages needs `lang2vec`, which is not in Debian.

The building tools:
```bash
sudo apt install debhelper devscripts dh-python dput pybuild-plugin-pyproject python3-all python3-pytest python3-setuptools python3-wheel
```

## Version

The version at the top of `debian/changelog` must be the same as in
`src/glfm/_version.py`. A test checks it. Change both for a release, and write the
changes of the release to `debian/changelog`.

## Package for this computer

```bash
scripts/build-deb.sh
```
The script runs the tests and writes the package to `dist/DEBIAN/<version>/`. It uses the
files of the working tree, and it does not replace a package that exists already.

## Packages for a PPA

Write your settings to `scripts/ppa.conf`. The file is not in git:
```sh
# Launchpad PPA where --upload sends the packages
ppa="ppa:owner/name"
# Ubuntu series to build for. They must have Python 3.11 or newer.
series="noble resolute"
```
Without the file, give the same values with `--ppa` and `--series`.

Show what would be built:
```bash
scripts/publish-ppa.sh --dry-run
```
Build and sign the packages into `dist/PPA/<version>/`:
```bash
scripts/publish-ppa.sh
```
With `--upload`, the script also sends them to Launchpad. A version that has been sent
cannot be sent again.

The packages are built from the tag of the version, such as `v.1.2.0`, `v1.2.0` or
`1.2.0`. The tag must have the `debian/` folder. Use `--git-ref` to build another
commit, and `--unsigned` to try the build without a key.

---

[Back to the table of contents](README.md)
