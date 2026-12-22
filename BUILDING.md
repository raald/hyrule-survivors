# Build Hyrule Survivors 4.3.0

Run the matching command from the directory containing this guide
(`public-git-release` in the development checkout). The builders download their
dependencies and write to `dist/` unless you pass `--out`.

For a directly importable `.lsmod`, follow [Native Longshot package](#native-longshot-package).

Keep the entire source folder together. Under `mod-source/MarketRowBehindWindmill/tools/`,
the installers need the four translations in `princess_plan_text/` and the
five compressed sail and sign designs in `sail_art/`. All four installers
and the native Longshot package use the same generator.

The editable SVGs and `sail_art/bake.py` are included for artists. After
editing a design, run the script with Inkscape and ImageMagick's `convert`
on your path. Ordinary installer builds use the prepared `.rgb.z` and
`.rgba.z` files directly.

| Target | Requirements | Command | Output |
| --- | --- | --- | --- |
| Windows x64 executable | x64 Windows, Python 3.11 or newer, .NET Framework C# compiler | `py -3.11 installers/build_windows.py` | `HylianSurvivors-Setup.exe` |
| Script installer ZIP | Python 3.11 or newer on the build machine | `python3 installers/build_python.py` | `HyruleSurvivors-install.zip` |
| Linux x86-64 | x86-64 Linux, Python 3.12 or newer | `python3 installers/build_linux.py` | `HylianSurvivors-Setup-linux-x86_64.AppImage` |
| macOS | Apple Silicon or Intel Mac, Python 3.13, Xcode command-line tools | `python3.13 installers/build_macos.py` | `HylianSurvivors-Setup.app` |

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

Use Python 3.12 or 3.13 in a virtual environment and a Longshot builder
with [content aliases](https://git.magicbean.dev/MagicBeanDev/Longshot/src/branch/main/docs/modding/content.md#a-game-file-at-another-path-alias)
and [asset patches](https://git.magicbean.dev/MagicBeanDev/Longshot/src/branch/main/docs/modding/files.md#asset-patches).
[Nightly 1539](https://git.magicbean.dev/MagicBeanDev/Longshot/releases/tag/nightly-1539-74de38be)
supports both. Stable 4.1.0 lacks these features. Use a complete, unmodified
Longshot export named `romfs` with the Product.111 actor tables. Pass the
folder itself. The builder reads it through a temporary profile.

```sh
python -m pip install -r mod-source/MarketRowBehindWindmill/requirements.txt mmh3==5.3.1
python installers/build_longshot.py --romfs "/path/to/romfs" --longshot-builder "/path/to/longshot-builder"
```

On Windows, point `--longshot-builder` at the builder executable. Use
`--out "path/to/test.lsmod"` to change the default output of
`dist/local.hyrulesurvivors_4.3.0.lsmod`. The local test uses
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

### Preparing a release

Add `--version` to build a release with the project's author and license.
Use a new three-part version for every published build.

```sh
python installers/build_longshot.py --romfs "/path/to/romfs" --longshot-builder "/path/to/longshot-builder" --version 4.3.0
```

This writes `dist/hyraald.hyrulesurvivors_4.3.0.lsmod` with the ID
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
Once ready, host the reviewed `.lsmod` at a permanent public HTTPS URL and
use [Publish a mod](https://longshot-mods.magicbean.dev/submit/). Check the
preview against the report. The first release requires review. See the
[submission guide](https://git.magicbean.dev/MagicBeanDev/LongshotMods/src/branch/main/docs/submitting.md)
for the rules on licenses, game files and updates.
