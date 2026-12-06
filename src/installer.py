"""Install or restore only the loose overrides listed in a validated manifest."""

import argparse
import ctypes as c
import json
import msvcrt
import os
from pathlib import Path, PurePosixPath
import shutil
import tempfile
import winreg

from src.builder import ROOT, digest

BUILD = "1.31.1.12164"
REG_PATH = r"Software\Blizzard Entertainment\Warcraft III"
REG_VALUE = "Allow Local Files"
ALLOWED = {"ui": {".fdf", ".txt"}, "units": {".txt", ".slk"}, "fonts": {".ttf"}}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def file_hash(path):
    return digest(path.read_bytes()) if path.is_file() else None


def atomic_write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        pending = Path(temp.name)
        temp.write(content)
        temp.flush()
        os.fsync(temp.fileno())
    try:
        if path.exists():
            shutil.copystat(path, pending)
        os.replace(pending, path)
    finally:
        pending.unlink(missing_ok=True)


def executable_version(path):
    version = c.WinDLL("version")
    version.GetFileVersionInfoSizeW.argtypes = (c.c_wchar_p, c.c_void_p)
    version.GetFileVersionInfoW.argtypes = (c.c_wchar_p, c.c_uint32, c.c_uint32, c.c_void_p)
    version.VerQueryValueW.argtypes = (c.c_void_p, c.c_wchar_p, c.c_void_p, c.c_void_p)
    full_path = str(path)
    size = version.GetFileVersionInfoSizeW(full_path, None)
    if not size:
        return None
    buffer = c.create_string_buffer(size)
    value = c.POINTER(c.c_uint32)()
    length = c.c_uint32()
    if (not version.GetFileVersionInfoW(full_path, 0, size, buffer)
            or not version.VerQueryValueW(buffer, "\\", c.byref(value), c.byref(length))
            or length.value < 16 or value[0] != 0xFEEF04BD):
        return None
    return ".".join(str(number) for number in (
        value[2] >> 16, value[2] & 0xFFFF, value[3] >> 16, value[3] & 0xFFFF,
    ))


def check_game(root):
    build_file = root / ".build.info"
    if not build_file.is_file() or not (root / "Data/data").is_dir():
        raise ValueError(f"No CASC installation at {root}")
    lines = build_file.read_text(encoding="utf-8-sig").splitlines()
    header = [cell.split("!", 1)[0] for cell in lines[0].split("|")]
    rows = [dict(zip(header, line.split("|"))) for line in lines[1:]]
    if not any(row.get("Active") == "1" and row.get("Version") == BUILD
               and "enUS text" in row.get("Tags", "") for row in rows):
        raise ValueError(f"Expected an active {BUILD} enUS CASC installation: {root}")
    versions = [executable_version(game)
                for sub in ("x86_64", "x86", "")
                if (game := root / sub / "Warcraft III.exe").is_file()]
    if not versions or set(versions) != {BUILD}:
        raise ValueError(f"Expected {BUILD} executable(s), found {versions} at {root}")
    return root


def detect_game():
    guesses = {ROOT, ROOT.parent}
    for hive, name in ((winreg.HKEY_CURRENT_USER, REG_PATH),
                       (winreg.HKEY_LOCAL_MACHINE, REG_PATH),
                       (winreg.HKEY_LOCAL_MACHINE,
                        r"SOFTWARE\WOW6432Node\Blizzard Entertainment\Warcraft III")):
        try:
            with winreg.OpenKey(hive, name) as key:
                for field in ("InstallPath", "InstallPathX", "GamePath"):
                    try:
                        value, _ = winreg.QueryValueEx(key, field)
                    except FileNotFoundError:
                        continue
                    path = Path(value.strip('"'))
                    guesses.add(path.parent if path.suffix.casefold() == ".exe" else path)
        except FileNotFoundError:
            continue
    for container in {ROOT.parent, Path(os.environ["ProgramFiles"]),
                      Path(os.environ.get("ProgramFiles(x86)", os.environ["ProgramFiles"]))}:
        guesses.update(p for p in container.glob("*") if p.is_dir()
                       and "warcraft" in p.name.casefold())
    matches = set()
    for path in sorted(guesses):
        try:
            matches.add(check_game(path.resolve()))
        except ValueError:
            continue
    if len(matches) != 1:
        raise ValueError(f"Found {len(matches)} matching installations. Specify -GamePath.")
    return matches.pop()


def get_registry():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH) as key:
            value, kind = winreg.QueryValueEx(key, REG_VALUE)
    except FileNotFoundError:
        return None
    if kind != winreg.REG_DWORD:
        raise ValueError(f"Unexpected Registry type for {REG_VALUE}: {kind}")
    return value


def set_registry(value):
    if value is None:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, REG_VALUE)
    else:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, REG_VALUE, 0, winreg.REG_DWORD, value)


def destination(root, name):
    parts = PurePosixPath(name).parts
    if (not parts or parts[0] not in ALLOWED or "\\" in name or ":" in name
            or any(part in {".", ".."} for part in parts) or
            PurePosixPath(name).suffix.casefold() not in ALLOWED[parts[0]]):
        raise ValueError(f"Invalid override path: {name}")
    path = (root / name).resolve()
    if not path.is_relative_to(root) or any(
            parent.is_symlink() for parent in (root / name, *(root / name).parents)
            if parent != root and parent.is_relative_to(root)):
        raise ValueError(f"Override escapes the root or traverses a symlink: {name}")
    return path


def prepare(game, patch, backup, snapshot, replace_existing):
    manifest = read_json(patch / "manifest.json")
    if manifest["build"] != BUILD or manifest["locale"] != "enUS":
        raise ValueError("Patch target does not match the English game build")
    if not manifest["files"]:
        raise ValueError("Patch has no files")
    names = set()
    state = {"registry": get_registry(), "files": [], "folders": []}
    folders = set()
    for row in manifest["files"]:
        name = row["path"]
        if name.casefold() in names:
            raise ValueError(f"Duplicate path in manifest: {name}")
        names.add(name.casefold())
        payload = destination((patch / "files").resolve(), name)
        if file_hash(payload) != row["sha256"]:
            raise ValueError(f"Patch integrity check failed: {name}")
        installed = destination(game, name)
        previous = file_hash(installed)
        if installed.exists() and previous is None:
            raise ValueError(f"Override destination is not a file: {installed}")
        if previous and previous != row["sha256"] and not replace_existing:
            raise ValueError(f"Existing loose override: {installed}. See README.")
        if previous:
            saved = backup / name
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(installed, saved)
            if file_hash(saved) != previous:
                raise ValueError(f"Override changed during backup: {name}")
        for parent in installed.parents:
            if parent == game:
                break
            if not parent.exists():
                folders.add(parent.relative_to(game).as_posix())
        state["files"].append({"path": name, "before": previous, "after": row["sha256"]})
    state["folders"] = sorted(folders, key=lambda part: (part.count("/"), part), reverse=True)
    atomic_write(snapshot, (json.dumps(state, indent=2) + "\n").encode())
    return state


def check_state(game, state, strict=False):
    for row in state["files"]:
        current = file_hash(destination(game, row["path"]))
        allowed = {row["after"]} if strict else {row["before"], row["after"]}
        if current not in allowed:
            raise ValueError(f"Outside change detected: {row['path']}")
    allowed_registry = {1} if strict else {1, state["registry"]}
    if get_registry() not in allowed_registry:
        raise ValueError(f"Outside change detected in {REG_VALUE}")


def apply(game, patch, state):
    check_state(game, state)
    payloads = {}
    for row in state["files"]:
        name = row["path"]
        content = destination((patch / "files").resolve(), name).read_bytes()
        if digest(content) != row["after"]:
            raise ValueError(f"Active install uses a different patch or payload is corrupt: {name}")
        payloads[name] = content
    for name, content in payloads.items():
        installed = destination(game, name)
        if file_hash(installed) != digest(content):
            atomic_write(installed, content)
    if get_registry() != 1:
        set_registry(1)
    check_state(game, state, strict=True)


def restore(game, backup, state):
    check_state(game, state)
    for row in state["files"]:
        if row["before"] and file_hash(backup / row["path"]) != row["before"]:
            raise ValueError(f"Missing or corrupt original: {row['path']}")
    for row in reversed(state["files"]):
        path = destination(game, row["path"])
        if file_hash(path) == row["before"]:
            continue
        if row["before"] is None:
            path.unlink(missing_ok=True)
        else:
            saved = backup / row["path"]
            atomic_write(path, saved.read_bytes())
            shutil.copystat(saved, path)
        if file_hash(path) != row["before"]:
            raise ValueError(f"Could not restore {row['path']}")
    for name in state["folders"]:
        folder = (game / name).resolve()
        if folder.is_relative_to(game) and folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    if get_registry() != state["registry"]:
        set_registry(state["registry"])


def run(action, game, patch, replace_existing):
    backup = ROOT / "backups" / digest(str(game).casefold().encode())[:16]
    backup.mkdir(parents=True, exist_ok=True)
    snapshot = backup / "active.json"
    with (backup / ".lock").open("ab+") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            state = read_json(snapshot) if snapshot.is_file() else None
            if action == "install":
                state = state or prepare(game, patch, backup, snapshot, replace_existing)
                apply(game, patch, state)
            elif action == "uninstall":
                if state is not None:
                    restore(game, backup, state)
                    os.replace(snapshot, backup / "last-restored.json")
            elif action == "verify":
                if state is None:
                    raise ValueError("No active patch")
                check_state(game, state, strict=True)
            with (backup / "operations.log").open("a", encoding="utf-8") as log:
                from datetime import datetime, timezone
                log.write(f"{datetime.now(timezone.utc).isoformat()} {action} OK\n")
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
    print(f"{action}: OK ({game})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "uninstall", "verify"))
    parser.add_argument("--game", type=Path)
    parser.add_argument("--patch", type=Path, default=ROOT / "patch/poc")
    parser.add_argument("--replace-existing", action="store_true")
    args = parser.parse_args()
    try:
        game = check_game(args.game.resolve()) if args.game else detect_game()
        run(args.action, game, args.patch.resolve(), args.replace_existing)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"{error}\n")
