# Build Hyrule Survivors 4.3.1

Run the matching command from the directory containing this guide
(`public-git-release` in the development checkout). The builders download their
dependencies and write to `dist/` unless you pass `--out`.

For a directly importable `.lsmod`, follow [Native Longshot package](#native-longshot-package).

Keep the entire source folder together. Under `mod-source/MarketRowBehindWindmill/tools/`,
the installers need the four translations in `princess_plan_text/` and the
five compressed sail and sign designs in `sail_art/`. The patcher, all four
installers and the native Longshot package use the same generator.

The editable SVGs and `sail_art/bake.py` are included for artists. After
editing a design, run the script with Inkscape and ImageMagick's `convert`
on your path. Ordinary installer builds use the prepared `.rgb.z` and
`.rgba.z` files directly.

| Target | Requirements | Command | Output |
| --- | --- | --- | --- |
| Manual patch ZIP | Python 3.11 or newer on the build machine | `python3 installers/build_patch.py` | `HyruleSurvivors-patch.zip` |
| Windows x64 executable | x64 Windows, Python 3.11 or newer, .NET Framework C# compiler | `py -3.11 installers/build_windows.py` | `HylianSurvivors-Setup.exe` |
| Script installer ZIP | Python 3.11 or newer on the build machine | `python3 installers/build_python.py` | `HyruleSurvivors-install.zip` |
| Linux x86-64 | x86-64 Linux, Python 3.12 or newer | `python3 installers/build_linux.py` | `HylianSurvivors-Setup-linux-x86_64.AppImage` |
| macOS | Apple Silicon or Intel Mac, Python 3.13, Xcode command-line tools | `python3.13 installers/build_macos.py` | `HylianSurvivors-Setup.app` |

## Manual patch ZIP

Run `python3 installers/build_patch.py` to create
`dist/HyruleSurvivors-patch.zip`. Use `--out` to choose another ZIP path.
Distribute this ZIP on its own. It contains the patcher, generator sources,
artwork, configuration, pinned AINB compiler source, dependency list and
licenses. It includes no game files, Windows launchers, PowerShell scripts,
setup app or Python runtime.

Players extract the entire ZIP and open **START_HERE.html** in a browser.
The offline guide asks for the operating system, whether the player already
has a complete `romfs` from **Ocarina of Time 1.1.1**, and the launcher.
It shows the matching steps and formats the commands with the player's
folder paths. The player runs them manually. The page keeps paths in memory
and works without a web server. The builder reads the mod version from
`installers/templates/mod-info/mod.json`.

The five numbered text guides cover the same process without JavaScript.

1. [Copy the original game files](installers/templates/guides/1_create_romfs_folder.txt)
   from **Ocarina of Time version 1.1.1** using Longshot or Fritchii.
2. Open the guide for [Windows](installers/templates/guides/2_patch_on_windows.txt),
   [Linux](installers/templates/guides/2_patch_on_linux.txt) or
   [macOS](installers/templates/guides/2_patch_on_macos.txt). The three commands
   check Python and pip, download the pinned packages to `tools/deps`, then build
   the mod. Replace `PATH 1` with the full path to the game's `romfs` folder
   and `PATH 2` with the full path to an empty folder for the finished mod.
   Keep both pairs of double quotes. Use Python 3.12 or 3.13. Only the
   dependency download needs internet.
3. [Add the finished folder](installers/templates/guides/3_install_finished_mod.txt)
   to Longshot or Fritchii. The patcher creates `HyruleSurvivors-mod` in the
   chosen output directory. It leaves existing copies and profiles alone.

Run `python3 installers/test_build_patch.py` to check the archive and patch
commands without game files or downloads.

## Sheik’s tunics and adult Zelda’s dresses

The installer uses the bundled ASTC encoder to recolor copies of Sheik’s
suit and leather textures and adult Zelda’s cloth and satin textures for
the Goron and Zora outfits. Normal keeps the original colors. The installer
leaves the source RomFS untouched. You can change tunics, masks and boots while
playing as adult Zelda. Her outfit is restored on loading and fast travel.

Keep the original game files and generated game assets out of the source
distribution. The installer reads those inputs locally during the build.

## Windows setup choices

Run the x64 EXE. Automatic Longshot 4 setup finds a nearby Ocarina `.nup` and
handles both `Longshot/data` and `LongshotLauncher-data`, then installs into
a selected profile. Manual setup accepts a `.nup` or an existing `romfs`
and creates `HyruleSurvivors-mod` to add in the launcher. Allow about 5 minutes to build the mod.
If RomFS extraction from a `.nup` is needed, allow about 5 extra minutes and
25 GB of temporary free space on the output drive.

For older tools, select **Other programs (not Longshot)** in the EXE.

The Windows builder checks the downloaded wheels against pinned SHA-256
hashes. The EXE also checks its embedded ZIP for corruption before extraction.
The default build is unsigned. To sign a release with a code-signing certificate
in the current user's Windows certificate store, supply both `--signtool` with
the full path to the Windows SDK's `signtool.exe` and `--sign-cert` with the
certificate thumbprint. The builder verifies the signature before replacing
the previous EXE.

## Python and native installers

The Python ZIP includes **Install for Longshot.cmd** and **Install for Emulators.cmd**
at the top of the extracted folder. They share two PowerShell helpers under
`install-scripts`. The emulator launcher requires an extracted RomFS and skips
Longshot discovery. See the [included instructions](installers/templates/README-win.md)
for both Windows launchers and the cross-platform command line.
The EXE, AppImage and macOS app bundle Python. The macOS builder ad-hoc
signs its app without notarizing it.

Building one of the four installers above needs no game data. Each installer generates the mod
locally from the user's own compatible game files. No ROM image, stock RomFS
or generated mod overlay is included in this repository. The Python
generators and configuration are in `mod-source/`. Bundled format tools
retain their original notices.

At install time, the scripts compile the event flowcharts and AI graphs and
extract castle furnishings from the player's own Kakariko and Castle Town
models. The installer writes these intermediate files in a temporary build
directory. A complete RomFS includes the guardhouse model
`Model/Land_HrlCity_PotsRoom.Land_HrlCity_PotsRoom.bfres.zs`.

## Native Longshot package

This target builds the mod on the author's machine. Players import one
`.lsmod` in **Mods → Add mods → Add a file**. They need a compatible
Longshot build and their own game. Python is only needed to build the package.

Use Python 3.12 or 3.13 in a virtual environment, Git and a Longshot builder
with [content aliases](https://git.magicbean.dev/MagicBeanDev/Longshot/src/branch/main/docs/modding/content.md#a-game-file-at-another-path-alias)
and [asset patches](https://git.magicbean.dev/MagicBeanDev/Longshot/src/branch/main/docs/modding/files.md#asset-patches).
Use [Longshot 4.2.0](https://git.magicbean.dev/MagicBeanDev/Longshot/releases/tag/v4.2.0)
and a complete, unmodified **1.1.1** game export named `romfs` with the
Product.111 actor tables. Pass the folder itself. The builder reads it
through a temporary profile. Run these commands from the repository root.

```sh
python -m pip install -r mod-source/MarketRowBehindWindmill/requirements.txt mmh3==5.3.1
python installers/build_longshot.py --romfs "/path/to/romfs" --longshot-builder "/path/to/longshot-builder"
```

On Windows, point `--longshot-builder` at the builder executable. Use
`--out "path/to/test.lsmod"` to change the default output of
`dist/local.hyrulesurvivors_4.3.1.lsmod`. The local test uses
`local/hyrulesurvivors` and leaves the license unset. Longshot will flag
both settings during its checks. Use a separate test
profile to avoid replacing an existing import with the same ID. Do not
enable another Hyrule Survivors installation alongside it.

The script downloads the pinned AINB compiler source, runs the existing
installer in a temporary directory, then checks the generated files against
the game. To repeat packaging without rebuilding, add
`--from-build "/path/to/HylianSurvivors"` pointing to a trusted build made
from the **same** RomFS and source revision, containing `BUILD.json` and
`romfs/`. The builder only edits temporary copies.

- Unchanged files at their original paths are omitted. Identical files
  needed at new paths become `alias()` calls using the player's copy.
- Edits to existing paths become `.lspatch` files. Longshot rebuilds
  each one and the script compares its decoded bytes with the mod.
- New files without a matching original ship whole. Longshot checks the
  mod and packs it. The script verifies the archive paths and content hash.

Run `python installers/test_build_longshot.py` to check the packaging logic
using small synthetic files. Set the `LONGSHOT_BUILDER` environment variable
to the builder executable to include the real patch and packaging test.

### Try the multi-source build

After installing the dependencies above, run this command to build a separate local test file.

```sh
python installers/build_longshot.py --multi-source --romfs "/path/to/romfs" --longshot-builder "/path/to/longshot-builder"
```

In a separate Longshot 4.2.0 profile, choose **Mods → Add mods → Add a file**
and select `dist/local.hyrulesurvivors_4.3.1_multi-source.lsmod`. Enable only
this copy of Hyrule Survivors. It shares the usual local mod ID. Keep the
adjacent JSON report on the build machine.

1. Check both Cucci boards and the boat rental sign. Board, steer, jump off
   and reboard at sea and at Outset Islet. Switch sails at the racks.
2. Check all three tunics on Sheik and adult Zelda, then check young Zelda.
3. In both Ganondorf fights check running, recovery, attacks and damage effects.
   Relaunch once and check for missing packs or unapplied patches in the log.

Each binary patch still uses a single original. Longshot copies the original
to a private path with `alias`, applies the patch there and then assembles
the actors with `changeActor` component imports. This last step relies on
Longshot resolving an aliased pack by its existing actor name. Test it in
the game. The builder compares the reconstructed pack members and runs
the generated content script in Longshot's headless test engine. It checks
the alias paths and actor instructions, tests each binary patch at its
original path and verifies its input and output hashes after moving it.

The two Ganondorf encounters load running and recovery from separate animation
files. Only the temporary native build changes the resource lists and sizes.
The normal overlay stays intact. The builder reserves room for these recipes
and uses any remaining slots in Longshot's 1,024 declarations for actor packs
with the most shared member data. Other new files can still ship whole.

**Review before distributing.** In the report, `patched_aliases` maps each new
path to its source. `component_imports` lists the parts each actor needs.
`patch_bytes` gives the decoded result size and the literal bytes stored
in each patch before compression. Literal data can include material from
another game file, especially on fitted outfits. Review it along with
`whole_files`. Longshot's `package.romfs` warning identifies whole files
by their format. It cannot determine who authored their contents.

### Preparing a release

Use `--multi-source` for the 4.3.1 release. Add `--version` to include the
project's author and license. Use a new three-part version for every published build.

```sh
python installers/build_longshot.py --romfs "/path/to/romfs" --longshot-builder "/path/to/longshot-builder" --multi-source --version 4.3.1 --out dist/hyraald.hyrulesurvivors_4.3.1.lsmod
```

This writes `dist/hyraald.hyrulesurvivors_4.3.1.lsmod` with the ID
`hyraald/hyrulesurvivors` and author `hyraald`. The package includes the
[GNU GPL version 3](LICENSE) and declares `GPL-3.0-only`. The source link
defaults to [raald/hyrule-survivors](https://github.com/raald/hyrule-survivors).
Pass `--source-code` to point to a specific public HTTPS tag or commit.
To override the release defaults, supply both `--owner` and `--license` with
`--version`.

Before sharing the package, publish the matching source and build instructions
at the linked location. In the development checkout, the source is the contents
of `public-git-release/`. Keep the license and third-party notices intact.
Provide a link to the matching source alongside the download.

Review the adjacent `.lsmod.json` report before sharing. It lists every
alias, patch, omitted and whole file, all Longshot warnings and the content
SHA-256 used by the index. Keep this report local. Audit the whole files,
particularly models and animations derived from game assets, for redistribution
rights. Test the package in the game and check compatibility with other mods
that change the same paths. An asset patch still replaces its target file.

The script never uploads anything. Disable any earlier `local/hyrulesurvivors`
installation before testing the release because the two IDs are distinct.

1. Confirm that the owner in `mod.toml` matches your account or organization
   on git.magicbean.dev. The published ID is permanent.
2. Tag the matching source and attach the reviewed `.lsmod` to a public GitHub
   Release. Keep the game dump, generated overlay and local report private.
3. Use [Publish a mod](https://longshot-mods.magicbean.dev/submit/). Choose
   the package option and enter the asset's direct HTTPS download URL.
   The manifest and game scripts are inside the package.
4. Compare the preview with the report's `sha256`, the Longshot content hash.
   The downloaded archive has its own separate file checksum. Submit the
   listing for review and keep the published asset unchanged.

The first release requires review. See the
[submission guide](https://git.magicbean.dev/MagicBeanDev/LongshotMods/src/branch/main/docs/submitting.md)
for the rules on licenses, game files and updates.
