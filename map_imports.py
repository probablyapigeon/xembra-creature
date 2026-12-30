"""Generate the local import graph without executing imports."""
import ast
from pathlib import Path

base = Path(__file__).resolve().parent
paths = [*base.glob("xembra_*.py"), *(base/"xembra_original").glob("*.py")]
modules = {p.relative_to(base).with_suffix("").as_posix().replace("/","."):p
           for p in paths if p.stem!="__init__"}
edges = {}
for name,path in modules.items():
    targets=set()
    for n in ast.walk(ast.parse(path.read_text("utf-8-sig"))):
        if isinstance(n,ast.Import):
            targets.update(a.name for a in n.names)
        elif isinstance(n,ast.ImportFrom):
            prefix=("xembra_original." if n.level else "")+(n.module or "")
            targets.add(prefix)
            targets.update(prefix+"."+a.name for a in n.names)
    edges[name]=targets & modules.keys()

seen=set()
pending=["xembra_creature"]
while pending:
    current=pending.pop()
    if current not in seen:
        seen.add(current)
        pending.extend(edges[current])
if missing:=modules.keys()-seen:
    raise SystemExit(f"Unreachable implementation files: {sorted(missing)}")

lines=["# Implementation imports","",
       f"All {len(seen)} implementation files are reachable from the terminal by static imports. "
       "Some are optional paths. An import does not demonstrate activity on every turn.",
       "", "Run python map_imports.py to regenerate. Setup, tests, package markers and archives are excluded.","",
       "```mermaid","flowchart LR"]
for name in sorted(seen):
    for target in sorted(edges[name]):
        lines.append("    "+name.split(".")[-1]+" --> "+target.split(".")[-1])
lines.append("```")
(base/"IMPORTS.md").write_text("\n".join(lines)+"\n","utf8")
print(len(seen),"reachable modules")
