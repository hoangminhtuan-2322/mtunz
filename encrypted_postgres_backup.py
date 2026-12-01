"""Private-host encrypted PostgreSQL backup. Never run with production data in public CI."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import time
import uuid


def external_directory(value):
    path = Path(value).expanduser().resolve(strict=True)
    root = Path(__file__).resolve().parent
    if not path.is_dir() or path == root or root in path.parents:
        raise ValueError("Use an existing private directory outside the repository.")
    return path


def fingerprint(value):
    value = value.strip().upper()
    if not re.fullmatch(r"[0-9A-F]{40}|[0-9A-F]{64}", value):
        raise ValueError("Provide a verified full OpenPGP recipient fingerprint.")
    return value


def encrypt_backup(backup_dir, output_dir, work_dir, recipient, keyring):
    """Validate an existing dump, package it, then publish ciphertext atomically."""
    recipient = fingerprint(recipient)
    output_dir = external_directory(output_dir)
    work_dir = external_directory(work_dir)
    keyring = external_directory(keyring)
    backup_dir = Path(backup_dir)
    dump = backup_dir / "database.dump"
    manifest = backup_dir / "BACKUP_INFO.json"
    if any(not p.is_file() or p.is_symlink() for p in (dump, manifest)):
        raise ValueError("Missing or invalid backup files.")
    info = json.loads(manifest.read_text(encoding="utf-8"))
    with dump.open("rb") as f:
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    if (info.get("format") != "postgres-custom" or dump.stat().st_size == 0
            or info.get("bytes") != dump.stat().st_size or info.get("sha256") != actual):
        raise ValueError("Backup integrity check failed.")
    target = output_dir / ("mtunz_pg_" + time.strftime("%Y%m%d_%H%M%S", time.gmtime())
                           + "_" + uuid.uuid4().hex + ".tar.gpg")
    with tempfile.TemporaryDirectory(prefix=".mtunz_encrypt_", dir=work_dir) as private:
        archive = Path(private) / "backup.tar"
        with archive.open("xb") as stream:
            os.chmod(archive, 0o600)
            with tarfile.open(fileobj=stream, mode="w") as bundle:
                bundle.add(dump, arcname="database.dump", recursive=False)
                bundle.add(manifest, arcname="BACKUP_INFO.json", recursive=False)
        with tempfile.TemporaryDirectory(prefix=".mtunz_cipher_", dir=output_dir) as staging:
            ciphertext = Path(staging) / "backup.gpg"
            env = {k: v for k, v in os.environ.items()
                   if not k.startswith("PG") and k not in
                   ("DATABASE_URL", "MTUNZ_BACKUP_DATABASE_URL")}
            try:
                result = subprocess.run(
                    ["gpg", "--no-options", "--homedir", str(keyring), "--batch", "--no-tty",
                     "--no-auto-key-retrieve", "--auto-key-locate", "local",
                     "--trust-model", "always", "--recipient", recipient,
                     "--output", str(ciphertext), "--encrypt", str(archive)],
                    env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, timeout=300, check=False)
            except (OSError, subprocess.TimeoutExpired):
                raise RuntimeError("Encryption unavailable or timed out.") from None
            if result.returncode or not ciphertext.is_file() or ciphertext.stat().st_size == 0:
                raise RuntimeError("Encryption failed; no backup published.")
            os.chmod(ciphertext, 0o600)
            os.replace(ciphertext, target)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, help="Existing private external backup directory")
    parser.add_argument("--work-dir", required=True, help="Existing private, disk-encrypted work directory")
    parser.add_argument("--keyring", required=True, help="Private GPG home with recipient public key")
    parser.add_argument("--recipient", required=True, help="Independently verified public key fingerprint")
    args = parser.parse_args()
    try:
        output = external_directory(args.output)
        work = external_directory(args.work_dir)
        keyring = external_directory(args.keyring)
        recipient = fingerprint(args.recipient)
        url = os.environ.get("MTUNZ_BACKUP_DATABASE_URL", "").strip()
        if not url:
            raise ValueError("Direct backup database configuration is missing.")
        from postgres_backup import make_postgres_backup
        with tempfile.TemporaryDirectory(prefix=".mtunz_dump_", dir=work) as temp:
            dump_dir = make_postgres_backup(temp, url)
            encrypted = encrypt_backup(dump_dir, output, work, recipient, keyring)
    except Exception:
        # Database details, secrets and GPG stderr must not appear in scheduler logs.
        parser.exit(1, "Encrypted backup failed. Check private configuration and tools.\n")
    print("Encrypted backup created: " + encrypted.name)


if __name__ == "__main__":
    main()
