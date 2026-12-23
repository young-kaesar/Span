import pytest

import translations
from tests.conftest import make_base


TS = """<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1" language="pt">
<context>
    <name>Presets</name>
    <message><source>Quick</source><translation>Rápido</translation></message>
</context>
<context>
    <name>AboutDialog</name>
    <message><source>View on GitHub</source><translation type="unfinished">Ver</translation></message>
    <message><source>Version {}</source><translation>Versão {versao}</translation></message>
</context>
</TS>
"""


@pytest.fixture
def portuguese(qapp, tmp_path, monkeypatch):
    (tmp_path / "span_pt.ts").write_text(TS, encoding="utf-8")
    monkeypatch.setattr(translations, "TRANSLATIONS_DIR", tmp_path)
    translator = translations.TsTranslator(translations.find_translation(["pt-BR", "pt"]))
    qapp.installTranslator(translator)
    yield
    qapp.removeTranslator(translator)


def test_unfinished_and_broken_translations_stay_in_english(portuguese, base):
    about = base.preferences_dialog.about_dialog
    assert about.github_btn.toolTip() == "View on GitHub"
    assert about.version_lbl.text().startswith("Version ")


#* Or it would stay in that language for good
def test_a_translated_default_label_is_not_saved_as_the_users_own(portuguese, qtbot, settings_path):
    base = make_base(qtbot, settings_path)
    field = base.preferences_dialog.preset_time_labels[1]
    assert field.text() == "Rápido"
    field.editingFinished.emit()
    assert base.prefs.get("preset_label_01") == "Quick"
    assert base.timer_page.preset_buttons[1].text().endswith("Rápido")


def test_english_users_get_english_even_with_other_languages_after_it(portuguese):
    assert translations.find_translation(["en-US", "en", "pt"]) is None
