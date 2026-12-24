#!/usr/bin/env python3
"""Build results.json from pins, evidence, trial logs and answers."""
import json, pathlib, re, statistics
root = pathlib.Path(__file__).resolve().parent.parent
J = lambda p: json.loads((root / p).read_text())
pins, answers, questions = J("pins.json"), J("tasks/answers.json"), J("tasks/questions.json")
indexing = {}
for line in (root / "audit/evidence/cold-index.txt").read_text().splitlines():
    t, _, blob = line.split(" ", 2); indexing.setdefault(t, []).append(json.loads(blob))
sizes = {"sqlite-utils": (2313, 6071, 2467831, 7288), "miniflux": (4963, 25967, 8923398, 25120)}
indexing = {t: {"wall_s": [r["wall_s"] for r in rs], "median_wall_s": statistics.median(r["wall_s"] for r in rs),
                "peak_tree_rss_mb": max(r["peak_tree_rss_mb"] for r in rs), "nodes": sizes[t][0], "edges": sizes[t][1],
                "graph_json_bytes": sizes[t][2], "output_dir_kib": sizes[t][3]} for t, rs in indexing.items()}
refresh, key = [], None
for line in (root / "audit/evidence/refresh.txt").read_text().splitlines():
    if m := re.match(r"(\S+) (\w+)\s+(\{.*)", line): refresh.append({"step": m[1], "command": m[2], **json.loads(m[3])})
    elif m := re.match(r"(\S+) (ext|upd) vs cold:", line): key = (m[1], m[2])
    elif line.startswith('{"refreshed"'): refresh.append({"step": key[0], "compare": key[1], **json.loads(line)})
tasks = []
for q, a in answers.items():
    if isinstance(a["truth"], str):
        truth = J("tasks/" + a["truth"])["files"]; cites = J("tasks/" + a["truth"])["call_sites"]
    else:
        truth = [x[0] for x in a["truth"]]; cites = [{"item": n, "file": f, "line": l, "contains": c} for n, f, l, c in a["truth"]]
    row = {"id": q, "target": {"T1": "sqlite-utils", "T2": "miniflux"}[q[:2]], "question": questions[q], "truth_items": len(truth), "ground_truth": cites}
    for m in ("direct", "graphify"):
        steps = [json.loads(l) for l in (root / f"tasks/trials/{q}.{m}.jsonl").read_text().splitlines()]; x = a[m]
        keep = [s for i, s in enumerate(steps) if i not in x["avoidable_steps"]]
        size = lambda ss: sum(s["bytes"] for s in ss)
        row[m] = {"steps": len(steps), "bytes": size(steps), "approx_tokens": size(steps) // 4, "tool_seconds": round(sum(s["tool_s"] for s in steps), 2),
                  "bytes_without_avoidable_steps": size(keep), "recall": round(1 - len(x["missed"]) / len(truth), 3), "precision": round((len(truth) - len(x["missed"])) / (len(truth) - len(x["missed"]) + len(x.get("final_false", []))), 3),
                  "missed": x["missed"], "false_leads_from_tool": x["tool_false"], "note": x.get("note", "")}
        if m == "graphify":
            row[m]["graph_edges_only_recall"] = round(1 - len(x["graph_edges_only_missed"]) / len(truth), 3); row[m]["graph_edges_only_missed"] = x["graph_edges_only_missed"]
    tasks.append(row)
totals = {m: {k: round(sum(t[m][k] for t in tasks), 2) for k in ("steps", "bytes", "approx_tokens", "tool_seconds", "bytes_without_avoidable_steps")} for m in ("direct", "graphify")}
(root / "results.json").write_text(json.dumps({"pins": pins, "indexing": indexing, "refresh": refresh, "coverage": J("tasks/coverage.json"), "tasks": tasks, "totals": totals}, indent=1) + "\n")
print(json.dumps(totals, indent=1))
for t in tasks: print(t["id"], *(f'{m}: {t[m]["steps"]} steps {t[m]["bytes"]}B {t[m]["tool_seconds"]}s R={t[m]["recall"]} trimmed {t[m]["bytes_without_avoidable_steps"]}B |' for m in ("direct", "graphify")), "graph-only R", t["graphify"]["graph_edges_only_recall"])
