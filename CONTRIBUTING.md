# Building Gram Analytics

Use Python 3.12. The build and unit tests need only the standard library. Run these commands from the repository root in a directory with a writable parent.

```sh
python -B build.py
python -B -m unittest
```

The build writes `Gram Analytics 2.0.0-beta.1.plugin` one directory above the checkout. The package embeds the Python modules, HTML, JavaScript and icon notices.

CI checks JavaScript with Node.js 22. Run `node --check app.js` for one file. For the optional Windows UI suite install the package in requirements-dev.txt in a separate environment, install Edge and add the MawGram Python SDK directory to PYTHONPATH. Run `python -B smoke.py`. The suite substitutes the native transport and uses temporary data.

Use synthetic fixtures for bug reports. Document schema changes, migration and rollback. Never commit snapshots, Telegram exports or private screenshots. The owner has not chosen a project license.
