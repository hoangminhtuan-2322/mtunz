"""Synthetic data only; no production credentials or network."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile

import pytest

from encrypted_postgres_backup import encrypt_backup, fingerprint, external_directory


def fake_dump(tmp_path):
    folder = tmp_path / "source"
    folder.mkdir()
    raw = b"MTUNZ synthetic test data"
    (folder / "database.dump").write_bytes(raw)
    (folder / "BACKUP_INFO.json").write_text(json.dumps({
        "format": "postgres-custom", "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest()
    }), encoding="utf-8")
    return folder, raw


def test_refuses_bad_fingerprint_and_repo_output():
    with pytest.raises(ValueError):
        fingerprint("someone@example.invalid")
    with pytest.raises(ValueError):
        external_directory(Path(__file__).resolve().parents[1])


def test_corrupt_dump_never_published(tmp_path):
    folder, _ = fake_dump(tmp_path)
    (folder / "database.dump").write_bytes(b"corrupted")
    output = tmp_path / "out"
    output.mkdir()
    with pytest.raises(ValueError, match="integrity"):
        encrypt_backup(folder, output, tmp_path, "A" * 40, tmp_path)
    assert list(output.iterdir()) == []


@pytest.mark.skipif(shutil.which("gpg") is None, reason="GPG not installed")
def test_real_encryption_and_recovery(tmp_path):
    folder, raw = fake_dump(tmp_path)
    home, output = tmp_path / "keys", tmp_path / "out"
    home.mkdir(mode=0o700)
    output.mkdir()

    def gpg(*args):
        return subprocess.run(["gpg", "--no-options", "--homedir", str(home),
                               "--batch", "--no-tty", *args], check=True,
                              capture_output=True, timeout=60).stdout

    gpg("--pinentry-mode", "loopback", "--passphrase", "",
        "--quick-generate-key", "MTUNZ Synthetic Test <test@example.invalid>",
        "rsa2048", "encr", "0")
    listing = gpg("--with-colons", "--list-keys").decode()
    recipient = next(line.split(":")[9] for line in listing.splitlines()
                     if line.startswith("fpr:"))
    encrypted = encrypt_backup(folder, output, tmp_path, recipient, home)
    assert list(output.iterdir()) == [encrypted]
    assert raw not in encrypted.read_bytes()
    restored = tmp_path / "restored.tar"
    gpg("--output", str(restored), "--decrypt", str(encrypted))
    with tarfile.open(restored, "r") as archive:
        assert set(archive.getnames()) == {"database.dump", "BACKUP_INFO.json"}
        assert archive.extractfile("database.dump").read() == raw
        info = json.load(archive.extractfile("BACKUP_INFO.json"))
        assert info["sha256"] == hashlib.sha256(raw).hexdigest()
    with pytest.raises(RuntimeError, match="Encryption failed"):
        encrypt_backup(folder, output, tmp_path, "0" * 40, home)
    assert list(output.iterdir()) == [encrypted]
