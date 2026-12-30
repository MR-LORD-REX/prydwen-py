# Publishing and GitHub Pages

MkDocs Material builds the guides and source-generated API reference into a static site. The deployment artifact contains the rendered pages and search index; no Python server is needed to serve it.

## Preview locally

```console
python -m pip install -e ".[docs]" -c constraints/docs.txt
python -m mkdocs serve
```

Before building the production artifact, validate reference coverage and the selected offline examples:

```console
python scripts/check_docs_coverage.py
python scripts/check_docs_examples.py
python -m mkdocs build --strict
```

Generated files are in `site/`, which stays out of git. Ordinary examples are displayed as code, not executed as part of rendering. See [maintaining documentation](documentation.md) for the source reference inventory and field-metadata hook.

## GitHub Pages

In **Settings > Pages > Build and deployment > Source**, select **GitHub Actions**. The `.github/workflows/docs.yml` workflow validates the documentation, builds the site, and uploads the completed Pages artifact. Pull requests validate and build without publishing; authorized publishing events deploy that artifact through the separate deployment job.

Source changes belong in the workflow path filters because docstrings and annotations generate the reference. The workflow watches `src/prydwen/**`, documentation scripts, `docs/**`, fixture inputs, `mkdocs.yml`, dependency declarations, `constraints/docs.txt`, and the workflow itself. Include any future custom templates in the filters too.

The deployment job uses the `github-pages` environment and receives Pages write and OIDC permissions. A local build produces reviewable files without publishing them. Keep the site's canonical `site_url`, repository URL, and edit links aligned with the configured Pages destination if the repository is renamed or a custom domain is introduced.

On publishing builds, the workflow reads the actual Pages base URL and supplies it as `DOCS_SITE_URL`. For an independent deployment, set that environment variable before building. Local and pull-request builds can leave it unset. Deployment runs only from `main`; pull requests and manual runs from another branch do not publish.

## Package artifacts

```console
python -m build
```

Install the resulting wheel from `dist/` in a clean environment when verifying a release. The CI workflow runs tests on supported Python versions, validates lint/types/docs, and uploads wheel/source artifacts. `src/prydwen/version.py` is the single source for the package version. Setuptools reads `prydwen.version.__version__` through the dynamic version configuration in `pyproject.toml`, and `prydwen.__version__` re-exports it.

## Publish to PyPI

The `publish.yml` workflow runs on tag pushes such as `v1.0.0`. It checks that the tag matches the version in `src/prydwen/version.py`, builds the wheel and source distribution, and validates their metadata before publishing.

Publishing uses PyPI Trusted Publishing through GitHub Actions OIDC, with the `pypi` GitHub environment. The PyPI trusted publisher must name repository `MR-LORD-REX/prydwen-py`, workflow `publish.yml`, and environment `pypi`. No PyPI API token is required.

Update `src/prydwen/version.py`, run the checks in the [testing guide](testing.md), and commit the release changes before creating a tag. For an illustrative `1.0.0` release:

```console
git tag -a v1.0.0 -m "Release v1.0.0"
git push origin main
git push origin v1.0.0
```

The final command triggers the PyPI upload.
