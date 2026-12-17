#!/usr/bin/env python3
"""JSON çıktılarını şemalara göre doğrular.
Argümansız: dna/*.json, intelligence/dependency_graph.json, validation/deviations.json
Ek mantıksal kontroller: inference.based_on referansları, bileşen ID tekilliği.
"""
import glob, json, os, sys
from _common import ROOT

try:
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource
except ImportError:
    sys.exit("HATA: pip install -r requirements.txt (jsonschema gerekli)")

S = os.path.join(ROOT, "schemas")
schemas = {n: json.load(open(os.path.join(S, n))) for n in os.listdir(S) if n.endswith(".json")}
registry = Registry().with_resources([(n, Resource.from_contents(s)) for n, s in schemas.items()])


def validator(name):
    return Draft202012Validator(schemas[name], registry=registry)


def schema_for(path):
    p = path.replace(os.sep, "/")
    if "/dna/" in p or p.startswith("dna/"): return "dna.schema.json"
    if p.endswith("dependency_graph.json"): return "dependency.schema.json"
    if p.endswith("deviations.json"): return "deviation.schema.json"
    return None


targets = sys.argv[1:] or (sorted(glob.glob(os.path.join(ROOT, "dna/*.json"))) +
                           [os.path.join(ROOT, "intelligence/dependency_graph.json"),
                            os.path.join(ROOT, "validation/deviations.json")])
errors, all_ids = 0, {}
for t in targets:
    path = t if os.path.isabs(t) else os.path.join(ROOT, t)
    rel = os.path.relpath(path, ROOT)
    try:
        data = json.load(open(path, encoding="utf-8"))
    except Exception as e:
        print(f"✗ {rel}: JSON okunamadı: {e}"); errors += 1; continue
    sch = schema_for(rel)
    errs = sorted(validator(sch).iter_errors(data), key=lambda e: list(e.path)) if sch else []
    # mantıksal kontroller
    if sch == "dna.schema.json":
        obs_ids = {o.get("id") for o in data.get("observations", [])}
        inf_ids = {i.get("id") for i in data.get("inferences", [])}
        for inf in data.get("inferences", []):
            for b in inf.get("based_on", []):
                if b not in obs_ids | inf_ids and "-" not in b:
                    errs.append(type("E", (), {"path": ["inferences", inf.get("id")], "message": f"based_on bilinmeyen ID: {b}"})())
        for c in data.get("components", []):
            cid = c.get("id")
            if cid in all_ids:
                errs.append(type("E", (), {"path": ["components", cid], "message": f"ID tekrarı ({all_ids[cid]})"})())
            all_ids[cid] = rel
    if errs:
        errors += len(errs)
        print(f"✗ {rel}")
        for e in errs[:25]:
            print(f"    {'/'.join(map(str, e.path)) or '<kök>'}: {e.message}")
    else:
        print(f"✓ {rel}" + (f"  [{data.get('status')}]" if isinstance(data, dict) and "status" in data else ""))
print(f"\n{len(targets)} dosya, {errors} hata")
sys.exit(1 if errors else 0)
