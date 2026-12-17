"""Compile a small, reproducible skills index from Graphify JSON and manifests."""
import ast
import hashlib
import json
import os
import sys
from pathlib import Path

from .tools import REGISTRY

SKILLS = {
    "memory": (["ram", "памят", "озу", "server", "сервер"], ["get_server_status"]),
    "math": (["calcul", "compute", "счит", "вычи", "+", "*", "subtract"], ["calculator"]),
    "weather": (["погод", "weather", "температур", "temperature"], ["get_weather"]),
    "notes": (["note", "замет", "запиши"], ["save_note"]),
}
DEPS = {"get_server_status": ["calculator"]}
INDEX = Path("routing.json")


def version():
    sources = [Path(__file__), Path(__file__).with_name("tools.py")]
    return hashlib.sha256(b"".join(p.read_bytes() for p in sources)).hexdigest()


def compile_graph(data):
    nodes = {}
    for node in data["nodes"]:
        label = str(node.get("label", node.get("name", ""))).split("(")[0].split(".")[-1]
        if label in REGISTRY and str(node.get("source_file", "")).endswith("tools.py"):
            nodes[node["id"]] = label
    if not set(REGISTRY).difference({"save_note"}).issubset(nodes.values()):
        raise ValueError("Graphify export lacks required tool symbols")
    # Explicit skill links complete the AST, which cannot infer task order.
    edges = {(a, b) for a, targets in DEPS.items() for b in targets}
    for edge in data.get("links", data.get("edges", [])):
        a, b = nodes.get(edge["source"]), nodes.get(edge["target"])
        if a and b and b in DEPS.get(a, []):
            edges.add((a, b))
    return {"version": version(), "tools": sorted(set(nodes.values()) | {"save_note"}),
            "edges": sorted(edges)}


def route(text):
    try:
        data = json.loads(INDEX.read_text())
        if data["version"] != version() or data["tools"] != sorted(REGISTRY):
            raise ValueError()
        deps = {}
        for a, b in data["edges"]:
            if b not in DEPS.get(a, []):
                raise ValueError()
            deps.setdefault(a, set()).add(b)
        if deps != {k: set(v) for k, v in DEPS.items()}:
            raise ValueError()
        selected = {name for words, names in SKILLS.values()
                    if any(word in text.casefold() for word in words) for name in names}
        for name in list(selected):
            selected.update(deps.get(name, []))
        if selected:
            return sorted(selected), "graph"
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return sorted(REGISTRY)[:8], "registry"


def build(path=None):
    if path:
        payload = compile_graph(json.loads(Path(path).read_text()))
        payload["source"] = "graphify"
    else:
        tree = ast.parse(Path(__file__).with_name("tools.py").read_text())
        payload = compile_graph({"nodes": [
            {"id": f.name, "label": f.name, "source_file": "ofa/tools.py"}
            for f in tree.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))]})
        payload["source"] = "python-ast"
    tmp = INDEX.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload))
    os.replace(tmp, INDEX)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) == 2 else None)
