# Velero: check coverage, test a restore, move to a new object store

**Symptom / when to use:** before any change window (coverage), once a month (restore test), or
when the backup target must change, for example away from an unmaintained MinIO.
**Who:** platform operator; the owner of the restored application confirms the data.
**Expected result:** every namespace with persistent data has a recent successful backup, one
namespace was restored and verified this month with its time written down, and the backups land
where the design says.

Variables: `CTX` (kubectl context), `NS` (namespace to test), `BSL` (backup storage location).

## 1. Coverage: what has data and is not backed up

```bash
# namespaces that own PVCs
kubectl --context $CTX get pvc -A -o jsonpath='{range .items[*]}{.metadata.namespace}{"\n"}{end}' | sort -u > with-data.txt
# namespaces covered by schedules ("*" means all)
velero --kubecontext $CTX schedule get -o json \
  | jq -r '(.items // [.])[] | .spec.template.includedNamespaces[]?' | sort -u > covered.txt
comm -23 with-data.txt covered.txt      # must print nothing, unless covered.txt contains "*"
```

Then, per schedule, the last successful backup must be younger than its interval plus a margin:

```bash
velero --kubecontext $CTX backup get --selector velero.io/schedule-name=<schedule> | head -3
```

**Check:** nothing listed by `comm`; no schedule older than its interval. Alert on it permanently
with the metric `velero_backup_last_successful_timestamp` (for example: older than 26 h for a daily
schedule), not with a calendar reminder.

## 2. Restore test into a scratch namespace (monthly)

Production keeps running: the restore goes to a different namespace.

```bash
start=$(date +%s)
velero --kubecontext $CTX restore create test-$(date +%Y%m) \
  --from-backup <latest backup of NS> --namespace-mappings $NS:$NS-restore-test --wait
echo "restore took $(( $(date +%s) - start )) s"
```

1. The application owner checks the data in `$NS-restore-test` (a row count, a checksum, a login).
2. Write down: date, backup used, size, **restore time** (this is your measured RTO), result.
3. `kubectl --context $CTX delete namespace $NS-restore-test`.

Restoring into a mapped namespace can collide with cluster-scoped objects (ingress hosts,
ClusterRoles, webhooks); exclude them with `--exclude-resources` if needed.

**Check:** data verified by the owner; time recorded. A backup that has never been restored is a
hypothesis.

## 3. Move to a new object store without losing history

Do not copy the old bucket. Velero's file-system backups live in Kopia repositories that Velero
manages; let new backups start fresh in the new store and keep the old one readable until its
backups expire.

```bash
# 1. the new store: a bucket, versioning on, credentials in a Secret (key "cloud")
kubectl --context $CTX -n velero create secret generic bsl-new --from-file=cloud=./credentials-new
velero --kubecontext $CTX backup-location create new --provider aws --bucket <bucket> \
  --config region=<region>,s3ForcePathStyle=true,s3Url=https://<new-endpoint> \
  --credential bsl-new=cloud
velero --kubecontext $CTX backup-location get              # "new": Available
# 2. new backups go there
velero --kubecontext $CTX backup-location set new --default
# 3. the old store stops receiving writes but stays restorable
kubectl --context $CTX -n velero patch backupstoragelocation default --type merge -p '{"spec":{"accessMode":"ReadOnly"}}'
# 4. schedules that name a location explicitly: edit them to "new"
velero --kubecontext $CTX schedule get -o json | jq -r '(.items // [.])[] | "\(.metadata.name) \(.spec.template.storageLocation)"'
```

Run one backup by hand to the new location and do step 2 (restore test) from it **before** the
next window. Retire the old store only when its last backup has passed its TTL.

**Check:** a backup completed in `new`; a restore from it verified; the old location `ReadOnly`.

## Rollback

| Reached | How to go back |
|---|---|
| Restore test created objects in the wrong place | Delete the scratch namespace; production was never touched |
| New location fails | `velero backup-location set default --default` and patch it back to `ReadWrite` |
| Old store retired too early | Nothing to restore from: that is why it waits for the TTL |
