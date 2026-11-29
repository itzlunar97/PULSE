"""
Builds a standalone PULSE.exe (no console window, crescent-moon icon) with PyInstaller.

    pip install pyinstaller
    python tools/build_exe.py

Output: dist/PULSE/PULSE.exe (keep the whole dist/PULSE folder together).

Why an .exe: Windows shows a program's own icon on the taskbar, but when PULSE runs on the
Microsoft Store version of Python it runs under the Store package's identity, and the taskbar
shows the Python logo instead. A built .exe is its own program, so the taskbar shows PULSE's icon.
"""
import os
import sys

try:
    import PyInstaller.__main__
except ImportError:
    sys.exit("PyInstaller is not installed. Run:  pip install pyinstaller")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")
with open(os.path.join(ROOT, "hwmonitor.py"), encoding="utf-8") as _f:  # single source of truth: hwmonitor.VERSION
    _v = next(line.split('"')[1] for line in _f if line.startswith("VERSION = "))
VERSION = tuple(int(p) for p in (_v.split(".") + ["0"] * 4)[:4])

VERSION_INFO = f"""
VSVersionInfo(
  ffi=FixedFileInfo(filevers={VERSION}, prodvers={VERSION}, mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'PULSE'),
      StringStruct('FileDescription', 'PULSE Hardware Monitor'),
      StringStruct('FileVersion', '{".".join(map(str, VERSION))}'),
      StringStruct('InternalName', 'PULSE'),
      StringStruct('OriginalFilename', 'PULSE.exe'),
      StringStruct('ProductName', 'PULSE Hardware Monitor'),
      StringStruct('ProductVersion', '{".".join(map(str, VERSION))}'),
      StringStruct('LegalCopyright', 'MIT License')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""


def main():
    os.makedirs(BUILD, exist_ok=True)
    version_file = os.path.join(BUILD, "version_info.txt")
    with open(version_file, "w", encoding="utf-8") as f:
        f.write(VERSION_INFO)
    ico, png = os.path.join(ROOT, "pulse.ico"), os.path.join(ROOT, "pulse.png")
    PyInstaller.__main__.run([
        os.path.join(ROOT, "hwmonitor.py"),
        "--name", "PULSE",
        "--windowed",            # no console window
        "--onedir",              # starts faster than --onefile (nothing to unpack on each launch)
        "--noconfirm", "--clean",
        "--icon", ico,           # icon of PULSE.exe itself (Explorer, shortcuts, taskbar)
        "--add-data", f"{ico}{os.pathsep}.",   # window icon, loaded at runtime
        "--add-data", f"{png}{os.pathsep}.",   # startup-screen logo
        "--version-file", version_file,
        "--distpath", os.path.join(ROOT, "dist"),
        "--workpath", BUILD,
        "--specpath", BUILD,
    ])
    print("\nBuilt:", os.path.join(ROOT, "dist", "PULSE", "PULSE.exe"))


if __name__ == "__main__":
    main()
