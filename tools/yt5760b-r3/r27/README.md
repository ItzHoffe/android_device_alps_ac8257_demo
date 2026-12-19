# R27 enforcing test for YT5760B

Use the installed R26 system and vendor hashes in pack.py as the only install baseline. R26 reached the boot animation with enforcement active and repeatedly lost system_server. R27 is an offline candidate. Reaching Home and hardware behavior still need live verification.

## Policy changes

* Restore Android 10 startup execution on the system_server startup JIT cache and Dalvik cache. The JIT denial preceded repeated restarts. A live test must establish whether other failures remain.
* Permit init to inspect and launch yt5760b_acc through the existing process transition. No execute_no_trans permission was added.
* Restore the vendor OMX service's access to vendor Binder and its service manager. R26 media.codec aborted opening the driver.

The vendor overlay carries these build-specific platform repairs to avoid changing system. Reconcile them against the platform and vendor policy sources before a future platform upgrade.

## Offline build

Use the R26 build environment and a fresh sibling r27 directory. Keep the private R25m metadata differences (meta.json), recovery templates, images and keys outside Git. Set R to the absolute r27 path. From the mounted Android build tree run the following in a private mount namespace with the R26 host tools available.

```sh
export R
bash -eu "$R/compile.sh"
bash "$R/regression.sh" > "$R/checks.log"
bash "$R/image.sh"
```

Exit the namespace to release read-only mounts. Run bash package.sh from r27 with the same build account. It signs the SHA-256 manifest after the rehearsal. Verify the detached signature against the pinned release certificate before trusting the archives.

## Recovery

Run the read-only preflight again after entering OrangeFox and unmounting system, vendor and userdata. Stop on any mismatch, including filesystem metadata changes. The installer writes three vendor ranges. Rollback targets the exact pre-R26 R25m system and vendor. It does not revert userdata. Rehearsal exercises the archive range logic on files, without device or mount checks. Never substitute this rehearsal for live preflight.

Check enforcing mode, stable system_server and media.codec, ACC helper startup, audio, GNSS, Android Auto and same-boot ACC wake before accepting R27.
