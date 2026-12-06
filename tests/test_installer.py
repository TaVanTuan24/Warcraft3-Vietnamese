from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src.builder import digest, save_json
from src.installer import BUILD, apply, check_state, destination, prepare, restore


class InstallerTests(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.game = Path(root, "install")
        self.patch = Path(root, "patch")
        self.backup = Path(root, "backup")
        self.snapshot = self.backup / "active.json"
        self.override = self.game / "fonts/frizqt__.ttf"
        self.missing = self.game / "ui/framedef/globalstrings.fdf"
        self.override.parent.mkdir(parents=True)
        self.override.write_bytes(b"User's existing font")
        inputs = {"fonts/frizqt__.ttf": b"Alternate font",
                  "ui/framedef/globalstrings.fdf": "Cài đặt".encode()}
        rows = []
        for name, content in inputs.items():
            file = self.patch / "files" / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(content)
            rows.append({"path": name, "sha256": digest(content)})
        save_json(self.patch / "manifest.json", {"build": BUILD, "locale": "enUS", "files": rows})
        self.enterContext(patch("src.installer.get_registry", return_value=1))

    def test_install_reinstall_and_restore_existing_and_new_files(self):
        state = prepare(self.game, self.patch, self.backup, self.snapshot, True)
        apply(self.game, self.patch, state)
        apply(self.game, self.patch, state)
        check_state(self.game, state, strict=True)
        self.assertEqual(b"Alternate font", self.override.read_bytes())
        self.assertEqual("Cài đặt", self.missing.read_text(encoding="utf-8"))
        restore(self.game, self.backup, state)
        self.assertEqual(b"User's existing font", self.override.read_bytes())
        self.assertFalse(self.missing.exists())
        self.assertFalse(self.missing.parent.exists())

    def test_default_refuses_existing_mod_before_writing(self):
        with self.assertRaisesRegex(ValueError, "Existing loose override"):
            prepare(self.game, self.patch, self.backup, self.snapshot, False)
        self.assertFalse(self.snapshot.exists())
        self.assertEqual(b"User's existing font", self.override.read_bytes())

    def test_refuses_to_remove_outside_changes(self):
        state = prepare(self.game, self.patch, self.backup, self.snapshot, True)
        apply(self.game, self.patch, state)
        self.override.write_bytes(b"User edit")
        with self.assertRaisesRegex(ValueError, "Outside change"):
            restore(self.game, self.backup, state)
        self.assertEqual(b"User edit", self.override.read_bytes())
        self.assertTrue(self.missing.exists())

    def test_rejects_sensitive_paths(self):
        for name in ("Data/data.000", "x86/Warcraft III.exe", "units/../ui/ui.txt",
                     "units/outside.w3x", "ui/evil.txt:alt", "ui\\evil.txt"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                destination(self.game, name)
