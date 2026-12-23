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

## Longshot 4.2.0

Use an unmodified Ocarina of Time 1.1.1 `romfs` folder and the [Longshot builder](https://git.magicbean.dev/MagicBeanDev/Longshot/releases/tag/v4.2.0). Replace the two paths below.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r mod-source\MarketRowBehindWindmill\requirements.txt mmh3==5.3.1
.\.venv\Scripts\python.exe installers\build_longshot_split.py --romfs "D:\Game\romfs" --longshot-builder "D:\Tools\longshot-builder-v4.2.0-windows-x64.exe" --version 4.3.2 --shared-outfits
```

### Linux

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r mod-source/MarketRowBehindWindmill/requirements.txt mmh3==5.3.1
.venv/bin/python installers/build_longshot_split.py --romfs "/path/to/romfs" --longshot-builder "/path/to/longshot-builder" --version 4.3.2 --shared-outfits
```

Add and enable both files from `dist/longshot-split/` in Longshot, Assets first.
Disable the old single-package edition. For later builds, repeat the last command.

This test uses one model per adult traveler. Omit `--shared-outfits` to build separate models for each outfit color.
