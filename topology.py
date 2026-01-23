#!/usr/bin/env python3
"""
topology - 3D-like visualization of project connections

depth and dimension
near and far
the shape of code space
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"

# color support
USE_COLOR = False
COLORS = {
    "reset": "\033[0m",
    "red": "\033[91m",
    "green": "\033[92m",
    "yellow": "\033[93m",
    "blue": "\033[94m",
    "magenta": "\033[95m",
    "cyan": "\033[96m",
    "white": "\033[97m",
    "bold": "\033[1m",
}

# project colors (cycle through)
PROJECT_COLORS = ["red", "green", "yellow", "blue", "magenta", "cyan"]


def colorize(text: str, color: str) -> str:
    """colorize text if colors enabled"""
    if not USE_COLOR:
        return text
    return f"{COLORS.get(color, '')}{text}{COLORS['reset']}"


def analyze_project(project_path: Path) -> dict:
    """analyze a project for connections"""
    data = {
        "name": project_path.name,
        "files": 0,
        "lines": 0,
        "connections": set(),
    }

    for py_file in project_path.glob("*.py"):
        data["files"] += 1

        try:
            content = py_file.read_text()
            data["lines"] += len(content.split('\n'))

            # find references to other workspace projects
            for other in WORKSPACE.iterdir():
                if other.is_dir() and not other.name.startswith("."):
                    if other.name != project_path.name:
                        if other.name in content:
                            data["connections"].add(other.name)
        except:
            pass

    data["connections"] = list(data["connections"])
    return data


def collect_topology() -> dict:
    """collect topology data"""
    topology = {
        "projects": {},
        "connections": [],
    }

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        data = analyze_project(project_dir)
        topology["projects"][data["name"]] = data

        # add connections
        for conn in data["connections"]:
            topology["connections"].append({
                "from": data["name"],
                "to": conn,
            })

    return topology


def print_3d_view(max_depth: int = None):
    """print a 3D-like ASCII visualization"""
    topology = collect_topology()
    projects = list(topology["projects"].keys())

    if not projects:
        print("no projects found")
        return

    print("=" * 60)
    print(" TOPOLOGY - 3D View")
    if max_depth:
        print(f" (depth limited to {max_depth})")
    print("=" * 60)
    print()

    # sort by lines (larger = closer)
    sorted_projects = sorted(
        topology["projects"].items(),
        key=lambda x: -x[1]["lines"]
    )

    # create layers based on size
    layers = []
    layer_size = max(1, len(sorted_projects) // 3)

    for i in range(0, len(sorted_projects), layer_size):
        layer = sorted_projects[i:i+layer_size]
        layers.append(layer)

    # limit depth if specified
    if max_depth and max_depth < len(layers):
        layers = layers[:max_depth]
        print(f"  (showing {max_depth} of {len(sorted_projects) // layer_size + 1} layers)")
        print()

    # draw layers (back to front)
    depth = 0
    for layer in reversed(layers):
        indent = "  " * depth
        size_char = [".", "o", "O", "@"]
        depth_idx = min(depth, 3)

        # connection lines
        if depth > 0:
            print(f"{indent}   {'   '.join(['|' for _ in layer])}")

        # project nodes
        nodes = []
        for name, data in layer:
            conn_count = len(data["connections"])
            node_char = size_char[min(conn_count, 3)]
            nodes.append(f"[{name[:5]:^5}]")

        print(f"{indent} {' --- '.join(nodes)}")

        # show connections at this layer
        conn_info = []
        for name, data in layer:
            if data["connections"]:
                conn_str = ",".join(c[:3] for c in data["connections"][:2])
                conn_info.append(f"  ^{conn_str}")
            else:
                conn_info.append("       ")

        print(f"{indent}{''.join(conn_info)}")
        print()

        depth += 1

    print("  (front)                               (back)")
    print()

    # legend
    print("LAYERS:")
    for i, layer in enumerate(layers):
        names = [n for n, _ in layer]
        print(f"  depth {i}: {', '.join(names)}")


def print_radial():
    """print a radial/circular view"""
    topology = collect_topology()
    projects = list(topology["projects"].values())

    print("=" * 60)
    print(" TOPOLOGY - Radial View")
    print("=" * 60)
    print()

    if not projects:
        print("no projects found")
        return

    # find center (most connected)
    center = max(projects, key=lambda x: len(x["connections"]))

    # draw radially
    center_name = center["name"]
    connections = center["connections"]

    # center
    print("              ┌───────────┐")
    print(f"              │{center_name:^11}│")
    print("              └─────┬─────┘")
    print("                    │")

    # first ring
    if connections:
        print("       ┌────────────┼────────────┐")
        for i, conn in enumerate(connections[:4]):
            spacing = "     " * (i + 1)
            print(f"       │{' ' * (i*4)}           │")
        print("       │                         │")

        conn_line = ""
        for conn in connections[:4]:
            conn_line += f"[{conn[:5]:^5}]  "
        print(f"  {conn_line}")

    # outer ring (unconnected)
    others = [p["name"] for p in projects if p["name"] != center_name and p["name"] not in connections]
    if others:
        print()
        print("  outer ring:")
        print(f"  {' '.join(f'({n[:4]})' for n in others[:5])}")

    print()


def print_matrix():
    """print connection matrix"""
    topology = collect_topology()
    projects = sorted(topology["projects"].keys())

    print("=" * 60)
    print(" TOPOLOGY - Connection Matrix")
    print("=" * 60)
    print()

    # assign colors to projects
    project_color_map = {}
    for i, p in enumerate(projects):
        project_color_map[p] = PROJECT_COLORS[i % len(PROJECT_COLORS)]

    # header
    print("        ", end="")
    for p in projects:
        color = project_color_map[p]
        print(f" {colorize(p[:4], color):4}", end="")
    print()

    print("        " + "─" * (5 * len(projects)))

    for p1 in projects:
        color1 = project_color_map[p1]
        print(f"{colorize(p1[:7], color1):7}│", end="")
        data = topology["projects"][p1]
        for p2 in projects:
            if p1 == p2:
                print(f"  {colorize('▪', color1)}  ", end="")
            elif p2 in data["connections"]:
                print(f"  {colorize('●', 'green')}  ", end="")
            else:
                print("  ·  ", end="")
        print()

    print()
    if USE_COLOR:
        print(f"legend: {colorize('▪', 'cyan')} = self, {colorize('●', 'green')} = connected, · = no connection")
    else:
        print("legend: ▪ = self, ● = connected, · = no connection")


def print_validate():
    """validate project dependencies and imports"""
    print("=" * 60)
    print(" DEPENDENCY VALIDATION")
    print(f" {datetime.now().isoformat(timespec='seconds')}")
    print("=" * 60)
    print()

    topology = collect_topology()
    issues = []
    warnings = []

    # check that all connection targets exist
    project_names = set(topology["projects"].keys())

    for conn in topology["connections"]:
        target = conn["to"]
        if target not in project_names:
            issues.append({
                "type": "missing_project",
                "from": conn["from"],
                "to": target,
                "message": f"'{conn['from']}' references non-existent project '{target}'",
            })

    # check each project's imports
    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        for py_file in project_dir.glob("*.py"):
            try:
                content = py_file.read_text()
                lines = content.split('\n')

                for i, line in enumerate(lines, 1):
                    # check for broken imports
                    if line.strip().startswith("from ") and "import" in line:
                        # local imports
                        if "." in line and "from ." in line:
                            continue  # relative imports are tricky

                    # check for file references
                    if '".py"' in line or "'.py'" in line:
                        # likely referencing a file
                        match = re.search(r'["\']([^"\']+\.py)["\']', line)
                        if match:
                            ref_file = match.group(1)
                            # check if it's in the same directory
                            ref_path = project_dir / ref_file
                            if not ref_path.exists():
                                warnings.append({
                                    "type": "file_reference",
                                    "file": f"{project_dir.name}/{py_file.name}:{i}",
                                    "message": f"references '{ref_file}' (may not exist)",
                                })

            except Exception as e:
                issues.append({
                    "type": "read_error",
                    "file": f"{project_dir.name}/{py_file.name}",
                    "message": str(e),
                })

    # check for circular dependencies
    connections = {}
    for conn in topology["connections"]:
        if conn["from"] not in connections:
            connections[conn["from"]] = set()
        connections[conn["from"]].add(conn["to"])

    # simple cycle detection (A->B and B->A)
    for proj, deps in connections.items():
        for dep in deps:
            if dep in connections and proj in connections.get(dep, set()):
                warnings.append({
                    "type": "circular",
                    "projects": f"{proj} <-> {dep}",
                    "message": f"circular dependency between '{proj}' and '{dep}'",
                })

    # report results
    if not issues and not warnings:
        print("  ✓ all dependencies valid")
        print()
        print(f"  projects checked: {len(project_names)}")
        print(f"  connections verified: {len(topology['connections'])}")
    else:
        if issues:
            print("  ISSUES:")
            for issue in issues:
                print(f"    ✗ {issue['message']}")
            print()

        if warnings:
            print("  WARNINGS:")
            for warn in warnings[:10]:
                print(f"    ~ {warn['message']}")
            if len(warnings) > 10:
                print(f"    ... and {len(warnings) - 10} more")
            print()

        print(f"  summary: {len(issues)} issues, {len(warnings)} warnings")


def main():
    global USE_COLOR

    # check for color flag first
    if "--color" in sys.argv:
        USE_COLOR = True
        sys.argv.remove("--color")

    # check for depth flag
    max_depth = None
    if "--depth" in sys.argv:
        idx = sys.argv.index("--depth")
        if idx + 1 < len(sys.argv):
            try:
                max_depth = int(sys.argv[idx + 1])
                sys.argv.pop(idx + 1)
            except:
                pass
        sys.argv.remove("--depth")

    if len(sys.argv) < 2:
        print_3d_view(max_depth)
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("topology - 3D-like visualization of project connections")
        print()
        print("usage:")
        print("  topology.py          # 3D layered view")
        print("  topology.py --depth N # limit to N layers")
        print("  topology.py --radial # radial/circular view")
        print("  topology.py --matrix # connection matrix")
        print("  topology.py --validate # check dependencies")
        print("  topology.py --color  # enable colors (combine with above)")
        print("  topology.py --json   # JSON output")
        return

    elif cmd == "--radial":
        print_radial()

    elif cmd == "--matrix":
        print_matrix()

    elif cmd == "--validate":
        print_validate()

    elif cmd == "--json":
        topology = collect_topology()
        output = {
            "timestamp": datetime.now().isoformat(),
            "topology": topology,
        }
        print(json.dumps(output, indent=2))

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
