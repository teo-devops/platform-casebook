# Lab: Velero on SeaweedFS, with a restore you can measure

Backs up a namespace with a volume to a self-hosted S3 (SeaweedFS), restores it into a scratch
namespace while the original keeps running, deletes the original, restores it and checks the data
by checksum. Each step prints how long it took.

Explanation: [docs/labs/velero-seaweedfs-restore.md](../../docs/labs/velero-seaweedfs-restore.md).
Case: [0001, appendix B](../../docs/cases/0001-scale-in-and-cp-only-upgrade/README.md).

```bash
make all     # ~10 min
make down
```

Needs `docker`, `kind`, `kubectl`, `curl` and ~3 GiB of free RAM. The credentials in `s3.json` and
`credentials` exist only inside this lab.
