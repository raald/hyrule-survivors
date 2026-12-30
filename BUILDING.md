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

Use Python 3.12 and a complete, unmodified game version 1.1.1 RomFS.
Point `--romfs` at the directory named `romfs` and `--builder` at the
Longshot 4.3.1 builder executable. Allow several GB of temporary storage.
The first command that builds the mod downloads the pinned AINB compiler.
It generates the event and AI files locally and reads the model and texture
templates from your game files. You can start with this source folder alone.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r mod-source\MarketRowBehindWindmill\requirements.txt mmh3==5.3.1
.\.venv\Scripts\python.exe installers\build_longshot_452.py --romfs "D:\Game\romfs" --builder "D:\Tools\longshot-builder-v4.3.1-windows-x64.exe"
```

### Linux

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r mod-source/MarketRowBehindWindmill/requirements.txt mmh3==5.3.1
.venv/bin/python installers/build_longshot_452.py --romfs "/path/to/romfs" --builder "/path/to/longshot-builder"
```

### Load the pair

Disable both older versions, then add and enable the files from
`dist/longshot-split/` in this order.

1. `hyraald.the-light-between-ages-assets_4.5.2.lsmod`
2. `hyraald.the-light-between-ages_4.5.2.lsmod`

The main mod requires exactly the matching Assets version. The JSON audit
stays local. For later builds, repeat the last command.

### Check the build

The builder makes a temporary copy of the native overlay. It shares static
physics, matching components and outfit meshes to fit Longshot’s limit of
1,024 declarations per package. It leaves out the experimental travel pot
at Lake Hylia and keeps the trail resources used by the mountain approaches.
The original native folder stays unchanged.

Pass `--from-build /path/to/mod` to reuse an existing 4.5.2 folder containing
`BUILD.json` and `romfs/`. To check the budget before packaging, replace
`--builder` and its path with `--count-only`. Both modes use the same staging
steps. A full build also checks dependencies, content and patches in a
temporary Longshot profile.

### Export the sources

Run `python3 installers/build_source.py` to create the source ZIP. The export
includes the build scripts, map artwork and gallery images. Game dumps,
generated overlays and finished packages stay outside the source ZIP.
