# Development

Build from the repository root with Python 3.11 or 3.12. The build and packaging tests write the `.plugin` file one directory above the checkout.

```sh
python -B build.py
python -B -m unittest
```

The packaging test builds twice and compares the files, metadata, embedded resources and license notices. CI also checks each JavaScript file with Node.js 22. To check a file locally, run `node --check src/web/app.js`.

## WebView tests

On Windows, install Microsoft Edge and run these commands in PowerShell. Replace the path with your [MawGram](https://github.com/mawwki/MawGram) checkout.

```powershell
python -m pip install -r requirements-dev.txt
$env:PYTHONPATH = 'C:\src\MawGram\Telegram\SourceFiles\extera\python'
python -B tests/smoke.py
```

The suite uses MawGram’s Python modules, a simulated native transport and temporary storage. Mention any checks you ran in the desktop client separately.

## Changes

Include a regression test for a bug fix. For storage changes, describe migration and rollback. Use synthetic data in examples and screenshots. See [architecture](docs/architecture.md) and [security reporting](SECURITY.md).
