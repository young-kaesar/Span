#* Bundles Span with Python and Qt into dist/Span. From the project's root folder:
#*     pyinstaller installer/span.spec
from pathlib import Path

ROOT = Path(SPECPATH).parent

analysis = Analysis(
    [str(ROOT / "src" / "main.py")],
    pathex=[str(ROOT / "src")],
    datas=[
        (str(ROOT / "static" / "audio"), "static/audio"),
        (str(ROOT / "static" / "fonts"), "static/fonts"),
        (str(ROOT / "static" / "images" / "icons"), "static/images/icons"),
        (str(ROOT / "translations"), "translations"),
        (str(ROOT / "LICENSE"), "."),
    ],
    runtime_hooks=[str(ROOT / "installer" / "restore_library_path.py")],
)

#* Qt plugins Span has no use for (GTK theme and PDF images), and the big libraries that only they need.
#* Not Qt Quick: the plugin that plays the sounds needs it
UNUSED = ("qgtk3", "qpdf", "qt6pdf", "libgtk-3", "libgdk-3")


def without_unused(files):
    return [file for file in files if not any(name in file[0].lower() for name in UNUSED)]


exe = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    exclude_binaries=True,
    name="Span",
    icon=str(ROOT / "installer" / "span.ico"),
    console=False,
)

#* The datas have links to some of those libraries
COLLECT(exe, without_unused(analysis.binaries), without_unused(analysis.datas), name="Span")
