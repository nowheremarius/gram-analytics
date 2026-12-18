# Development

Use Python 3.11–3.12 and Node.js 22. Run these commands from a checkout with a writable parent directory.

```sh
python -B build.py
python -B -m unittest
node --check src/web/app.js
```

CI checks every JavaScript file. The packaging test rebuilds twice and compares bytes, metadata and embedded resources. On Windows, install Edge and the packages in requirements-dev.txt. Add the desktop exteraGram compatibility module directory to PYTHONPATH and run `python -B tests/smoke.py`. The suite substitutes the native transport and uses temporary storage.

Include synthetic regression cases with fixes. Document schema migrations and rollback steps. Keep local databases and private screenshots out of pull requests.
