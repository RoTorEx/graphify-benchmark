#!/usr/bin/env python3
"""Compare a refreshed graph with a cold rebuild of the same tree."""
import collections, json, sys
def load(p):
    g = json.load(open(p)); links = g.get("links") or g.get("edges")
    nodes = {n["id"]: (n.get("label"), n.get("source_file")) for n in g["nodes"]}
    return nodes, {(l["source"], l["target"], l.get("relation")) for l in links}
rn, re_ = load(sys.argv[1]); cn, ce = load(sys.argv[2])
print(json.dumps({"refreshed": [len(rn), len(re_)], "cold": [len(cn), len(ce)],
  "ghost_nodes": len(rn.keys() - cn.keys()),
  "ghost_nodes_that_are_repo_symbols": sum(not k.startswith(("go_pkg_", "go_type_")) for k in rn.keys() - cn.keys()), "missing_nodes": len(cn.keys() - rn.keys()),
  "ghost_edges": len(re_ - ce), "missing_edges": len(ce - re_),
  "missing_edges_by_relation": dict(collections.Counter(r for _, _, r in ce - re_))}))
for name, s in (("ghost node", rn.keys() - cn.keys()), ("missing node", cn.keys() - rn.keys()), ("ghost edge", re_ - ce), ("missing edge", ce - re_)):
    for x in sorted(s, key=str)[:6]: print("  ", name, x)
