"""Brings the files in translations/ up to date with the texts in src/. Run it after changing any text:

    python scripts/update_translations.py

New texts are added untranslated, and the ones the app no longer has are removed"""
import re
from pathlib import Path

from PyQt6.lupdate import lupdate


ROOT = Path(__file__).resolve().parent.parent
#* Has every text and no translation. New languages start from it
TEMPLATE = ROOT / "translations" / "span.ts"


def main():
    languages = sorted(TEMPLATE.parent.glob("span_*.ts"))
    lupdate([str(ROOT / "src")], [str(TEMPLATE), *map(str, languages)], no_obsolete=True, no_summary=False)
    for path in (TEMPLATE, *languages):
        #* Without the line each text is on: it changes with nearly every commit, and would conflict
        #* with the translations coming from Weblate
        text = re.sub(r"\s*<location [^>]*/>", "", path.read_text(encoding="utf-8"))
        path.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
