#!/usr/bin/env python3
"""
gradient - visualize code density across projects

where is the code concentrated?
light areas have little
dark areas have much
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"

# ASCII density characters (light to heavy)
DENSITY_CHARS = " ░▒▓█"

# ANSI color codes
COLORS = {
    "reset": "\033[0m",
    "red": "\033[91m",
    "green": "\033[92m",
    "yellow": "\033[93m",
    "blue": "\033[94m",
    "magenta": "\033[95m",
    "cyan": "\033[96m",
    "white": "\033[97m",
    "bg_red": "\033[41m",
    "bg_green": "\033[42m",
    "bg_yellow": "\033[43m",
    "bg_blue": "\033[44m",
}

# heat colors (cool to hot)
HEAT_COLORS = [
    "\033[94m",  # blue (cold)
    "\033[96m",  # cyan
    "\033[92m",  # green
    "\033[93m",  # yellow
    "\033[91m",  # red (hot)
]

USE_COLOR = False


def colorize(text: str, color: str) -> str:
    """apply color to text if colors enabled"""
    if not USE_COLOR:
        return text
    return f"{COLORS.get(color, '')}{text}{COLORS['reset']}"


def heat_color(ratio: float, text: str) -> str:
    """apply heat color based on ratio (0-1)"""
    if not USE_COLOR:
        return text
    idx = min(int(ratio * len(HEAT_COLORS)), len(HEAT_COLORS) - 1)
    return f"{HEAT_COLORS[idx]}{text}{COLORS['reset']}"


def count_file_metrics(filepath: Path) -> dict:
    """count various metrics for a file"""
    try:
        content = filepath.read_text()
        lines = content.split('\n')
        non_blank = [l for l in lines if l.strip()]
        functions = re.findall(r'^def \w+\(', content, re.MULTILINE)
        classes = re.findall(r'^class \w+', content, re.MULTILINE)
        imports = re.findall(r'^(?:import|from) ', content, re.MULTILINE)

        return {
            "lines": len(lines),
            "non_blank": len(non_blank),
            "functions": len(functions),
            "classes": len(classes),
            "imports": len(imports),
            "chars": len(content),
        }
    except:
        return {"lines": 0, "non_blank": 0, "functions": 0, "classes": 0, "imports": 0, "chars": 0}


def collect_project_metrics() -> dict:
    """collect metrics for all projects"""
    metrics = {}

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        project_name = project_dir.name
        metrics[project_name] = {
            "files": {},
            "totals": {"lines": 0, "non_blank": 0, "functions": 0, "classes": 0, "imports": 0, "chars": 0},
        }

        for py_file in project_dir.glob("*.py"):
            file_metrics = count_file_metrics(py_file)
            metrics[project_name]["files"][py_file.name] = file_metrics

            for key in metrics[project_name]["totals"]:
                metrics[project_name]["totals"][key] += file_metrics[key]

    return metrics


def density_char(value: float, max_value: float) -> str:
    """convert a value to a density character"""
    if max_value == 0:
        return DENSITY_CHARS[0]

    ratio = value / max_value
    index = int(ratio * (len(DENSITY_CHARS) - 1))
    index = min(index, len(DENSITY_CHARS) - 1)
    return DENSITY_CHARS[index]


def print_gradient():
    """print the density gradient visualization"""
    metrics = collect_project_metrics()

    print("=" * 60)
    print(" CODE DENSITY GRADIENT")
    print(" where the code concentrates")
    print("=" * 60)
    print()

    # find max values for scaling
    max_lines = max((m["totals"]["lines"] for m in metrics.values()), default=1)
    max_funcs = max((m["totals"]["functions"] for m in metrics.values()), default=1)
    max_files = max((len(m["files"]) for m in metrics.values()), default=1)

    # header
    print("  PROJECT       LINES  FUNCS  FILES  DENSITY")
    print("  " + "-" * 45)

    for project, data in sorted(metrics.items(), key=lambda x: -x[1]["totals"]["lines"]):
        totals = data["totals"]
        file_count = len(data["files"])

        # create density bar
        line_density = density_char(totals["lines"], max_lines)
        func_density = density_char(totals["functions"], max_funcs)
        file_density = density_char(file_count, max_files)

        bar = line_density * 5 + func_density * 3 + file_density * 2

        # colorize based on intensity
        ratio = totals["lines"] / max_lines if max_lines > 0 else 0
        colored_bar = heat_color(ratio, bar)

        print(f"  {project:12} {totals['lines']:5} {totals['functions']:5} {file_count:5}  [{colored_bar}]")

    print()
    print("  " + "-" * 45)
    print(f"  density: {DENSITY_CHARS} (light to heavy)")
    print()


def print_file_gradient(project: str = None):
    """print file-level gradient for a project"""
    metrics = collect_project_metrics()

    if project and project not in metrics:
        print(f"project not found: {project}")
        return

    projects = [project] if project else sorted(metrics.keys())

    print("=" * 60)
    print(" FILE-LEVEL DENSITY")
    print("=" * 60)
    print()

    for proj in projects:
        data = metrics[proj]
        files = data["files"]

        if not files:
            continue

        max_lines = max((f["lines"] for f in files.values()), default=1)

        print(f"[{proj}]")

        for fname, fdata in sorted(files.items(), key=lambda x: -x[1]["lines"]):
            bar_width = int((fdata["lines"] / max_lines) * 20)
            bar = "█" * bar_width + "░" * (20 - bar_width)
            print(f"  {fname:20} {fdata['lines']:4} lines [{bar}]")

        print()


def print_heatmap():
    """print a heatmap of code distribution"""
    metrics = collect_project_metrics()

    print("=" * 60)
    print(" CODE HEATMAP")
    print("=" * 60)
    print()

    # create grid representation
    projects = sorted(metrics.keys())

    # find max values
    all_files = []
    for proj, data in metrics.items():
        for fname, fdata in data["files"].items():
            all_files.append((proj, fname, fdata["lines"]))

    if not all_files:
        print("no files found")
        return

    max_lines = max(f[2] for f in all_files)

    # sort by lines descending
    all_files.sort(key=lambda x: -x[2])

    # show top files
    print("  LARGEST FILES:")
    for proj, fname, lines in all_files[:10]:
        intensity = int((lines / max_lines) * 4)
        heat = DENSITY_CHARS[intensity + 1] * 3
        print(f"  {heat} {proj}/{fname} ({lines} lines)")

    print()

    # total distribution
    total_lines = sum(f[2] for f in all_files)
    print("  DISTRIBUTION BY PROJECT:")

    for proj in projects:
        proj_lines = metrics[proj]["totals"]["lines"]
        pct = (proj_lines / total_lines * 100) if total_lines > 0 else 0
        bar_width = int(pct / 5)  # scale to ~20 chars max
        bar = "█" * bar_width
        print(f"  {proj:12} {pct:5.1f}% {bar}")


def main():
    global USE_COLOR

    # check for --color flag anywhere in args
    if "--color" in sys.argv:
        USE_COLOR = True
        sys.argv.remove("--color")

    if len(sys.argv) < 2:
        print_gradient()
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("gradient - visualize code density across projects")
        print()
        print("usage:")
        print("  gradient.py            # project gradient")
        print("  gradient.py --color    # with ANSI colors")
        print("  gradient.py --files    # file-level gradient")
        print("  gradient.py --files <project>  # specific project")
        print("  gradient.py --heatmap  # heatmap view")
        print("  gradient.py --json     # JSON output")
        return

    elif cmd == "--files":
        project = sys.argv[2] if len(sys.argv) > 2 else None
        print_file_gradient(project)

    elif cmd == "--heatmap":
        print_heatmap()

    elif cmd == "--json":
        metrics = collect_project_metrics()
        output = {
            "timestamp": datetime.now().isoformat(),
            "projects": metrics,
        }
        print(json.dumps(output, indent=2))

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
