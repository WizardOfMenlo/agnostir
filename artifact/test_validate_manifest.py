"""Regression checks for nested dependency manifests in complete archives."""
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("validate.py")


class CompleteManifestTests(unittest.TestCase):
    def prepare(self, root):
        dependencies = root / "dependencies"
        dependencies.mkdir()
        payload = dependencies / "payload.txt"
        payload.write_text("pinned dependency\n")
        checksum = hashlib.sha256(payload.read_bytes()).hexdigest()
        (dependencies / "SHA256SUMS").write_text(f"{checksum}  payload.txt\n")
        subprocess.run([sys.executable, "-B", str(SCRIPT), "manifest", str(root)],
                       check=True, capture_output=True, text=True)

    def test_nested_manifest_is_covered_and_unchanged_archive_verifies(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.prepare(root)
            entries = dict(line.split("  ", 1)[::-1]
                           for line in (root / "SHA256SUMS").read_text().splitlines())
            self.assertIn("dependencies/SHA256SUMS", entries)
            self.assertNotIn("SHA256SUMS", entries)
            subprocess.run([sys.executable, "-B", str(SCRIPT), "evidence", str(root)],
                           check=True, capture_output=True, text=True)

    def test_changing_only_nested_manifest_is_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.prepare(root)
            (root / "dependencies/SHA256SUMS").write_text("tampered manifest\n")
            result = subprocess.run([sys.executable, "-B", str(SCRIPT), "evidence", str(root)],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("dependencies/SHA256SUMS", result.stderr)


if __name__ == "__main__":
    unittest.main()
