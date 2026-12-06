"""Enumerate and extract explicitly selected files from local WC3 CASC."""

import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path, PurePosixPath


class FindData(c.Structure):
    _fields_ = [
        ("name", c.c_char * 260),
        ("content_key", c.c_ubyte * 16),
        ("encoded_key", c.c_ubyte * 16),
        ("tag_mask", c.c_uint64),
        ("size", c.c_uint64),
        ("plain_name", c.c_void_p),
        ("file_id", c.c_uint32),
        ("locale", c.c_uint32),
        ("content_flags", c.c_uint32),
        ("span_count", c.c_uint32),
        ("available", c.c_uint32),
        ("name_type", c.c_int),
    ]


class Storage:
    def __init__(self, dll, game):
        self.lib = c.WinDLL(str(dll.resolve()))
        pointer = c.c_void_p
        word = c.c_uint32
        boolean = c.c_bool
        self._bind("CascOpenStorage", boolean, c.c_wchar_p, word, c.POINTER(pointer))
        self._bind("CascCloseStorage", boolean, pointer)
        self._bind("CascFindFirstFile", pointer, pointer, c.c_char_p,
                   c.POINTER(FindData), c.c_wchar_p)
        self._bind("CascFindNextFile", boolean, pointer, c.POINTER(FindData))
        self._bind("CascFindClose", boolean, pointer)
        self._bind("CascOpenFile", boolean, pointer, c.c_char_p, word, word, c.POINTER(pointer))
        self._bind("CascGetFileSize64", boolean, pointer, c.POINTER(c.c_uint64))
        self._bind("CascReadFile", boolean, pointer, pointer, word, c.POINTER(word))
        self._bind("CascCloseFile", boolean, pointer)
        self._bind("GetCascError", word)
        self.storage = pointer()
        self._check(self.lib.CascOpenStorage(str(game.resolve()), 2, c.byref(self.storage)),
                    f"open {game}")

    def _bind(self, name, returns, *arguments):
        export = getattr(self.lib, name)
        export.restype = returns
        export.argtypes = arguments

    def _check(self, result, operation):
        if not result:
            raise OSError(f"CascLib could not {operation}: {self.lib.GetCascError()}")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.lib.CascCloseStorage(self.storage)

    def entries(self):
        data = FindData()
        search = self.lib.CascFindFirstFile(self.storage, b"*", c.byref(data), None)
        self._check(search not in (None, c.c_void_p(-1).value), "enumerate files")
        try:
            while True:
                if data.name_type == 0:
                    name = data.name.decode("utf-8").replace("\\", "/")
                    yield name, data.size, bool(data.available & 1)
                if not self.lib.CascFindNextFile(search, c.byref(data)):
                    break
        finally:
            self.lib.CascFindClose(search)

    def read(self, name):
        path = name.replace("/", "\\").encode("utf-8")
        handle = c.c_void_p()
        self._check(self.lib.CascOpenFile(self.storage, path, 2, 0x10, c.byref(handle)),
                    f"open {name}")
        try:
            size = c.c_uint64()
            self._check(self.lib.CascGetFileSize64(handle, c.byref(size)), f"size {name}")
            if size.value > 64 * 1024 * 1024:
                raise ValueError(f"File exceeds the extraction limit: {name}")
            if not size.value:
                return b""
            content = c.create_string_buffer(size.value)
            actual = c.c_uint32()
            self._check(self.lib.CascReadFile(handle, content, size.value, c.byref(actual)),
                        f"read {name}")
            if actual.value != size.value:
                raise OSError(f"Short read: {name}")
            return content.raw
        finally:
            self.lib.CascCloseFile(handle)


def candidate(name):
    parts = PurePosixPath(name.casefold().replace(":", "/")).parts
    if not parts or parts[0] != "war3.w3mod":
        return False
    if {"campaign", "maps", "movies", "_hd.w3mod"} & set(parts):
        return False
    locales = [p for p in parts if p.endswith(".w3mod") and len(p) == 10]
    if any(p not in {"enus.w3mod", "war3.w3mod"} for p in locales):
        return False
    ext = PurePosixPath(parts[-1]).suffix
    return ext in {".txt", ".slk", ".fdf", ".toc", ".ini", ".csv", ".wts",
                   ".ttf", ".otf", ".xml", ".json", ".strings"}


def extract(game, dll, workspace):
    workspace.mkdir(parents=True, exist_ok=True)
    target = (workspace / "extracted").resolve()
    inventory = []
    with Storage(dll, game) as storage:
        entries = sorted(set(storage.entries()), key=lambda e: (e[0].casefold(), e[0], e[1], e[2]))
        for name, size, available in entries:
            if not candidate(name):
                continue
            row = {"name": name, "size": size, "available": available}
            inventory.append(row)
            if not available:
                continue
            path = (target / name.replace(":", "/")).resolve()
            if not path.is_relative_to(target):
                raise ValueError(f"Unsafe archive path: {name}")
            try:
                content = storage.read(name)
            except OSError as error:
                row["error"] = str(error)
                continue
            if len(content) != size:
                row["error"] = f"Size mismatch: expected {size}, read {len(content)}"
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
            row["sha256"] = hashlib.sha256(content).hexdigest()
    (workspace / "archive-index.json").write_text(
        json.dumps({"named_entries": len(entries), "candidates": inventory}, indent=2) + "\n",
        encoding="utf-8",
    )
    (workspace / "archive-paths.txt").write_text(
        "".join(f"{name}\n" for name, _, _ in entries), encoding="utf-8",
    )
    print(f"CASC: {len(entries)} named entries, {len(inventory)} candidates, "
          f"{sum('sha256' in row for row in inventory)} extracted")


if __name__ == "__main__":
    from src.installer import check_game

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, required=True)
    parser.add_argument("--dll", type=Path, default=Path("workspace/casclib-mingw/libCascLib.dll"))
    parser.add_argument("--workspace", type=Path, default=Path("workspace"))
    args = parser.parse_args()
    extract(check_game(args.game.resolve()), args.dll, args.workspace)
