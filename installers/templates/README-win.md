# Hyrule Survivors 4.0.1 · Python installer

Extract the entire ZIP. Close the game and Longshot Launcher. Open a terminal
in `install-scripts` and use a Python 3.12 or 3.13 virtual environment.
Install the dependencies once with `python -m pip install -r requirements.txt`.
Check the release with `python install.py --version`.

## Longshot 4

Choose an existing output folder. Substitute your own paths in one command below.
For a complete extracted RomFS, run

```sh
python install.py --romfs "/path/to/romfs" --output-dir "/path/to/output" --output-name HyruleSurvivors-mod
```

For your own game image and installed Longshot builder, run

```sh
python install.py --nup "C:\Games\Ocarina.nup" --longshot-builder "C:\Longshot\data\versions\your-version\Longshot.exe" --output-dir "C:\Output" --output-name HyruleSurvivors-mod
```

Allow about 5 minutes for the build. Image extraction can take another
5 minutes and requires about 25 GB of temporary space on the output drive.
In Longshot Launcher, choose **Mods → Add mods → Add a folder** and select
the generated `HyruleSurvivors-mod` folder. Enable the mod in your profile.

## Other loaders

For a loader that reads overlays from a `mods` folder, run

```sh
python install.py --romfs "/path/to/romfs" --mods "/path/to/mods"
```

Add `--create-mods` if needed. Run `python install.py --help` for all options.
