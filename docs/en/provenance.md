# SLSA provenance

The provenance is a signed file that tells from which commit a package was
built. It is opt-in: no provenance is made unless you ask for it.

The workflow `.github/workflows/generator-generic-ossf-slsa3-publish.yml` runs on
GitHub. It builds the Python package from the tag of the release, signs the
provenance and adds both to the release on GitHub.

## Turn it on

For one release, run the workflow on its tag. The release must exist on GitHub.
```bash
gh workflow run generator-generic-ossf-slsa3-publish.yml --repo lahtis/GLFM --ref TAG
```

For every release, set a repository variable. Delete it to turn this off.
```bash
gh variable set SLSA_PROVENANCE --repo lahtis/GLFM --body true
```

## What it covers

- The provenance is valid only for the package files that the workflow built.
  Another build of the same commit can have other hashes. To give the provenance
  to the users of PyPI, upload the files of the release to PyPI.
- The datasets are not covered, because they are not built on GitHub.

## Check a package

With [slsa-verifier](https://github.com/slsa-framework/slsa-verifier):
```bash
slsa-verifier verify-artifact PACKAGE_FILE --provenance-path multiple.intoto.jsonl --source-uri github.com/lahtis/GLFM --source-tag TAG
```

---

[Back to the table of contents](README.md)
