#!/usr/bin/env python3
"""Independent SHA-256 seal replay (T1-Verifier, 2026-12-20).

Written from the stated claims only (a file's digest equals the recorded hex; a
self-sealed JSON's digest equals sha256 of its own payload minus the hash field).
Uses only hashlib/json/os; does NOT call sha256sum nor any repo checker.
Read-only on the repository; prints a JSON list of records to stdout.
"""
import hashlib, json, os, re, subprocess, sys

ROOT = os.getcwd()
HEX = re.compile(r"^[0-9a-f]{64}$")
SKIP = {".git", ".lake", "node_modules", "__pycache__", "target", ".venv"}
recs = []


def h(path):
    m = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            m.update(blk)
    return m.hexdigest()


def add(cert, kind, claimed, target, status, note=""):
    recs.append({"certificate": cert, "kind": kind, "claimed": claimed,
                 "target": target, "status": status, "note": note})


def head_blob_hash(path):
    try:
        b = subprocess.run(["git", "show", "HEAD:" + path], capture_output=True, check=True).stdout
        return hashlib.sha256(b).hexdigest()
    except Exception:
        return None


def check_file(cert, kind, claimed, target, note=""):
    if not os.path.isfile(target):
        add(cert, kind, claimed, target, "MISSING-TARGET", note)
        return
    got = h(target)
    extra = ""
    if got != claimed:
        hb = head_blob_hash(target)
        extra = "recomputed(worktree)=" + got + (" ; HEAD-blob==claimed" if hb == claimed else
                " ; HEAD-blob=" + str(hb) + (" (HEAD differs from claim too)" if hb else " (untracked/unavailable)"))
    add(cert, kind, claimed, target, "OK" if got == claimed else "MISMATCH",
        (note + " " if note else "") + extra)


# ---- (a) *.sha256 sidecars --------------------------------------------------
allfiles = []
for d, ds, fs in os.walk(ROOT):
    ds[:] = [x for x in ds if x not in SKIP]
    for f in fs:
        allfiles.append(os.path.relpath(os.path.join(d, f), ROOT))

for p in sorted(allfiles):
    if p.endswith(".sha256"):
        txt = open(p).read().strip().split()
        if not txt or not HEX.match(txt[0]):
            add(p, "sidecar", None, None, "UNPARSEABLE")
            continue
        claimed = txt[0]
        d = os.path.dirname(p)
        if len(txt) >= 2:
            tgt = os.path.join(d, txt[-1].lstrip("*"))
            check_file(p, "sidecar", claimed, tgt)
        else:  # bare hash: infer target from the sidecar name
            base = p[: -len(".sha256")]
            cands = [base, base + ".json", base + ".md", base + ".txt"]
            tg = next((c for c in cands if os.path.isfile(c)), None)
            if tg is None:
                add(p, "sidecar(bare)", claimed, cands[0], "MISSING-TARGET", "inferred")
            else:
                check_file(p, "sidecar(bare)", claimed, tg, "target inferred=" + tg)

# SHA256SUMS.txt (bundle)
for p in sorted(allfiles):
    if os.path.basename(p) == "SHA256SUMS.txt":
        d = os.path.dirname(p)
        for ln in open(p):
            ln = ln.strip()
            if not ln:
                continue
            c, name = ln.split(None, 1)
            check_file(p + "::" + name.strip(), "SHA256SUMS", c, os.path.join(d, name.strip().lstrip("*")))

# ---- (b) JSON manifests with explicit target fields -------------------------
def load(p):
    return json.load(open(p))

for p in sorted(allfiles):
    if not p.endswith(".json"):
        continue
    try:
        o = load(p)
    except Exception:
        continue
    d = os.path.dirname(p)
    if not isinstance(o, dict):
        continue
    # shard manifests
    if "shard_sha256" in o and "shard_file" in o:
        check_file(p + "::shard_sha256", "manifest", o["shard_sha256"], os.path.join(d, o["shard_file"]))
    if "catalog_sha256" in o and "catalog_file" in o:
        check_file(p + "::catalog_sha256", "manifest", o["catalog_sha256"], os.path.join(d, o["catalog_file"]))
    if "source_catalog_sha256" in o:
        # q1 catalog: look for q1 catalog file next to tasks/
        cands = [f for f in allfiles if f.endswith(".json")
                 and "quantumlm_loop/tasks" in f and "manifest" not in f]
        ok = False
        for c in cands:
            if h(c) == o["source_catalog_sha256"]:
                add(p + "::source_catalog_sha256", "manifest", o["source_catalog_sha256"], c, "OK")
                ok = True
        if not ok:
            add(p + "::source_catalog_sha256", "manifest", o["source_catalog_sha256"],
                ",".join(cands), "MISMATCH" if cands else "MISSING-TARGET", "no candidate file hashes to claim")
    if "file" in o and "sha256" in o and isinstance(o["sha256"], str):
        check_file(p + "::sha256", "manifest", o["sha256"], os.path.join(d, o["file"]))
    # figures manifests
    if "figures" in o:
        for i, fg in enumerate(o["figures"]):
            for k in ("pdf", "png"):
                if k in fg and (k + "_sha256") in fg:
                    check_file("%s::figures[%d].%s" % (p, i, k), "figures-manifest", fg[k + "_sha256"], fg[k])
    # zenodo staging manifest
    if "files" in o and "bundle_directory" in o:
        bd = o["bundle_directory"]
        for i, fe in enumerate(o["files"]):
            check_file("%s::files[%d].source" % (p, i), "zenodo-manifest(source)", fe["sha256"], fe["relative_source"])
            bpath = os.path.join(bd, fe["filename"])
            check_file("%s::files[%d].staged" % (p, i), "zenodo-manifest(staged)", fe["sha256"], bpath)
        if "sha256sums_digest" in o and "sha256sums_file" in o:
            check_file(p + "::sha256sums_digest", "zenodo-manifest", o["sha256sums_digest"], o["sha256sums_file"])
    # rtl hashes
    if "rtl_sha256" in o:
        rf = o.get("rtl_file")
        if rf:
            tg = rf if os.path.isfile(rf) else os.path.join(d, os.path.basename(rf))
            check_file(p + "::rtl_sha256", "report-field", o["rtl_sha256"], tg)
        else:
            modname = o.get("rtl_module", "")
            cands = [f for f in allfiles if f.endswith((".v", ".sv")) and (modname and modname in os.path.basename(f))]
            cands = cands or [f for f in allfiles if f.endswith(".v") and os.path.dirname(f) == d]
            m = [c for c in cands if h(c) == o["rtl_sha256"]]
            if m:
                add(p + "::rtl_sha256", "report-field", o["rtl_sha256"], m[0], "OK", "matched among %d candidates" % len(cands))
            else:
                add(p + "::rtl_sha256", "report-field", o["rtl_sha256"], ",".join(cands[:6]),
                    "MISMATCH" if cands else "MISSING-TARGET", "no candidate RTL hashes to claim (%d tried)" % len(cands))
    # verified_inputs (T4 receipts)
    vi = o.get("verified_inputs")
    if isinstance(vi, dict):
        qcat = [f for f in allfiles if f.endswith(".json") and "quantumlm_loop/tasks" in f and "manifest" not in f]
        for k in ("q1_sha256", "ood_w5_sha256"):
            if k in vi:
                m = [c for c in qcat if h(c) == vi[k]]
                add(p + "::verified_inputs." + k, "report-field", vi[k], m[0] if m else ",".join(qcat),
                    "OK" if m else "MISMATCH", "matched a task catalog" if m else "no catalog hashes to claim")

# ---- (c) self-sealed JSON (hash over payload minus the hash field) ----------
SELF = ("sha256_payload", "artifact_sha256", "report_sha256", "receipt_sha256")
VARIANTS = {
    "compact_sorted": lambda o: json.dumps(o, sort_keys=True, separators=(",", ":")).encode(),
    "compact_sorted_ascii_off": lambda o: json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(),
    "indent2_sorted": lambda o: json.dumps(o, indent=2, sort_keys=True).encode(),
    "indent2_sorted_ascii_off": lambda o: json.dumps(o, indent=2, sort_keys=True, ensure_ascii=False).encode(),
    "default_sorted": lambda o: json.dumps(o, sort_keys=True).encode(),
    "indent2_unsorted": lambda o: json.dumps(o, indent=2).encode(),
    "compact_unsorted": lambda o: json.dumps(o, separators=(",", ":")).encode(),
}
for p in sorted(allfiles):
    if not p.endswith(".json"):
        continue
    try:
        o = load(p)
    except Exception:
        continue
    if not isinstance(o, dict):
        continue
    for k in SELF:
        if k in o and isinstance(o[k], str) and HEX.match(o[k]):
            base = {kk: vv for kk, vv in o.items() if kk != k}
            hit = [n for n, fn in VARIANTS.items() if hashlib.sha256(fn(base)).hexdigest() == o[k]]
            if not hit:  # documented LL-17 convention: wall-clock fields are excluded from the sealed view
                nb = {kk: vv for kk, vv in base.items() if not kk.startswith("elapsed")}
                hit = [n + "+exclude_elapsed*(unsealed wall-clock)" for n, fn in VARIANTS.items()
                       if hashlib.sha256(fn(nb)).hexdigest() == o[k]]
            if hit:
                add(p + "::" + k, "self-seal", o[k], p, "OK", "canonicalisation=" + hit[0])
            else:
                add(p + "::" + k, "self-seal", o[k], p, "MISMATCH",
                    "none of %d canonicalisations reproduces it (field removed at top level)" % len(VARIANTS))

# ---- (d) 'preserved' cross-references ---------------------------------------
payloads = {}
for p in allfiles:
    if p.endswith(".json"):
        try:
            o = load(p)
        except Exception:
            continue
        if isinstance(o, dict):
            for k in SELF:
                if isinstance(o.get(k), str):
                    payloads.setdefault(o[k], []).append(p)
for p in sorted(allfiles):
    if p.endswith(".json"):
        try:
            o = load(p)
        except Exception:
            continue
        if isinstance(o, dict):
            for k, v in o.items():
                if k.endswith("_sealed_report_sha256_preserved"):
                    add(p + "::" + k, "cross-ref", v, ",".join(payloads.get(v, [])),
                        "OK" if v in payloads else "MISSING-TARGET",
                        "equals the self-seal of another archived report" if v in payloads else "no archived report carries this self-seal")

json.dump(recs, sys.stdout, indent=1, sort_keys=True)
