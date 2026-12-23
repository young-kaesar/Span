#* On Linux, PyInstaller points LD_LIBRARY_PATH to Span's own libraries. Span has them loaded by now, and
#* the browser opened from the About dialog would inherit it and could break
import os

original = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
if original is not None:
    os.environ["LD_LIBRARY_PATH"] = original
else:
    os.environ.pop("LD_LIBRARY_PATH", None)
