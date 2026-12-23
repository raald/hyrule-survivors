# The Light Between Ages [DLC] Hyrule Survivors

2 new regions (sea & desert), explorable Hyrule Castle, 1 Dungeon, 2 main and 2 side quests, 3 new playable characters, new mini-games

**Version 4.3.1** requires **Ocarina of Time version 1.1.1**.

The [Longshot mod](longshot/mod.toml) lives in `longshot/`. Longshot reads
the [content script](longshot/src/content.ts) and applies the asset patches
to your own game. Players can use the launcher without running Python.

To [rebuild the release](BUILDING.md#longshot), use the Longshot
4.2.0 builder with `--multi-source --version 4.3.1`. The build refreshes
`longshot/` and creates the same mod as an importable `.lsmod` in `dist/`.

To build the [manual patch ZIP](BUILDING.md#installers-and-patch-zips), run
`python3 installers/build_patch.py`. Players extract the whole ZIP and
open **START_HERE.html** in a browser. Choose a computer, tell the guide
whether you have your game’s `romfs` folder, then choose your launcher.
The guide prepares commands to copy and run on your computer. The patcher
builds the mod in a separate folder. Five numbered text guides are also
included for players who prefer them.

The [installer build guide](BUILDING.md) also covers the Python
installer, the Windows EXE and the Linux and macOS installers.

## Updates since 4.0.0

- **4.3.1** — Customizable boat
- **4.3.0** — Your own Island
- **4.2.0** — Sea & desert map updates
- **4.1.0** — Sea updates
- **4.0.1** — Version 4: New regions, better story

## Credits

- **snaildev99** wrote the MIT-licensed BFRES tools in
  [OoT Character Select](https://github.com/snaildev99/OoT-Character-Select).
  We use them to fit Sheik and both ages of Zelda to Link’s skeletons. Its texture work
  also inspired the original Sheik tunic generator.
- **z3ph0s** created *Young Link Rides Pony Epona*, as credited in
  [Young Epona Saddle and Riding](https://gamebanana.com/mods/755772).

## License

hyraald licenses the original Hyrule Survivors mod and its source under
the [GNU General Public License, version 3 only](LICENSE) (`GPL-3.0-only`),
without warranty. The game and its assets remain the property of their
respective owners. Third-party components retain their own licenses,
including the [BFRES tools](mod-source/MarketRowBehindWindmill/tools/BFRES-LICENSE.txt)
and [vendored helpers](mod-source/LakeHyliaHousing/tools/vendor/LICENSE).
