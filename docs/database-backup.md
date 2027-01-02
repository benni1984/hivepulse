# Database backup

`backup-database.yml` runs every night (02:17 UTC): it dumps the production database, restores
the dump into an empty Postgres in the same job, encrypts it for the owner's
[age](https://github.com/FiloSottile/age) key and stores it under `db/` in a private Vercel Blob
store in Frankfurt. Backups older than 30 days are deleted; the newest seven always stay.

Neon's own point-in-time restore on the Free plan reaches back 6 hours only.

## Set up (once, by the owner)

1. Install age and make a key: `age-keygen -o hivepulse-backup.key`. It prints the public key
   (`age1…`; with a post-quantum key it is very long and starts `age1pq1…`, which needs age 1.3 or
   newer to encrypt and decrypt). **Keep the key file somewhere safe outside this computer too: without it no backup
   can be read.** It never goes into GitHub, Vercel or this repository.
2. GitHub → Settings → Secrets and variables → Actions → Variables: `BACKUP_AGE_RECIPIENT` =
   the public key.
3. Vercel → Storage → Create → Blob: **private**, region Frankfurt (`fra1`), connected to no
   project. Its read-write token is the secret `BACKUP_BLOB_TOKEN`.
4. The production connection string is the secret `BACKUP_DATABASE_URL`.
5. Actions → "Back up the production database" → Run workflow, and see it go green.

## Restore

1. Vercel → Storage → the backup store → `db/` → download the file of the day you need.
2. `age -d -i hivepulse-backup.key -o restore.dump hivepulse-….dump.age`
3. Restore into a **new, empty** database, never over the live one:
   `pg_restore --exit-on-error --no-owner --no-privileges -d "<new database>" restore.dump`
4. Check the data, then point `DATABASE_URL` at it in Vercel and deploy.
5. Delete `restore.dump`: it holds personal data in clear text.

A user deleted from the app remains in backups for up to 30 days.
