"""Offline verification of an encrypted MTUNZ backup. Never connects to PostgreSQL."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

from encrypted_postgres_backup import external_directory


def verify_archive(archive, destination):
    """Extract only the two expected regular files into a new private directory."""
    destination = Path(destination)
    if not destination.is_dir() or any(destination.iterdir()):
        raise ValueError("Verification requires an empty private directory.")
    with tarfile.open(archive, "r:") as bundle:
        members = bundle.getmembers()
        if (len(members) != 2 or {m.name for m in members} !=
                {"database.dump", "BACKUP_INFO.json"} or
                any(not m.isfile() for m in members)):
            raise ValueError("Unexpected backup archive contents.")
        manifest = bundle.getmember("BACKUP_INFO.json")
        dump = bundle.getmember("database.dump")
        if not 0 < manifest.size <= 65536 or dump.size <= 0:
            raise ValueError("Invalid backup file sizes.")
        info = json.load(bundle.extractfile(manifest))
        if (not isinstance(info, dict) or info.get("format") != "postgres-custom"
                or info.get("bytes") != dump.size):
            raise ValueError("Invalid backup manifest.")
        target = destination / "database.dump"
        with bundle.extractfile(dump) as source, target.open("xb") as out:
            os.chmod(target, 0o600)
            shutil.copyfileobj(source, out)
        with target.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != info.get("sha256"):
            raise ValueError("Backup checksum mismatch.")
        return target


def verify_backup(ciphertext, work_dir, keyring):
    ciphertext = Path(ciphertext).expanduser().resolve(strict=True)
    if not ciphertext.is_file() or ciphertext.stat().st_size == 0:
        raise ValueError("Invalid ciphertext.")
    work_dir = external_directory(work_dir)
    keyring = external_directory(keyring)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("PG") and k not in
           ("DATABASE_URL", "MTUNZ_BACKUP_DATABASE_URL")}
    with tempfile.TemporaryDirectory(prefix=".mtunz_verify_", dir=work_dir) as temp:
        folder = Path(temp)
        archive = folder / "backup.tar"
        result = subprocess.run(
            ["gpg", "--no-options", "--homedir", str(keyring), "--batch", "--no-tty",
             "--no-auto-key-retrieve", "--output", str(archive), "--decrypt", str(ciphertext)],
            env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=300, check=False)
        if result.returncode or not archive.is_file():
            raise RuntimeError("Backup decryption failed.")
        extracted = folder / "verified"
        extracted.mkdir(mode=0o700)
        dump = verify_archive(archive, extracted)
        result = subprocess.run(["pg_restore", "--list", str(dump)], env=env,
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, timeout=300, check=False)
        if result.returncode:
            raise RuntimeError("PostgreSQL archive listing failed.")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup")
    parser.add_argument("--work-dir", required=True)
    parser.add_argument("--keyring", required=True)
    args = parser.parse_args()
    try:
        verify_backup(args.backup, args.work_dir, args.keyring)
    except Exception:
        parser.exit(1, "Backup verification failed. Check tools, key and private configuration.\n")
    print("Backup decrypted, checksum verified and PostgreSQL archive readable. No database connection.")


if __name__ == "__main__":
    main()
