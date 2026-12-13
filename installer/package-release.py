#!/usr/bin/env python3
"""Pack only the release files listed below. Run with PROGRAM_DIRECTORY OUTPUT_DIRECTORY."""
from pathlib import Path
import hashlib
import json
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

NAME = "MW3VR-v0.1.1-SteamFrame"
HERE = Path(__file__).resolve().parent
INSTALLER = ['install-mw3vr.sh', 'install.py', 'README.md', 'CONTROLS.md', 'LICENSE', 'steam.py']
PROGRAM = ['app/assets/fonts/Anton-OFL.txt',
 'app/assets/fonts/Anton-Regular.ttf',
 'app/assets/fonts/Liberation-OFL.txt',
 'app/assets/fonts/LiberationMono-Regular.ttf',
 'app/assets/fonts/LiberationSans-Regular.ttf',
 'app/assets/fonts/README.md',
 'app/dashboard.bin',
 'app/launch_frame_vr.sh',
 'app/lib/libSDL3.so.0',
 'app/lib/libopenxr_loader.so.1',
 'app/licenses/Engine.txt',
 'app/licenses/FreeType.txt',
 'app/licenses/OpenXR.txt',
 'app/licenses/OpenXR/Apache-2.0.txt',
 'app/licenses/OpenXR/BSD-3-Clause.txt',
 'app/licenses/OpenXR/BSL-1.0.txt',
 'app/licenses/OpenXR/CC-BY-4.0.txt',
 'app/licenses/OpenXR/CC0-1.0.txt',
 'app/licenses/OpenXR/ISC.txt',
 'app/licenses/OpenXR/LicenseRef-Khronos-Free-Use-License-for-Software-and-Documentation.txt',
 'app/licenses/OpenXR/LicenseRef-KhronosSpecCopyright-WithNormativeWording-v10.txt',
 'app/licenses/OpenXR/LicenseRef-jsoncpp-public-domain.txt',
 'app/licenses/OpenXR/MIT.txt',
 'app/licenses/OpenXR/OFL-1.1-RFN.txt',
 'app/licenses/OpenXR/Unlicense.txt',
 'app/licenses/OpenXR/WTFPL.txt',
 'app/licenses/OpenXR/Zlib.txt',
 'app/licenses/SDL.txt',
 'app/licenses/SDL_sound.txt',
 'app/licenses/SDL_ttf.txt',
 'app/licenses/Setup-kit.txt',
 'app/licenses/enet.txt',
 'app/licenses/imgui.txt',
 'app/licenses/miniupnpc.txt',
 'app/licenses/pl_mpeg.md',
 'app/licenses/rmlui-containers.txt',
 'app/licenses/rmlui.txt',
 'app/mw3',
 'app/setup-kit-settings.json']


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    program, output = map(Path, sys.argv[1:])
    output.mkdir(parents=True, exist_ok=True)
    target = output / (NAME + "-install.zip")
    listing = []
    # Record every component of this cockpit build together.
    program_hashes = {}
    with ZipFile(target, "w") as archive:
        def add(name, data):
            item = ZipInfo(NAME + "/" + name)
            item.create_system = 3
            item.external_attr = (0o100755 if name.endswith((".sh", ".py")) else 0o100644) << 16
            archive.writestr(item, data, compress_type=ZIP_DEFLATED)
            listing.append(hashlib.sha256(data).hexdigest() + "  " + name + "\n")
        for path in INSTALLER:
            if path in ("README.md", "CONTROLS.md", "LICENSE"):
                base = HERE.parent.parent if HERE.name == "frame-release" else HERE.parent
            elif path in ("changes.json", "prepare-source.py"):
                base = HERE.parent
            else:
                base = HERE
            add(path, (base / path).read_bytes())
        for path in PROGRAM:
            src = program / path
            if not src.is_file() or src.is_symlink() or not src.resolve().is_relative_to(program.resolve()):
                sys.exit(f"Missing or unsafe program component {path}")
            data = src.read_bytes()
            if (".so" in src.name or src.name in ("ironwail", "Doom3Frame", "Lambda1VR", "mw3", "mw3pm")) and (
                    data[:6] != b"\x7fELF\x02\x01" or data[18:20] != b"\xb7\x00"):
                sys.exit(f"Expected a Linux ARM64 binary for {path}")
            program_hashes[path] = hashlib.sha256(data).hexdigest()
            add("package/" + path, data)
        info = {"engine_revision": "397e07d4033b89ccf7b1687f5ec7403e1e3acc8c", "target": "aarch64-linux-gnu",
                "sha256": program_hashes}
        add("BUILD-METADATA.json", (json.dumps(info, indent=2) + "\n").encode())
        add("files.sha256", "".join(listing).encode())
    with target.open("rb") as stream:
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
    (output / "SHA256SUMS").write_text(sha + "  " + target.name + "\n")
    print(target, sha)


if __name__ == "__main__":
    main()
