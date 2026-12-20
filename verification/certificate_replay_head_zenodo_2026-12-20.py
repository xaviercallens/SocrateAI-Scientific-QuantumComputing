#!/usr/bin/env python3
"""Replay paper/dist/zenodo_staging_manifest.json against the committed state (git HEAD blobs).

Why: other agents were concurrently editing/restaging paper/ in the working tree while this
verification ran, so the working-tree result is not stable. HEAD blobs are immutable.
Read-only (git show only)."""
import hashlib, json, subprocess, sys

def blob(path):
    try:
        return subprocess.run(["git", "show", "HEAD:" + path], capture_output=True, check=True).stdout
    except Exception:
        return None

man = json.loads(blob("paper/dist/zenodo_staging_manifest.json"))
rows = []
for fe in man["files"]:
    src = blob(fe["relative_source"])
    stg = blob(man["bundle_directory"] + "/" + fe["filename"])
    hs = hashlib.sha256(src).hexdigest() if src is not None else None
    hg = hashlib.sha256(stg).hexdigest() if stg is not None else None
    rows.append({"file": fe["filename"], "claimed": fe["sha256"], "source": fe["relative_source"],
                 "source_head": hs, "source_status": "MISSING" if hs is None else ("OK" if hs == fe["sha256"] else "MISMATCH"),
                 "staged_head": hg, "staged_status": "MISSING" if hg is None else ("OK" if hg == fe["sha256"] else "MISMATCH")})
json.dump(rows, sys.stdout, indent=1)
