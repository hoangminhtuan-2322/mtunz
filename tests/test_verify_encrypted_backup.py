"""Offline recovery verification tests; no production data or database."""
import hashlib
import io
import json
import subprocess
import tarfile

import pytest

from verify_encrypted_backup import verify_archive, verify_backup


def make_archive(path, *, invalid=None):
    raw = b"synthetic PostgreSQL archive bytes"
    info = json.dumps({"format": "postgres-custom", "bytes": len(raw),
                       "sha256": hashlib.sha256(raw).hexdigest()}).encode()
    files = [("database.dump", raw), ("BACKUP_INFO.json", info)]
    if invalid == "path":
        files[0] = ("../database.dump", raw)
    elif invalid == "duplicate":
        files.append(files[0])
    elif invalid == "checksum":
        files[0] = ("database.dump", b"x" * len(raw))
    elif invalid == "size":
        files[0] = ("database.dump", b"x")
    with tarfile.open(path, "w") as archive:
        for name, data in files:
            entry = tarfile.TarInfo(name)
            entry.size = len(data)
            archive.addfile(entry, io.BytesIO(data))
    return raw


def test_verify_archive(tmp_path):
    archive = tmp_path / "backup.tar"
    raw = make_archive(archive)
    target = tmp_path / "out"
    target.mkdir()
    assert verify_archive(archive, target).read_bytes() == raw


@pytest.mark.parametrize("invalid", ["path", "duplicate", "checksum", "size"])
def test_reject_invalid_archive(tmp_path, invalid):
    archive = tmp_path / "backup.tar"
    make_archive(archive, invalid=invalid)
    target = tmp_path / "out"
    target.mkdir()
    with pytest.raises(ValueError):
        verify_archive(archive, target)
    assert not (tmp_path / "database.dump").exists()


def test_verify_never_restores_database(tmp_path, monkeypatch):
    ciphertext = tmp_path / "encrypted.gpg"
    ciphertext.write_bytes(b"synthetic ciphertext")
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        if command[0] == "gpg":
            from pathlib import Path
            make_archive(Path(command[command.index("--output") + 1]))
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr("verify_encrypted_backup.subprocess.run", run)
    assert verify_backup(ciphertext, tmp_path, tmp_path)
    assert calls[1][:2] == ["pg_restore", "--list"]
    assert len(calls) == 2
    assert list(tmp_path.iterdir()) == [ciphertext]


def test_failed_decryption_stops_before_pg_restore(tmp_path, monkeypatch):
    ciphertext = tmp_path / "encrypted.gpg"
    ciphertext.write_bytes(b"bad ciphertext")
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 1)

    monkeypatch.setattr("verify_encrypted_backup.subprocess.run", run)
    with pytest.raises(RuntimeError, match="decryption failed"):
        verify_backup(ciphertext, tmp_path, tmp_path)
    assert len(calls) == 1
    assert list(tmp_path.iterdir()) == [ciphertext]
