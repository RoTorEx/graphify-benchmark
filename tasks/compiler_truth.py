#!/usr/bin/env python3
"""T2Q3 ground truth from the Go compiler.

Adds a context parameter to (*Storage).UserByID in a disposable copy, then patches
exactly the calls the compiler rejects until everything, tests included, builds.
HOME is redirected because Go writes telemetry counters there.
"""
import json, os, pathlib, re, shutil, subprocess, sys
root = pathlib.Path(__file__).resolve().parent.parent
work = root / "targets" / "miniflux-typecheck"
shutil.rmtree(work, ignore_errors=True)
shutil.copytree(root / "targets" / "miniflux", work, ignore=shutil.ignore_patterns(".git", "graphify-out"))
go = sys.argv[1] if len(sys.argv) > 1 else "go"
c = root / ".cache" / "go"
env = {**os.environ, "HOME": str(root / ".home"), "GOPATH": str(c / "path"), "GOMODCACHE": str(c / "mod"), "GOCACHE": str(c / "build"),
       "GOENV": "off", "GOTOOLCHAIN": os.environ.get("GOTOOLCHAIN", "local"), "GOFLAGS": "-modcacherw"}
def build():
    out = ""
    for tags in ("", "integration"):
        p = subprocess.run([go, "test", "-count=1", "-run", "^$", "-gcflags=-e", f"-tags={tags}", "./..."], cwd=work, env=env, capture_output=True, text=True)
        out += p.stdout + p.stderr
        if p.returncode == 0: continue
    return p.returncode, out
code, out = build()
if code: sys.exit("baseline does not build:\n" + out[-3000:])
user = work / "internal/storage/user.go"
s = user.read_text(); sig = "UserByID(userID int64) (*model.User, error)"
assert s.count(sig) == 1
s = s.replace(sig, "UserByID(_ context.Context, userID int64) (*model.User, error)")
if '"context"' not in s: s = s.replace("import (", 'import (\n\t"context"', 1)
user.write_text(s)
sites, rounds = set(), 0
while True:
    code, out = build(); rounds += 1
    hits = {(f.removeprefix("./"), int(l)) for f, l in re.findall(r"^(?:vet: )?(\S+\.go):(\d+):\d+: not enough arguments in call to \S*UserByID", out, re.M)}
    if not hits: break
    for f, l in hits:
        p = work / f; lines = p.read_text().split("\n")
        lines[l - 1] = lines[l - 1].replace("UserByID(", "UserByID(nil, ", 1); p.write_text("\n".join(lines))
    sites |= hits
if code: sys.exit("still failing for another reason:\n" + out[-3000:])
files = sorted({f for f, _ in sites} | {"internal/storage/user.go"})
(root / "tasks" / "t2q3_compiler_truth.json").write_text(json.dumps({"files": files, "call_sites": sorted([f"{f}:{l}" for f, l in sites]), "build_rounds": rounds}, indent=1) + "\n")
shutil.rmtree(work); print(len(files), "files,", len(sites), "call sites,", rounds, "rounds")
