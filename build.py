from pathlib import Path
import json
import re

root = Path(__file__).parent
version = "2.0.0-beta.2"
target = root.parent / f"Gram Analytics {version}.plugin"
modules = "core details blocks health journal social model analysis_ext imports sync".split()
scripts = "views charts builder metadata setup nav museum groups dashboard dna calendar studio polish extensions app".split()


def read(path):
    return (root / path).read_text(encoding="utf-8")


def inline(path):
    # Host imports stay intact. Local modules share the plugin namespace.
    local = r"^from (" + "|".join(modules) + r") import .+\n"
    return re.sub(local, "", read(path), flags=re.MULTILINE)


icons = json.dumps(json.loads(read("src/web/icons.json")), separators=(",", ":"))
js = "\n".join(read(f"src/web/{name}.js") for name in scripts)
html = read("src/web/index.html").replace("DESIGN_HERE", read("src/web/design.css")).replace("ICONS_HERE", icons).replace("SCRIPT_HERE", js)
header = f"""__id__ = "gram_analytics"
__desktop__ = True
__name__ = "Gram Analytics"
__description__ = "Статистика чатов и отчёты по истории Telegram. Local chat statistics and reports."
__author__ = "Gram Analytics"
__version__ = "{version}"

"""
code = header + "\n".join(inline(f"src/core/{name}.py") for name in modules)
code += "\n" + inline("src/plugin.py") + "\nHTML = r'''" + html + "'''\n"
for license_path in ("LICENSE", "LUCIDE-LICENSE.txt"):
    code += "".join("# " + line + "\n" for line in read(license_path).splitlines())
compile(code, target.name, "exec")
target.write_text(code, encoding="utf-8", newline="\n")
