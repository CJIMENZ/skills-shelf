# What stays, whatever its size

Never delete or archive-and-remove:

- Anything without a confirmed identical copy, and anything that changed after it was uploaded.
- Files a program has open, or a folder a program is working in. Check again at the moment of removal; the tools do.
- Projects in progress, including render output whose owner has not said it is finished. Ask the owner of each project; one release does not cover the others.
- App data and settings: `~/Library`, `/Applications`, agent session folders (`.claude`, `.codex`), databases, virtual machine disks, model folders an app still uses.
- Photo libraries (`.photoslibrary`) and any phone backup.
- Passwords, keys, `.env` files, vaults, wallets, recovery codes and identity documents. Leave them where they are, do not upload them, and list only their path and size for the owner.
- Preservation copies made on purpose. `remove_archived.py` refuses any path with `preservation-copy` in it, and `--protect TEXT` adds your own.
- A repository with work that is not on its remote, unless the whole folder including `.git` is in the archive.
- Anything another job has on hold. Look for hold notes in the project first.
- Files shared with or owned by someone else.

Not here to be deleted, but often the quickest space: build output and package caches. Use the clear-rebuildable-caches skill for those; they do not need uploading.
