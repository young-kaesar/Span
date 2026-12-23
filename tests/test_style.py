import re

from PyQt6.QtCore import QFile

from style import STYLESHEET


#* A launcher starts the app from any folder, not from the project's
def test_stylesheet_icons_are_found_from_any_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    paths = re.findall(r"url\((.+?)\)", STYLESHEET)
    assert paths
    assert [path for path in paths if not QFile.exists(path)] == []
