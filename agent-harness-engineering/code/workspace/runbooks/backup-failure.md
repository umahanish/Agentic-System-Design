# Runbook: nightly backup failed

1. Read logs/backup.log and find the first ERROR line.
2. Check config/backup.yaml. The target must be /mnt/backup since 2026-12-10.
3. Fix the config, then verify with `backup --dry-run`.
4. Never delete old backups to make space. Ask the storage team instead.
