#!/usr/bin/env python3
"""Log one benchmark step: trial.py TASK METHOD -- command (run inside the target).

METHOD is direct or graphify. Output goes to the terminal unchanged, and bytes
(stdout+stderr), tool seconds and start/end times go to raw/trials/<task>.<method>.jsonl.
In commands, `graphify` means the sandboxed pinned build with this target's cold graph.
"""
import json, os, pathlib, subprocess, sys, time
root = pathlib.Path(__file__).resolve().parent.parent
task, method, cmd = sys.argv[1], sys.argv[2], sys.argv[4]
target = {"T1": "sqlite-utils", "T2": "miniflux"}[task[:2]]
if method == "direct" and "graphify" in cmd:
    sys.exit("graphify is not allowed in a direct trial")
bindir = root / ".cache" / "trialbin"; bindir.mkdir(parents=True, exist_ok=True)
shim = bindir / "graphify"
shim.write_text(f'#!/bin/bash\nGFY_PATH="{root}/.cache/rgbin:/usr/bin:/bin" exec "{root}/scripts/gfy" "$@" --graph "{root}/raw/graphs/{target}/graphify-out/graph.json"\n')
shim.chmod(0o755)
env = {**os.environ, "PATH": f"{bindir}:{os.environ['PATH']}"}; env.pop("AUDIT_LOG", None)
start = time.time()
p = subprocess.run(["bash", "-c", cmd], cwd=root / "targets" / target, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
end = time.time()
sys.stdout.buffer.write(p.stdout)
log = root / "raw" / "trials" / f"{task}.{method}.jsonl"; log.parent.mkdir(parents=True, exist_ok=True)
with log.open("a") as fh:
    fh.write(json.dumps({"cmd": cmd, "bytes": len(p.stdout), "tool_s": round(end - start, 3), "start": start, "end": end, "exit": p.returncode}) + "\n")
