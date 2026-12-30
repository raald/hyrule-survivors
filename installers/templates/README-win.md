# Hyrule Survivors 4.5.2 · Python installer

Extract the entire ZIP and close the game. Keep both launchers next to
`install-scripts`. On Windows, double-click the launcher for your setup.
It uses Windows PowerShell to find 64-bit Python 3.12 or 3.13, installs
Python for your user account if needed, and downloads the required
packages into a temporary environment. You need an internet connection.

## Install for Longshot.cmd

Close Longshot Launcher first.

- **Automatic** finds a nearby game image (`.nup`) and lets you choose a Longshot
  version and profile. Place the extracted installer beside `Longshot` or
  `LongshotLauncher-data`. Setup builds and enables the mod for that profile.
- **Manual** lets you select your extracted `romfs` or `.nup` and creates
  `HyruleSurvivors-mod` beside the installer folder. In Longshot Launcher,
  choose **Mods → Add mods → Add a folder** and select that folder.

## Install for Emulators.cmd

In most emulators, right-click the game and choose **Dump RomFS** or
**Extract RomFS**. Save the complete RomFS to a folder.

1. Double-click **Install for Emulators.cmd**.
2. Press Enter to browse, or paste the path to the extracted `romfs` folder
   containing `Pack`, `RSDB` and `Event`.
3. Setup opens the output location. Copy the entire `HylianSurvivors`
   folder into the game's mod directory in your emulator. Enable it if needed.

This option works from an extracted folder and does not require Longshot.

## Command line

For manual installation, open a terminal in `install-scripts` and use
a Python 3.12 or 3.13 virtual environment.
Install the dependencies once with `python -m pip install -r requirements.txt`.
Check the release with `python install.py --version`.

### Longshot 4

Choose an existing output folder. Substitute your own paths in one command below.
For a complete extracted RomFS, run

```sh
python install.py --romfs "/path/to/romfs" --output-dir "/path/to/output" --output-name HyruleSurvivors-mod
```

For your own game image and installed Longshot builder, run

```sh
python install.py --nup "C:\Games\Game.nup" --longshot-builder "C:\Longshot\data\versions\your-version\Longshot.exe" --output-dir "C:\Output" --output-name HyruleSurvivors-mod
```

Allow about 5 minutes for the build. Image extraction can take another
5 minutes and requires about 25 GB of temporary space on the output drive.
In Longshot Launcher, choose **Mods → Add mods → Add a folder** and select
the generated `HyruleSurvivors-mod` folder. Enable the mod in your profile.

### Other loaders

For a loader that reads overlays from a `mods` folder, run

```sh
python install.py --romfs "/path/to/romfs" --mods "/path/to/mods"
```

Add `--create-mods` if needed. Run `python install.py --help` for all options.
