"""Shows the app in the system's language, if there's a translation for it in translations/.
The .ts files are read as they are, without compiling them to .qm first: what Weblate or a contributor
changes is what the app shows. scripts/update_translations.py keeps them
up to date with the texts in the code"""
import string
from pathlib import Path
from xml.etree import ElementTree

from config import TRANSLATIONS_DIR

from PyQt6.QtCore import QCoreApplication, QLibraryInfo, QLocale, QObject, QTranslator


#* The {} and {name} in a text, or None if its braces are broken
def placeholders(text: str) -> list[str] | None:
    try:
        return sorted(name for _, name, _, _ in string.Formatter().parse(text) if name is not None)
    except ValueError:
        return None


class TsTranslator(QTranslator):
    """The finished translations of a .ts file. Qt shows any other text in English"""

    def __init__(self, path: Path, parent: QObject | None = None):
        super().__init__(parent)
        self.texts: dict[tuple[str, str], str] = {}
        for context in ElementTree.parse(path).iterfind("context"):
            for message in context.iterfind("message"):
                source = message.findtext("source")
                translation = message.find("translation")
                #* It has a type while it's unfinished, or once the app no longer uses it
                if translation is None or not translation.text or translation.get("type"):
                    continue
                #* A placeholder lost or misspelled would crash the app when filled in
                if placeholders(translation.text) == placeholders(source):
                    self.texts[context.findtext("name"), source] = translation.text


    def isEmpty(self) -> bool:
        return not self.texts


    def translate(self, context: str, source: str, disambiguation: str | None = None, n: int = -1) -> str | None:
        return self.texts.get((context, source))


#* The first of the user's languages there's a file for. Each one comes from specific to general,
#* e.g. pt-BR and then pt. None if English comes before any of them
def find_translation(languages: list[str]) -> Path | None:
    for language in languages:
        if language.split("-")[0] == "en":
            return None
        path = TRANSLATIONS_DIR / f"span_{language.replace('-', '_')}.ts"
        if path.is_file():
            return path
    return None


#* Before any window is created, as their texts are set only once
def install_translation(app: QCoreApplication) -> None:
    path = find_translation(QLocale.system().uiLanguages())
    if path is None:
        return
    #* Qt's own texts, like Copy and Paste in a text field's menu
    qt_translator = QTranslator(app)
    if qt_translator.load(QLocale(path.stem.removeprefix("span_")), "qtbase", "_",
                          QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(qt_translator)
    app.installTranslator(TsTranslator(path, app))
