#!/usr/bin/env python3
"""Run a command; print wall time and peak RSS summed over its process tree."""
import json, subprocess, sys, time

def tree_rss(root):
    out = subprocess.run(["ps", "-axo", "pid=,ppid=,rss="], capture_output=True, text=True).stdout
    kids, rss = {}, {}
    for line in out.splitlines():
        pid, ppid, r = map(int, line.split())
        kids.setdefault(ppid, []).append(pid); rss[pid] = r
    total, stack, n = 0, [root], 0
    while stack:
        p = stack.pop(); total += rss.get(p, 0); n += 1; stack += kids.get(p, [])
    return total, n

log, cmd = sys.argv[1], sys.argv[2:]
with open(log, "w") as fh:
    t = time.perf_counter()
    p = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT)
    peak = procs = 0
    while p.poll() is None:
        r, n = tree_rss(p.pid)
        peak, procs = max(peak, r), max(procs, n)
        time.sleep(0.05)
    wall = time.perf_counter() - t
print(json.dumps({"exit": p.returncode, "wall_s": round(wall, 2), "peak_tree_rss_mb": round(peak / 1024, 1), "max_processes": procs}))
