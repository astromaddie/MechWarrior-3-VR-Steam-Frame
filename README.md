# MechWarrior 3 VR for Steam Frame

I added a tracked cockpit and OpenXR stereo to [Owen Morgan’s MechWarrior 3 rebuild](https://github.com/telltaleatheist/mech3-re). This build starts a mission directly. It skips the desktop launcher, campaign setup and movies. There’s a [separate installer for Pirate’s Moon](https://github.com/astromaddie/MechWarrior-3-Pirates-Moon-VR-Steam-Frame).

Use your own English 1.0 MechWarrior 3 ISO. The download includes the engine and cockpit. The original game files stay on your Frame.

## Install on Steam Frame

Extract the [install ZIP](https://github.com/astromaddie/MechWarrior-3-VR-Steam-Frame/releases/tag/v0.1.0) on the headset. Exit Steam fully, open a terminal in the extracted folder and run

```sh
bash install-mw3vr.sh --disc "$HOME/Downloads/disc.iso"
```

On the first install the engine imports the disc locally. For an existing extracted installation use `--data "/path/to/MechWarrior 3"` instead of `--disc`. Leave that folder in place. On an update omit both flags. Saves are under `~/.local/share/MW3VR/saves`.

Launch **MechWarrior 3 VR** from Steam. It opens in `c1m1`. Put `c1m2` in the shortcut’s launch options to start a different mission. The left stick drives and steers, the right stick aims and the right grip lets you fine-tune with your wrist. See [cockpit controls](CONTROLS.md).

The release uses the three-panel dashboard. The optional `cockpit-update.patch` adds lance orders and equipment panels for source builds. The program and dashboard need to come from the same build.

The installer uses Python 3.11 or newer. It adds a VR shortcut to each local Steam profile and backs up changed files beside the originals. Start Steam again after installation. Use `--check` to verify the extracted ZIP or `--no-shortcut` to add the printed path and compatibility tool yourself.

Run the installer again to update. It keeps the previous program beside `~/Games/MW3VR`. To uninstall, remove the shortcut and that program directory. Keep the separate data and save folders.

## Source

The preparation script fetches [the pinned upstream revision](https://github.com/telltaleatheist/mech3-re/tree/075f7074c169d5aca78360c00d2d66e0bdc996ae) into a new directory and applies the Frame changes. It leaves existing checkouts alone.

```sh
python3 prepare-source.py source
cd source
# Optional, for the newer cockpit only
git apply --index ../cockpit-update.patch
```

Use Ubuntu 24.04 and the dependencies at the top of `tools/frame/build.sh`. Run `git submodule update --init` and then `tools/frame/build.sh "$HOME/frame-build"` from the prepared checkout. The build script pins SDL and OpenXR and checks their hashes. The [MIT license](LICENSE) covers the engine. See the included licenses for the libraries and fonts. MechWarrior is a Microsoft trademark. This is an unofficial port.

## Release checks

I matched the release dashboard to the three-panel source and tested the pilot controls and all 17 button intersections. With the optional patch I checked 43 buttons, grip edges and the guarded controls. To run the checks from either source tree with the OpenXR headers installed, use

```sh
for test in pilot dashboard; do
    c++ -std=c++17 -DMW3_FRAME=1 -Isrc "tools/frame/test_$test.cpp" -o "test_$test" && "./test_$test" || exit 1
done
```

The installer checks the disc layout before activating the program. If it reports missing data, check that you chose the right edition. The log is in `~/Games/MW3VR/launch.log`.
