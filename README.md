# The Light Between Ages [DLC] Hyrule Survivors

![The Light Between Ages at sunset](installers/templates/mod-info/preview.jpg)

2 new regions (sea & desert), explorable Hyrule Castle, 1 Dungeon, 2 main and 2 side quests, 3 new playable characters, new mini-games

**Version 4.3.1** requires **Ocarina of Time version 1.1.1**.

To build the [native Longshot release](BUILDING.md#preparing-a-release)
from your own RomFS, use the Longshot 4.2.0 builder with `--multi-source`.
Players can import the resulting `.lsmod` directly in the launcher.

To build the [manual patch ZIP](BUILDING.md#manual-patch-zip), run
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
- **HumanBean** created [Ride Child Epona](https://git.magicbean.dev/HumanBean/RideChildEpona)
  for Longshot.

## License

hyraald licenses the original Hyrule Survivors mod and its source under
the [GNU General Public License, version 3 only](LICENSE) (`GPL-3.0-only`),
without warranty. The game and its assets remain the property of their
respective owners. Third-party components retain their own licenses,
including the [BFRES tools](mod-source/MarketRowBehindWindmill/tools/BFRES-LICENSE.txt)
and [vendored helpers](mod-source/LakeHyliaHousing/tools/vendor/LICENSE).
