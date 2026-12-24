#!/usr/bin/env python3
"""Graph coverage facts used in REPORT.md, computed from the cold graphs."""
import json, pathlib, re
root = pathlib.Path(__file__).resolve().parent.parent
def load(t):
    g = json.load(open(root / f"raw/graphs/{t}/graphify-out/graph.json"))
    return {n["id"]: n for n in g["nodes"]}, g.get("links") or g["edges"]
def grep(t, pat, glob="*.go"):
    base = root / "targets" / t; r = re.compile(pat)
    return [(str(p.relative_to(base)), i) for p in sorted(base.rglob(glob)) if ".git" not in p.parts and p.is_file()
            for i, l in enumerate(p.read_text(errors="replace").splitlines(), 1) if r.search(l)]
n, L = load("miniflux")
calls = {}
for e in L:
    if e.get("relation") == "calls": calls.setdefault(e["target"], set()).add(e["source"])
out = {"html_nodes": sum((x.get("source_file") or "").endswith(".html") for x in n.values())}
acc = [i for i, x in n.items() if x.get("source_file") == "internal/config/options.go" and x["label"].startswith(".") and x["label"][1:2].isupper()]
used = {re.search(r"config\.Opts\.(\w+)\(", (root / "targets/miniflux" / f).read_text(errors="replace").splitlines()[l - 1]).group(1) for f, l in grep("miniflux", r"config\.Opts\.\w+\(")}
acc = [i for i in acc if n[i]["label"].strip(".()") in used]
out["config_accessors_called_via_config.Opts"] = len(acc)
out["config.Opts_production_call_lines"] = sum(not f.endswith("_test.go") for f, _ in grep("miniflux", r"config\.Opts\.\w+\("))
out["graph_calls_edges_from_production_code_outside_config"] = sum(not n[s]["source_file"].endswith("_test.go") and not n[s]["source_file"].startswith("internal/config/") for i in acc for s in calls.get(i, ()))
truth = set(json.load(open(root / "tasks/t2q3_compiler_truth.json"))["files"]); d = "internal/storage/user.go"
tid = [i for i, x in n.items() if x["label"].strip(".()") == "UserByID" and x.get("source_file") == d]
def cmp(s): return {"files": len(s), "missing": sorted(truth - s), "extra": sorted(s - truth)}
out["T2Q3_graph_edges_only"] = cmp({n[s]["source_file"] for t in tid for s in calls.get(t, ())} | {d})
out["T2Q3_raw_rg_UserByID("] = cmp({f for f, _ in grep("miniflux", r"UserByID\(")})
out["T2Q3_rg_store.UserByID("] = cmp({f for f, _ in grep("miniflux", r"(?i)store\.UserByID\(")} | {d})
s, SL = load("sqlite-utils")
doc = next(i for i, x in s.items() if x["label"] == "_insert_docs()")
out["sqlite_utils__insert_docs_edges"] = sorted(f'{s[e["source"]]["label"]} {e["relation"]} {s[e["target"]]["label"]}' for e in SL if doc in (e["source"], e["target"]))
print(json.dumps(out, indent=1))
