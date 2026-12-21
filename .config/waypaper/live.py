#!/usr/bin/python3
import configparser
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

FOLDER = Path.home() / "Pictures/Wallpapers"
EXTENSIONS = {".avif", ".bmp", ".gif", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}
NEOWALL = shutil.which(Path.home() / ".local/bin/neowall") or shutil.which("neowall")
DATA = Path.home() / ".local/share/neowall"
PREVIEWS = DATA / "previews"
SHADERS = (Path.home() / ".config/neowall/shaders", DATA / "shaders", Path("/usr/share/neowall/shaders"))
CONFIG = Path.home() / ".local/state/waypaper/live.vibe"
UNIT = "waypaper-live.service"


def stills():
    try:
        return sorted((p for p in FOLDER.iterdir() if p.suffix.lower() in EXTENSIONS and p.is_file()),
                      key=lambda p: p.name.casefold())
    except OSError as error:
        print(error, file=sys.stderr)
        return []


def saved_stills():
    state = configparser.ConfigParser(interpolation=None)
    state.read(CONFIG.with_name("state.ini"))
    for line in state.get("State", "wallpaper", fallback="").splitlines():
        path = Path(line).expanduser()
        if path.is_file():
            yield path


def has_shader(name):
    return name.isidentifier() and any((folder / f"{name}.glsl").is_file() for folder in SHADERS)


def selected_shader():
    try:
        lines = CONFIG.read_text().splitlines()
    except FileNotFoundError:
        return None
    for line in lines:
        key, _, name = line.strip().partition(" ")
        if key == "shader" and has_shader(name):
            return name
    return None


def running():
    return subprocess.run(["systemctl", "--user", "is-active", "--quiet", UNIT]).returncode == 0


def start():
    # Wait for NeoWall's READY notification before releasing the still wallpaper.
    subprocess.run([
        "systemd-run", "--user", "--quiet", "--collect", "--unit", UNIT,
        "--service-type=notify", "--property=TimeoutStartSec=10s",
        "--setenv=WAYLAND_DISPLAY", "--setenv=HYPRLAND_INSTANCE_SIGNATURE",
        NEOWALL, "-f", "-c", CONFIG,
    ], check=True)


def apply(name):
    if not NEOWALL or not has_shader(name):
        raise ValueError(f"Unknown shader: {name}")
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    previous = CONFIG.read_bytes() if CONFIG.exists() else None
    with TemporaryDirectory(dir=CONFIG.parent) as directory:
        pending = Path(directory) / CONFIG.name
        # Hyprland coverage is polled every 500 ms, leaving a stale frame on workspace switches.
        pending.write_text(f"default {{\n  shader {name}\n  shader_fps 30\n  pause_on_fullscreen false\n}}\n")
        pending.replace(CONFIG)
        try:
            if running():
                subprocess.run([NEOWALL, "reload"], check=True)
                return
            start()
        except (OSError, subprocess.CalledProcessError):
            if previous is None:
                CONFIG.unlink()
            else:
                pending.write_bytes(previous)
                pending.replace(CONFIG)
            raise
    if previous is None:
        subprocess.run(["awww", "kill"], check=True)


def stop():
    if CONFIG.exists():
        if running():
            subprocess.run(["systemctl", "--user", "stop", UNIT], check=True)
        CONFIG.unlink(missing_ok=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--stop"]:
        stop()
    elif sys.argv[1:] == ["--restore"]:
        if NEOWALL and selected_shader():
            try:
                if not running():
                    start()
                sys.exit(0)
            except (OSError, subprocess.CalledProcessError) as error:
                print(f"Cannot restore live wallpaper: {error}", file=sys.stderr)
        if any(saved_stills()):
            os.execlp("waypaper", "waypaper", "--restore")
        paths = stills()
        if not paths:
            sys.exit(f"No wallpapers in {FOLDER}")
        os.execlp("waypaper", "waypaper", "--folder", str(FOLDER), "--wallpaper", str(paths[0]))
    else:
        sys.exit("Usage: live.py --restore | --stop")
