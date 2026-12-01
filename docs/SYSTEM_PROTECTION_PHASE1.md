# MTUNZ System Protection — Phase 1

## Production baseline (2026-12-02 ICT)

- GitHub main: eec4458d6cc6ddf7ba7e559644cbe10be980d25a
- Source recovery ref: backup/pre-system-protection-20261202 (do not force-push or delete).
- Android production baseline: com.mtunz.web, 1.0.0, versionCode 48. Preserve signing and existing client APIs.
- Neon production: mtunz-db / main / br-red-mud-a1ttvi03.
- Recovery checkpoint: backup-pre-system-protection-20261202 / br-shiny-sun-a1fncn58; ready, no compute.
- Recovery verification: phase1-restore-verification-20261202 / br-autumn-rain-a1j2n757; ready, isolated, 51 tables; aggregate reads of users, messages, attachments and Fishing succeeded. Test compute suspended after checks.
- Existing November snapshot and backup branches retained. New snapshot, scheduled snapshots and protected branches were rejected by the current Neon plan. No paid upgrade authorized.
- Render workspace confirmed and read-only inspected. Live deploy dep-dc7j7a68bjmc73eeqkv0 completed on 2026-12-02 ICT at the unchanged baseline commit. This manual deploy was not triggered by phase 1. Actual service healthCheckPath is empty despite render.yaml declaring /health. Auto-deploy checksPass, Free, Singapore, one instance; no PR previews. Direct HTTP health remains unverified. No production configuration changes made.

## GitHub protection (owner action, not yet applied)

In Settings > Rules > Rulesets, create an active branch ruleset targeting main. Prevent deletion and force pushes; require a pull request and up-to-date required checks: ui-check, web-android-parity, postgres-smoke, dependency-audit. Confirm actual check names on the candidate PR. Keep emergency recovery access with the owner; avoid requiring an unavailable second reviewer on a solo-owned project. Never bypass a failing check. Owner must review and approve each release. Do not make the scheduled retention job a mandatory PR check. The connected GitHub integration cannot administer rulesets (403).

## Backup policy

Neon branch checkpoints are same-provider recovery points, not independent encrypted backups. Do not delete earlier backups to make room automatically. Free branch quota is finite; review capacity before each upgrade. Do not run production credentials or dump contents in public GitHub Actions, upload them as artifacts, or commit them.

Use encrypted_postgres_backup.py (which calls the existing postgres_backup.py utility) and verify_encrypted_backup.py on a trusted private host with PostgreSQL 17 client and a direct TLS connection. Configure daily encrypted external backup only after the owner provides a private storage location and manages a recovery key independently. See docs/POSTGRES_BACKUP.md. Retain a recent daily copy and older verified copies according to available private storage, privacy/deletion policy and owner approval. Never automatically purge the last good backup. Check the digest, archive readability and a restore on a separate database. Record only results, timestamps and counts; no personal data or secrets.

## Release gate

1. Record current Git main SHA, live Render commit, health status and Android build; if unknown stop before deploying.
2. Take a fresh database recovery point and verify independently encrypted backup. Check rollback compatibility with schema and old Android clients.
3. Develop on a dedicated branch and open a PR. Test Web, Android, PostgreSQL, dependency audit; verify exact candidate SHA. Test actual Android device where behavior changes.
4. Owner approves before merge or deployment. Render auto-deploy may follow merge; do not merge until ready.
5. Verify live /health commit, public policies, logs, and non-destructive smoke tests. Record results. Never represent CI as proof of production health.

## Incident rollback

Stop further merges and identify failing release and last healthy SHA. Preserve logs and the current database before changes. For a code-only regression, use a reviewed revert PR or authorized Render rollback to the verified compatible artifact. Verify the live commit and health afterward. A code rollback does not roll back data or migrations. If schema/data recovery is required, restore into a separate branch first, validate accounts, attachments, messages, access controls and migrations. Production cutover requires explicit owner approval, a recovery plan for writes since backup, and confirmation of the exact target; never finalize a snapshot restore automatically.

## Remaining gates

- Owner-configured GitHub ruleset.
- Render live commit/configuration checked; configure and verify /health only during a separately authorized production change. Direct HTTP health verification remains outstanding.
- Private encrypted external backup destination, key custody, scheduled job and actual restore drill.
- Neon paid features only if separately authorized; otherwise use logical backups and manual branch checkpoints within quota.
- Earlier candidate bf367e96f1e45cc8c64c306f5f51d948c40734f8 passed all four CI checks (183 Python tests, 27 warnings). New offline verifier and encrypted archive integration require fresh candidate CI. No production changes or application-level recovery test claimed.
