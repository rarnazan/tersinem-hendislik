#!/usr/bin/env python3
"""dependency_graph.json bütünlük kontrolü: kırık referans, yetim düğüm, döngü.
--affected ID: bir bileşen değişirse güncellenmesi gereken alt bileşenleri listeler (O-8)."""
import argparse, glob, json, os
from collections import defaultdict
from _common import ROOT

ap = argparse.ArgumentParser()
ap.add_argument("--affected", help="bileşen ID")
a = ap.parse_args()

g = json.load(open(os.path.join(ROOT, "intelligence/dependency_graph.json")))
known = set()
for f in glob.glob(os.path.join(ROOT, "dna/*.json")):
    known |= {c["id"] for c in json.load(open(f)).get("components", [])}
nodes = set(g.get("nodes", [])) | known
adj = defaultdict(list)
broken, used = [], set()
for e in g.get("edges", []):
    for k in ("source", "target"):
        if e[k] not in nodes: broken.append(f"{e[k]} ({k})")
        used.add(e[k])
    adj[e["source"]].append(e["target"])
orphans = sorted(nodes - used)

color, cycles = {}, []
def dfs(u, stack):
    color[u] = 1; stack.append(u)
    for v in adj[u]:
        if color.get(v) == 1: cycles.append(stack[stack.index(v):] + [v])
        elif not color.get(v): dfs(v, stack)
    stack.pop(); color[u] = 2
for n in list(adj):
    if not color.get(n): dfs(n, [])

print(f"düğüm: {len(nodes)}  kenar: {len(g.get('edges', []))}")
print(f"kırık referans: {broken or 'yok'}")
print(f"yetim düğüm ({len(orphans)}): {orphans[:30]}")
print(f"döngü: {cycles or 'yok'}")
if a.affected:
    seen, todo = set(), [a.affected]
    while todo:
        for v in adj[todo.pop()]:
            if v not in seen: seen.add(v); todo.append(v)
    print(f"\n{a.affected} değişirse etkilenen ({len(seen)}): {sorted(seen)}")
