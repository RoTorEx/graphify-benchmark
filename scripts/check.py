#!/usr/bin/env python3
"""make check: results schema, ground-truth and report citations, report completeness."""
import json, pathlib, re, subprocess, sys
root = pathlib.Path(__file__).resolve().parent.parent
errors = []
def need(ok, msg):
    if not ok: errors.append(msg)
pins = json.loads((root / "pins.json").read_text()); r = json.loads((root / "results.json").read_text())
report = (root / "REPORT.md").read_text()
for name, p in pins.items():
    head = subprocess.run(["git", "-C", root / p["path"], "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    need(head == p["sha"], f"{name}: checkout {head or 'missing'} is not the pinned {p['sha']}")
    need(p["sha"] in report and p["url"] in report, f"{name}: pin missing from REPORT.md")
def line(repo, f, n):
    p = root / pins[repo]["path"] / f
    ls = p.read_text(errors="replace").splitlines() if p.is_file() else []
    return ls[n - 1] if 0 < n <= len(ls) else None
cites = 0
num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
need(r["pins"] == pins, "results.json pins differ from pins.json")
need(set(r["indexing"]) == {"sqlite-utils", "miniflux"} and all(len(x["wall_s"]) == 3 for x in r["indexing"].values()), "indexing: need 3 runs for 2 targets")
need(any(x.get("compare") for x in r["refresh"]), "refresh comparisons missing")
need([t["id"] for t in r["tasks"]] == [f"T{t}Q{q}" for t in (1, 2) for q in (1, 2, 3)], "need the 6 tasks in order")
for t in r["tasks"]:
    for m in ("direct", "graphify"):
        x = t[m]
        need(all(num(x.get(k)) for k in ("steps", "bytes", "approx_tokens", "tool_seconds", "recall", "precision")), f"{t['id']}.{m}: missing metric")
        need(0 <= x["recall"] <= 1 and 0 <= x["precision"] <= 1 and x["steps"] > 0, f"{t['id']}.{m}: metric out of range")
        need(f"{x['bytes']:,}" in report, f"{t['id']}.{m}: byte count not in REPORT.md")
    need(len(t["ground_truth"]) > 0, f"{t['id']}: no ground truth")
    for g in t["ground_truth"]:
        cites += 1
        f, n, want = (g["file"], g["line"], g["contains"]) if isinstance(g, dict) else (*[(a, int(b)) for a, b in [g.rsplit(":", 1)]][0], "UserByID(")
        got = line(t["target"], f, n); need(got is not None and want in got, f"{t['id']}: {f}:{n} does not contain {want!r}")
for m, x in r["totals"].items(): need(f"{x['bytes']:,}" in report, f"totals.{m} not in REPORT.md")
for repo, f, n in re.findall(r"`(sqlite-utils|miniflux|graphify)/([\w./-]+\.\w+):(\d+)`", report):
    cites += 1; need(line(repo, f, int(n)), f"REPORT.md: {repo}/{f}:{n} is missing or blank")
for h in ("Outbound privacy and security", "Setup, disk, indexing and refresh", "Head-to-head on six tasks", "Where Graphify helped", "Where Graphify missed edges", "Recommendation", "Limits"):
    need(re.search(rf"^#+ {re.escape(h)}$", report, re.M), f"REPORT.md: section {h!r} missing")
need("**Verdict:" in report, "REPORT.md: verdict missing")
if errors: sys.exit("\n".join(["FAIL"] + errors))
print(f"OK: schema, pins, {cites} citations, report sections")
