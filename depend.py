#!/usr/bin/env python3
"""
depend - show dependency tree between programs

what relies on what?
chains of imports
the structure beneath
"""

import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"


def find_imports(filepath: Path) -> dict:
    """find all imports in a file"""
    result = {
        "stdlib": [],
        "external": [],
        "local": [],
        "workspace": [],
    }

    stdlib_modules = {
        'ast', 'base64', 'collections', 'datetime', 'hashlib', 'io', 'json',
        'os', 'pathlib', 'random', 're', 'subprocess', 'sys', 'tarfile',
        'threading', 'time', 'typing', 'queue',
    }

    try:
        content = filepath.read_text()

        # find import statements
        for line in content.split('\n'):
            line = line.strip()

            # import X or import X as Y
            match = re.match(r'^import (\w+)', line)
            if match:
                module = match.group(1)
                if module in stdlib_modules:
                    result["stdlib"].append(module)
                else:
                    result["external"].append(module)

            # from X import Y
            match = re.match(r'^from (\w+)', line)
            if match:
                module = match.group(1)
                if module in stdlib_modules:
                    result["stdlib"].append(module)
                elif module in [d.name for d in WORKSPACE.iterdir() if d.is_dir()]:
                    result["workspace"].append(module)
                else:
                    result["external"].append(module)

        # look for workspace path references
        pattern = r'workspace[/\\](\w+)'
        for match in re.finditer(pattern, content):
            proj = match.group(1)
            if proj not in result["workspace"]:
                result["workspace"].append(proj)

    except:
        pass

    return result


def build_dependency_graph() -> dict:
    """build complete dependency graph"""
    graph = {
        "nodes": {},  # program -> imports
        "edges": [],  # (from, to) dependencies
        "reverse": defaultdict(list),  # what depends on X
    }

    # collect all programs
    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        for py_file in project_dir.glob("*.py"):
            node_name = f"{project_dir.name}/{py_file.name}"
            imports = find_imports(py_file)

            graph["nodes"][node_name] = imports

            # add edges for workspace dependencies
            for dep_project in imports["workspace"]:
                edge = (node_name, dep_project)
                graph["edges"].append(edge)
                graph["reverse"][dep_project].append(node_name)

    return graph


def print_dependency_tree():
    """print dependency tree"""
    graph = build_dependency_graph()

    print("=" * 60)
    print(" DEPENDENCY TREE")
    print(" what relies on what")
    print("=" * 60)
    print()

    # group by project
    by_project = defaultdict(list)
    for node in graph["nodes"]:
        project = node.split("/")[0]
        by_project[project].append(node)

    for project in sorted(by_project.keys()):
        print(f"[{project}]")

        for node in sorted(by_project[project]):
            imports = graph["nodes"][node]
            fname = node.split("/")[1]

            # show workspace deps
            ws_deps = imports["workspace"]
            if ws_deps:
                print(f"  {fname} -> {', '.join(ws_deps)}")
            else:
                ext_count = len(imports["external"])
                if ext_count > 0:
                    print(f"  {fname} (uses {ext_count} external)")
                else:
                    print(f"  {fname}")

        print()


def print_reverse_deps():
    """print what depends on each project"""
    graph = build_dependency_graph()

    print("=" * 60)
    print(" REVERSE DEPENDENCIES")
    print(" what depends on each project")
    print("=" * 60)
    print()

    for project in sorted(graph["reverse"].keys()):
        dependents = graph["reverse"][project]
        print(f"[{project}] <- {len(dependents)} dependents")

        for dep in sorted(dependents)[:5]:
            print(f"  {dep}")
        if len(dependents) > 5:
            print(f"  ... and {len(dependents) - 5} more")
        print()


def print_import_stats():
    """print import statistics"""
    graph = build_dependency_graph()

    print("=" * 60)
    print(" IMPORT STATISTICS")
    print("=" * 60)
    print()

    total_stdlib = 0
    total_external = 0
    total_workspace = 0

    all_stdlib = set()
    all_external = set()

    for node, imports in graph["nodes"].items():
        total_stdlib += len(imports["stdlib"])
        total_external += len(imports["external"])
        total_workspace += len(imports["workspace"])

        all_stdlib.update(imports["stdlib"])
        all_external.update(imports["external"])

    print(f"  total files: {len(graph['nodes'])}")
    print(f"  total imports: {total_stdlib + total_external + total_workspace}")
    print()
    print(f"  stdlib imports: {total_stdlib} ({len(all_stdlib)} unique)")
    print(f"  external imports: {total_external} ({len(all_external)} unique)")
    print(f"  workspace imports: {total_workspace}")
    print()

    # most used stdlib
    stdlib_counts = defaultdict(int)
    for node, imports in graph["nodes"].items():
        for mod in imports["stdlib"]:
            stdlib_counts[mod] += 1

    print("  most used stdlib:")
    for mod, count in sorted(stdlib_counts.items(), key=lambda x: -x[1])[:5]:
        print(f"    {mod}: {count}")


def print_ascii_tree():
    """print ASCII dependency tree"""
    graph = build_dependency_graph()

    print("=" * 60)
    print(" ASCII DEPENDENCY TREE")
    print("=" * 60)
    print()

    # projects as roots
    projects = set(n.split("/")[0] for n in graph["nodes"])

    for project in sorted(projects):
        print(f"[{project}]")

        # files in this project
        files = [n for n in graph["nodes"] if n.startswith(project + "/")]

        for i, node in enumerate(sorted(files)):
            fname = node.split("/")[1]
            is_last = i == len(files) - 1
            prefix = "  " + ("└── " if is_last else "├── ")

            imports = graph["nodes"][node]
            ws_deps = imports["workspace"]

            if ws_deps:
                print(f"{prefix}{fname}")
                for j, dep in enumerate(ws_deps):
                    is_dep_last = j == len(ws_deps) - 1
                    dep_prefix = "  " + ("    " if is_last else "│   ")
                    dep_prefix += "└── " if is_dep_last else "├── "
                    print(f"{dep_prefix}-> {dep}")
            else:
                print(f"{prefix}{fname}")

        print()


def print_graph_visual():
    """print ASCII network graph showing connections"""
    graph = build_dependency_graph()

    print("=" * 60)
    print(" DEPENDENCY GRAPH")
    print(" arrows show import direction (from -> to)")
    print("=" * 60)
    print()

    # collect all cross-project dependencies
    cross_deps = []
    for node, info in graph["nodes"].items():
        from_proj = node.split("/")[0]
        from_file = node.split("/")[1].replace(".py", "")

        for dep in info.get("workspace", []):
            to_proj = dep.split("/")[0]
            to_file = dep.split("/")[1].replace(".py", "") if "/" in dep else dep

            if from_proj != to_proj:
                cross_deps.append({
                    "from": f"{from_proj}/{from_file}",
                    "to": dep,
                    "from_proj": from_proj,
                    "to_proj": to_proj,
                })

    if not cross_deps:
        print("  no cross-project dependencies found")
        print("  projects are isolated")
        return

    # group by source project
    by_source = {}
    for dep in cross_deps:
        src = dep["from_proj"]
        if src not in by_source:
            by_source[src] = []
        by_source[src].append(dep)

    # print connections
    print("CROSS-PROJECT CONNECTIONS:")
    print()

    for src_proj in sorted(by_source.keys()):
        deps = by_source[src_proj]
        targets = {}
        for d in deps:
            tgt = d["to_proj"]
            if tgt not in targets:
                targets[tgt] = 0
            targets[tgt] += 1

        # draw source box
        print(f"  ┌─{'─' * len(src_proj)}─┐")
        print(f"  │ {src_proj} │")
        print(f"  └─{'─' * len(src_proj)}─┘")

        # draw arrows to targets
        for tgt, count in sorted(targets.items()):
            arrow = "──" + "─" * min(count, 10) + "► "
            print(f"       {arrow}{tgt} ({count})")
        print()

    # summary
    unique_edges = set((d["from"], d["to"]) for d in cross_deps)
    unique_projects = set(d["from_proj"] for d in cross_deps) | set(d["to_proj"] for d in cross_deps)

    print("-" * 60)
    print(f"  {len(unique_edges)} unique cross-project imports")
    print(f"  {len(unique_projects)} projects connected")


def main():
    if len(sys.argv) < 2:
        print_dependency_tree()
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("depend - show dependency tree between programs")
        print()
        print("usage:")
        print("  depend.py           # dependency tree")
        print("  depend.py --reverse # reverse dependencies")
        print("  depend.py --stats   # import statistics")
        print("  depend.py --ascii   # ASCII tree")
        print("  depend.py --graph   # ASCII network graph")
        print("  depend.py --json    # JSON output")
        return

    elif cmd == "--reverse":
        print_reverse_deps()

    elif cmd == "--stats":
        print_import_stats()

    elif cmd == "--ascii":
        print_ascii_tree()

    elif cmd == "--graph":
        print_graph_visual()

    elif cmd == "--json":
        graph = build_dependency_graph()
        # convert defaultdict to dict
        graph["reverse"] = dict(graph["reverse"])
        output = {
            "timestamp": datetime.now().isoformat(),
            "graph": graph,
        }
        print(json.dumps(output, indent=2))

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
