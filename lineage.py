#!/usr/bin/env python3
"""
lineage - trace function call relationships

who calls whom?
ancestry of invocations
the family tree of code
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"


def find_function_calls(content: str, defined_functions: set) -> dict:
    """find which functions call which other functions"""
    calls = {}
    current_func = None

    lines = content.split('\n')
    for line in lines:
        # check for function definition
        match = re.match(r'^def (\w+)\(', line)
        if match:
            current_func = match.group(1)
            calls[current_func] = set()
            continue

        # if we're inside a function, look for calls
        if current_func and line.startswith('    '):
            for func in defined_functions:
                # look for function call pattern
                if re.search(rf'\b{func}\s*\(', line):
                    if func != current_func:  # don't count self-recursion as a call
                        calls[current_func].add(func)

    # convert sets to lists
    return {k: list(v) for k, v in calls.items()}


def analyze_file(filepath: Path) -> dict:
    """analyze function relationships in a file"""
    try:
        content = filepath.read_text()

        # find all defined functions
        defined = set(re.findall(r'^def (\w+)\(', content, re.MULTILINE))

        # find calls
        calls = find_function_calls(content, defined)

        return {
            "file": filepath.name,
            "functions": list(defined),
            "calls": calls,
        }
    except:
        return {"file": filepath.name, "functions": [], "calls": {}}


def build_lineage() -> dict:
    """build lineage for all projects"""
    lineage = {
        "projects": {},
        "global_calls": {},  # cross-file relationships
    }

    all_functions = {}  # func_name -> list of files

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        project = project_dir.name
        lineage["projects"][project] = {"files": {}}

        for py_file in project_dir.glob("*.py"):
            analysis = analyze_file(py_file)
            lineage["projects"][project]["files"][py_file.name] = analysis

            # track all functions globally
            for func in analysis["functions"]:
                if func not in all_functions:
                    all_functions[func] = []
                all_functions[func].append(f"{project}/{py_file.name}")

    lineage["all_functions"] = all_functions
    return lineage


def print_lineage(project: str = None):
    """print lineage visualization"""
    lineage = build_lineage()

    print("=" * 60)
    print(" FUNCTION LINEAGE")
    print(" who calls whom")
    print("=" * 60)
    print()

    projects = [project] if project else sorted(lineage["projects"].keys())

    for proj in projects:
        if proj not in lineage["projects"]:
            print(f"project not found: {proj}")
            continue

        proj_data = lineage["projects"][proj]
        print(f"[{proj}]")

        for filename, file_data in sorted(proj_data["files"].items()):
            calls = file_data.get("calls", {})
            if not calls:
                continue

            print(f"  {filename}:")
            for caller, callees in sorted(calls.items()):
                if callees:
                    callee_str = ", ".join(callees[:3])
                    if len(callees) > 3:
                        callee_str += f" +{len(callees) - 3}"
                    print(f"    {caller} -> {callee_str}")

        print()


def print_tree(func_name: str):
    """print call tree for a specific function"""
    lineage = build_lineage()

    print("=" * 60)
    print(f" CALL TREE: {func_name}")
    print("=" * 60)
    print()

    # find all occurrences
    all_funcs = lineage.get("all_functions", {})
    if func_name not in all_funcs:
        print(f"  function not found: {func_name}")
        return

    files = all_funcs[func_name]
    print(f"  defined in: {', '.join(files)}")
    print()

    # find callers and callees
    callers = []
    callees = []

    for proj, proj_data in lineage["projects"].items():
        for filename, file_data in proj_data["files"].items():
            calls = file_data.get("calls", {})

            # check if this function calls others
            if func_name in calls:
                for callee in calls[func_name]:
                    callees.append(f"{proj}/{filename}:{callee}")

            # check if others call this function
            for caller, call_list in calls.items():
                if func_name in call_list:
                    callers.append(f"{proj}/{filename}:{caller}")

    if callers:
        print("  called by:")
        for c in callers[:10]:
            print(f"    <- {c}")

    if callees:
        print("  calls:")
        for c in callees[:10]:
            print(f"    -> {c}")

    if not callers and not callees:
        print("  no call relationships found")


def print_stats():
    """print lineage statistics"""
    lineage = build_lineage()

    print("=" * 60)
    print(" LINEAGE STATISTICS")
    print("=" * 60)
    print()

    total_funcs = 0
    total_calls = 0

    for proj, proj_data in lineage["projects"].items():
        proj_funcs = 0
        proj_calls = 0

        for filename, file_data in proj_data["files"].items():
            proj_funcs += len(file_data.get("functions", []))
            for caller, callees in file_data.get("calls", {}).items():
                proj_calls += len(callees)

        total_funcs += proj_funcs
        total_calls += proj_calls

        if proj_funcs > 0:
            print(f"  {proj}: {proj_funcs} functions, {proj_calls} internal calls")

    print()
    print(f"  total: {total_funcs} functions, {total_calls} internal calls")


def main():
    if len(sys.argv) < 2:
        print_lineage()
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("lineage - trace function call relationships")
        print()
        print("usage:")
        print("  lineage.py              # all lineage")
        print("  lineage.py <project>    # specific project")
        print("  lineage.py --tree <func> # call tree for function")
        print("  lineage.py --stats      # statistics")
        print("  lineage.py --json       # JSON output")
        return

    elif cmd == "--tree":
        if len(sys.argv) < 3:
            print("need function name")
            return
        print_tree(sys.argv[2])

    elif cmd == "--stats":
        print_stats()

    elif cmd == "--json":
        lineage = build_lineage()
        output = {
            "timestamp": datetime.now().isoformat(),
            "lineage": lineage,
        }
        print(json.dumps(output, indent=2))

    elif cmd in [d.name for d in WORKSPACE.iterdir() if d.is_dir()]:
        print_lineage(cmd)

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
