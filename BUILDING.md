# Build Hyrule Survivors

Open a terminal in the folder containing this file. Choose one builder.
Downloads require internet access. Finished files go in `dist/`.

## Installers and patch ZIPs

These builders work without game files. On Windows, use `py` in place of `python3`.

| Build | Requirements | Command |
|---|---|---|
| Manual patch ZIP with `START_HERE.html` | Python 3.11+ | `python3 installers/build_patch.py` |
| Python installer ZIP | Python 3.11+ | `python3 installers/build_python.py` |
| Windows EXE | Windows x64, Python 3.11+, .NET Framework C# compiler | `py installers/build_windows.py` |
| Linux AppImage | Linux x86-64, Python 3.12+ | `python3 installers/build_linux.py` |
| macOS app | Mac, Python 3.13, Xcode Command Line Tools | `python3.13 installers/build_macos.py` |

## Longshot 4.3.1 stable

Use the original game 1.1.1 RomFS folder and allow several GB of temporary storage.
The builder generates the native mod locally, then checks and packs two version 4.4.0 files.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r mod-source\MarketRowBehindWindmill\requirements.txt mmh3==5.3.1
.\.venv\Scripts\python.exe installers\build_longshot_440.py --romfs "D:\Game\romfs" --builder "D:\Tools\longshot-builder-v4.3.1-windows-x64.exe"
```

### Linux

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r mod-source/MarketRowBehindWindmill/requirements.txt mmh3==5.3.1
.venv/bin/python installers/build_longshot_440.py --romfs "/path/to/romfs" --builder "/path/to/longshot-builder"
```

Add and enable both files from `dist/longshot-split/` in Longshot, Assets first.
Disable the old single-package edition. For later builds, repeat the last command.

The builder shares identical components and outfit meshes to fit Longshot’s limit of
1,024 declarations per package. It checks dependencies, content and patches in a temporary
profile. The JSON audit stays local. To reuse an existing native build, pass
`--from-build /path/to/mod` with the directory containing `BUILD.json` and `romfs/`.
