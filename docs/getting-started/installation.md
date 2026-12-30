# Installation

prydwen-py requires **Python 3.11 or newer**. It supports asynchronous applications and returns Pydantic v2 models.

## Install from PyPI

Use a virtual environment for your project:

=== "macOS / Linux"

    ```console
    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install prydwen-py
    ```

=== "Windows PowerShell"

    ```powershell
    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install prydwen-py
    ```

    Use any installed Python version supported by the library in place of `3.12`.

The distribution is named **`prydwen-py`**; your Python import is **`prydwen`**. HTTP clients, HTML parsers, and Pydantic are installed automatically.

## Verify your installation

```console
python -c "from prydwen import Prydwen; print(Prydwen.Endfield.__name__)"
```

This prints `EndfieldClient`. Importing the package and constructing clients do not request game data.

## Make your first request

Choose the quickstart for your game:

- [Arknights: Endfield](endfield-quickstart.md) — discover operators and read a character build.
- [Honkai: Star Rail](star-rail-quickstart.md) — discover character forms and resolve an official ID.

Requests use a local cache rooted at `.prywen_cache` in your current working directory. You can select another root with `cache_dir`; see [caching and refresh](../concepts/caching-and-refresh.md).

## Install for development

To work on the library or documentation, clone the repository and install the appropriate extras:

```console
git clone https://github.com/MR-LORD-REX/prydwen-py.git
cd prydwen-py
python -m pip install -e ".[dev,docs]" -c constraints/docs.txt
```

See [testing](../maintainers/testing.md) and [maintaining documentation](../maintainers/documentation.md) for the contributor workflow.
