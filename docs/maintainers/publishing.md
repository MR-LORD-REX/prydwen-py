# Publishing and GitHub Pages

The documentation mirrors the reference project's overview/getting-started/guides/reference/maintainers organization. MkDocs Material builds it into a static site; no Python server is needed after deployment.

## Preview locally

```console
python -m pip install -e ".[docs]"
python -m mkdocs serve
```

For a production artifact, run `python -m mkdocs build --strict`. Generated files are in `site/`, which stays out of git.

## GitHub Pages

Push this repository to GitHub, then open **Settings > Pages > Build and deployment > Source** and choose **GitHub Actions**. The `docs.yml` workflow builds the site and publishes the artifact on pushes to `main` or a manual dispatch. Pull requests build the docs without deployment. GitHub supplies the deployed URL; no guessed repository URL or custom domain is baked into the docs.

The workflow grants Pages write access only to its deployment job and uses the `github-pages` environment. Enabling Pages or publishing externally is not part of a local build.

## Package artifacts

```console
python -m build
python -m pip install dist/prydwen_py-1.0.0-py3-none-any.whl
```

The CI workflow runs tests on supported Python versions, validates lint/types/docs, and uploads wheel/source artifacts. `src/prydwen/version.py` is the single source for the package version. Setuptools reads `prydwen.version.__version__` through the dynamic version configuration in `pyproject.toml`, and `prydwen.__version__` re-exports it.

## Publish to PyPI

The `publish.yml` workflow runs on tag pushes such as `v1.0.0`. It checks that the tag matches the version in `src/prydwen/version.py`, builds the wheel and source distribution, and validates their metadata before publishing.

Publishing uses PyPI Trusted Publishing through GitHub Actions OIDC, with the `pypi` GitHub environment. The PyPI trusted publisher must name repository `MR-LORD-REX/prydwen-py`, workflow `publish.yml`, and environment `pypi`. No PyPI API token is required.

Update `src/prydwen/version.py`, run the checks in the [testing guide](testing.md), and commit the release changes before creating a tag:

```console
git tag -a v1.0.0 -m "Release v1.0.0"
git push origin main
git push origin v1.0.0
```

The final command triggers the PyPI upload.
