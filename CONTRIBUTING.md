# Development

Build from the repository root with Python 3.11 or 3.12. The build and packaging tests write the `.plugin` file in `dist/`.

```sh
python -B build.py
python -B -m unittest
```

The packaging test builds twice and compares the files, metadata, embedded resources and license notices. CI also checks each JavaScript file with Node.js 22. To check a file locally, run `node --check src/web/app.js`.

## WebView tests

On Windows, install Microsoft Edge and run these commands in PowerShell. Replace the path with your [exDesktop](https://github.com/metawka/exDesktop) checkout.

```powershell
python -m pip install -r requirements-dev.txt
$env:PYTHONPATH = 'C:\src\exDesktop\Telegram\SourceFiles\exd\python'
python -B tests/sdk_install.py
python -B tests/smoke.py
```

The suite uses exDesktop’s Python modules, a simulated native transport and temporary storage. Mention any checks you ran in the desktop client separately.

## Changes

Include a regression test for a bug fix. For storage changes, describe migration and rollback. Use synthetic data in examples and screenshots. See [architecture](docs/architecture.md) and [security reporting](SECURITY.md).

## Large histories

Use Python 3.12 with the SDK above, Playwright, Edge and psutil (only for the profiler). Set CHROME_BIN to the Edge executable. Run from a fresh workspace. Never supply a client profile as an output directory.

```powershell
python -B build.py
python -B tests/history_fixture.py fixtures 5000000
$plugin = (Get-ChildItem dist/*.plugin).FullName
python -B tests/profile_large.py $plugin cold fixtures/5000000
python -B tests/profile_large.py $plugin cold fixtures/5000000 --tag reopen --repeat 1
python -B tests/profile_large.py $plugin stress fixtures/5000000 --stress
python -B tests/profile_large.py $plugin cold fixtures/5000000 --tag interrupt --interrupt
python -B tests/compare_large.py . cold/analytics.db hashes.jsonl
python -B tests/costs.py . 100000 costs.json
```

Run the hash comparison before the interrupt test if comparing two versions. The latter intentionally inserts synthetic rows for account 8. Use a separate output directory per version. --stress adds 100 openings of each of Goals and Diagnostics and 1,000 seeded random transitions. The SQL profile adds instrumentation overhead. Check the log and output files for errors and recorded sample counts.
