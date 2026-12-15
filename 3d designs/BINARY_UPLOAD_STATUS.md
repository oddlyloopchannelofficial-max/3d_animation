# Binary upload status — investigated 2026-12-15

Repo: oddlyloopchannelofficial-max/3d_animation (HEAD c1b6a063 at investigation)
Question: can binary assets (GLB/JPG) in this library be pushed to GitHub
through an already-authorized, zero-cost route?

## Verdict: NO authorized binary route currently exists

No test push was made, because no legitimate already-authenticated route
was found. Nothing was bypassed and no credentials were read or exposed.

## Evidence

### 1. GitHub connector (the only authenticated route)
- `/opt/hatch/bin/github list-tools`: 46 tools. The only file-writing tools
  are `push_files` and `create_or_update_file`; both take `content` as a
  plain string (`create_or_update_file` explicitly: "Do not base64-encode
  it; this server does that"). No binary/base64/blob/release-asset upload
  tool exists in the catalog.
- Connector doc `references/snapshot-push.md` states the snapshot push is
  for "UTF-8 files, without … binary contents", capped at 2,000 files /
  16 MiB of UTF-8 content; "non-UTF-8 content … reject[s] the whole
  snapshot". It also forbids starting a separate auth flow
  (`gh auth login`, device authorization, PATs, embedded credentials).
- Prior verified finding stands: binary GLB/JPG push rejected 2026-12-15.

### 2. Local git / gh / LFS
- git 2.43.0 installed; gh 2.102.0 installed; git-lfs NOT installed.
- `gh auth status`: "You are not logged into any GitHub hosts."
- No global git config at all (no credential helper configured).
- No local clone of the repo exists under ~/workspace (no `.git` found,
  depth 4), so no configured remote.
- Direct network egress to GitHub from this VM does not work:
  `ssh -T git@github.com` → connection reset by proxy;
  `git ls-remote https://github.com/…` → timed out after 20 s.
  So even a user-registered SSH key or gh login would very likely not
  make VM-side `git push` work; only the connector reaches GitHub.

## Current state of the library (restoration confirmed)
- 17 `asset_card.json` manifests, `INDEX.md`, `index.json`,
  `LIBRARY_STATUS.md` and per-category READMEs are text and ARE in the repo.
- 20 binary files (GLB/JPG, ~13 MB total library) exist only in the local
  workspace copy, e.g. `Birds/bird_afk/afk_bird.glb` (1.1 MB, CC0) +
  `preview.jpg`.
- Each asset card records source, license and files (verified for
  BIR-bird_afk), and LIBRARY_STATUS.md documents re-acquisition:
  CC0/CC BY → re-download from source; procedural → run included script;
  humans → regenerate from identity.json + bake script.
  So the repo remains fully restorable without the binaries.

## Options if binaries in-repo are wanted (user decision, zero-cost)
1. User uploads via GitHub web UI (drag-and-drop into `3d designs/…`)
   from their own machine/browser — free, uses their own account session.
2. Keep manifest-only design (current) — restoration via asset cards.
3. Request binary support in the Muse GitHub connector (feature request).
Not viable: VM-side git/gh push (no auth + no direct GitHub egress),
Git LFS (not installed; also needs an authenticated git route).
