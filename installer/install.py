#!/usr/bin/env python3
"""Install the Frame release from an extracted ZIP. All user data stays outside the program."""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time

from steam import register, stopped

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
STEAM = HOME / ".local/share/Steam"
TARGET = HOME / "Games" / "MW3VR"
TITLE = "MechWarrior 3 VR"
RUNTIME = "SteamLinuxRuntime_4-arm64"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify():
    found = set()
    for line in (ROOT / "files.sha256").read_text().splitlines():
        sha, name = line.split("  ", 1)
        path = ROOT / name
        require(path.resolve().is_relative_to(ROOT) and path.is_file() and not path.is_symlink()
                and digest(path) == sha, f"Damaged or missing file: {name}")
        found.add(name)
    payload = ROOT / "package"
    for path in payload.rglob("*"):
        require(not path.is_symlink() and (path.is_dir() or str(path.relative_to(ROOT)) in found),
                f"Unexpected file in package: {path}")


def prepare(args, stage):
    app = stage / "app"
    (app / "mw3").chmod(0o755)
    game = stage / "game"
    if args.disc:
        require(args.disc.is_file(), "Check the path to your disc image.")
        with tempfile.TemporaryDirectory(dir=stage) as temp:
            env = dict(os.environ, SDL_VIDEODRIVER="offscreen", SDL_AUDIODRIVER="dummy",
                       LD_LIBRARY_PATH=str(app / "lib"))
            subprocess.run([app / "mw3", "--install-from", args.disc.resolve(),
                            "--install-to", game, "--write-dir", temp, "--nosound"],
                           env=env, cwd=app, check=True)
            music = Path(temp) / "music"
            if music.is_dir():
                shutil.copytree(music, game / "music", dirs_exist_ok=True)
    else:
        source = args.data or (TARGET / "game")
        if not args.data and not source.is_dir():
            source = HOME / ".local/share/MW3VR/game"
        require(source.is_dir(), "Supply --disc or --data on the first install.")
        game.symlink_to(source.resolve(), target_is_directory=True)
    for name in ("zbd/reader.zbd", "zbd/c1/readerm1.zbd", "Mech3Msg.dll", "force_eff.ifr"):
        file = game / name
        require(file.is_file() and file.stat().st_size, f"Missing {name} in {game.resolve()}")
    require(not (game / "zbd/c1/readersa1.zbd").exists(), "Use the base game disc for this build.")
    # Keep imports and saves independent of program updates.
    data = HOME / ".local/share/MW3VR"
    data.mkdir(parents=True, exist_ok=True)
    if not game.is_symlink():
        require(not (data / "game").exists(), f"Already imported. Use --data {data / 'game'}")
        shutil.move(str(game), str(data / "game"))
        game.symlink_to(data / "game", target_is_directory=True)
    saves = data / "saves"
    saves.mkdir(exist_ok=True)
    (stage / "saves").symlink_to(saves, target_is_directory=True)
    return [(TITLE, "app/launch_frame_vr.sh", RUNTIME)]


def install(args):
    verify()
    if args.check:
        print("Verified installer files for", TITLE)
        return
    require(platform.system() == "Linux" and platform.machine() == "aarch64",
            "Run this in a terminal on Steam Frame.")
    if not args.no_shortcut:
        stopped()
    require(subprocess.run(["pgrep", "-f", "[r]eaper SteamLaunch"], stdout=subprocess.DEVNULL).returncode == 1,
            "Close running games first.")
    require(not TARGET.is_symlink(), f"Refusing to replace a link at {TARGET}")
    marker = TARGET / ".frame-install"
    if TARGET.exists():
        require(marker.is_file() and marker.read_text() == TITLE,
                f"Back up the existing folder {TARGET} before installing.")
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TARGET.parent) as work:
        stage = Path(work) / "install"
        stage.mkdir()
        if (ROOT / "package").is_dir():
            shutil.copytree(ROOT / "package", stage, dirs_exist_ok=True)
        entries = prepare(args, stage)
        (stage / ".frame-install").write_text(TITLE)
        for _, path, _ in entries:
            (stage / path).chmod(0o755)
        previous = TARGET.with_name(TARGET.name + ".previous-" + str(time.time_ns()))
        if TARGET.exists():
            TARGET.rename(previous)
        try:
            stage.rename(TARGET)
            if not args.no_shortcut:
                register([(name, TARGET / path, tool) for name, path, tool in entries], STEAM)
        except BaseException:
            if TARGET.exists():
                TARGET.rename(stage)
            if previous.exists():
                previous.rename(TARGET)
            raise
        if previous.exists():
            print("Previous version saved in", previous)
    for name, path, tool in entries:
        print(name, TARGET / path, tool, sep="  ")
    print("Start Steam and open the game from your library." if not args.no_shortcut else
          "Add the paths above as non-Steam games, enable VR and select the indicated compatibility tool.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the download without installing")
    parser.add_argument("--no-shortcut", action="store_true", help="leave Steam files alone")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--disc", type=Path, help="path to your game disc image")
    source.add_argument("--data", type=Path, help="path to the extracted game folder")
    try:
        install(parser.parse_args())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
