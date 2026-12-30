# Installation

Use Python **3.11 or newer** and install the package from PyPI:

```console
pip install prydwen-py
```

The distribution is named `prydwen-py`; the import is `prydwen`.

Runtime dependencies are aiohttp, cloudscraper, Beautiful Soup, lxml, and Pydantic v2. They are installed automatically; browser automation is not required.

Verify the import:

```console
python -c "from prydwen import Prydwen; print(Prydwen.Endfield)"
```
