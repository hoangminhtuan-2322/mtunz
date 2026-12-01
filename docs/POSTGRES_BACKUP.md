# PostgreSQL backup and recovery

The live database is PostgreSQL. SQLite backup is for local development only.

- Run on a trusted workstation with a PostgreSQL client compatible with the server.
- Set `MTUNZ_BACKUP_DATABASE_URL` privately to a direct (non-pooled) Neon connection with TLS; prefer `sslmode=verify-full`. Never paste the URL into Git, logs, or command arguments.
- Run `python backup.py backups`. A successful run creates a private directory containing a custom-format dump and a SHA-256 manifest. Archive metadata excludes the connection string. Database contents include private messages and attachment bytes; encrypt and store backups outside the repository and provider.
- The dump omits owner and grant restoration. Configure required roles and privileges separately before any recovery.
- Check the SHA-256 hash and archive listing before restoring. Restore only to a new isolated empty database initially, using `pg_restore --exit-on-error --no-owner --no-privileges --dbname <isolated-database>` with the dump path and securely supplied connection settings. Never point a drill at production. Verify application readiness, accounts, messages, attachments and access control.
- CI performs an isolated backup/restore exercise with synthetic records on a disposable PostgreSQL service. It does not copy or modify Neon production.
- Actual backup schedule, encrypted external storage, retention and production recovery drills require separate configuration. Creating this utility does not mean production backups are already running.

## Phase 1: encrypted off-provider backup (candidate)

Run only on a trusted private host, outside public CI. Install PostgreSQL 17
client tools, Python 3.12+, the existing requirements and GnuPG. Prepare
three existing private directories outside the checkout: a disk-encrypted
work directory (temporarily contains plaintext), an external backup destination,
and a private GPG home containing the intended recipient public key. Keep the
corresponding recovery private key offline and verify the full fingerprint
independently. Never store either key or database credentials in the repository.

Configure MTUNZ_BACKUP_DATABASE_URL in the private host's secret environment
using the direct Neon endpoint with TLS (prefer sslmode=verify-full).
Example (replace the paths and fingerprint; do not paste credentials in chat):

    python encrypted_postgres_backup.py --output /private/backup --work-dir /private/work --keyring /private/gnupg --recipient FULL_VERIFIED_FINGERPRINT

The wrapper validates the dump manifest and SHA-256 before packaging, encrypts
both files to the selected public key, and publishes only ciphertext. A nonzero
exit code means the job failed; configure an owner alert. Temporary files are
removed on normal exit and handled exceptions, but this is not secure erasure;
use encrypted local storage and inspect leftovers after an abnormal crash.
No automatic deletion or remote uploads are implemented.

Configure a daily job on the trusted host (e.g. Windows Task Scheduler or
cron), with a private secret environment and a single-instance policy; the job
must fail visibly if the host, backup volume or GPG key is unavailable. Verify
a real scheduled result before treating backups as automatic. Keep an external
copy independent of Neon and test recovery regularly. Retention requires owner
approval and must account for account-deletion/privacy obligations.

Recovery drill: decrypt a copy into a private encrypted work directory using
the offline recovery key. Inspect the tar listing (only database.dump and
BACKUP_INFO.json); extract in a fresh private directory, check the SHA-256,
size and archive listing, and follow the isolated pg_restore procedure above.
Do not restore to production. The synthetic encryption test proves encryption,
decryption and failure handling only; it does not replace a real restore drill.

Run synthetic tests with:

    python -m pytest -q tests/test_encrypted_postgres_backup.py

Activation status: candidate code only; no private host, key, external
destination or live scheduled logical backup has been configured.

### Offline verification (phase 1)

On a trusted recovery host with the corresponding private key available through
GPG (unlock it through the local agent if required), run:

    python verify_encrypted_backup.py /private/backup/example.tar.gpg --work-dir /private/work --keyring /private/recovery-gnupg

This verifies successful decryption, the exact archive member names and types,
manifest size and SHA-256, and a successful pg_restore --list. It never connects
to a database or executes pg_restore against a target. A wrong key, corrupt file,
unexpected archive entry or unreadable PostgreSQL archive must return nonzero.
Plaintext is temporary on the encrypted work volume; this is not secure erasure.
This is an integrity/readability check, not proof of a full database restore.
Continue to perform an isolated restoration exercise with approved credentials.

CI additionally exercises the actual pg_dump -> GPG -> offline verify path on
a disposable PostgreSQL service with a synthetic key. The production schedule,
private key custody and off-provider backup destination remain owner actions.
