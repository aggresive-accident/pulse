#!/usr/bin/env python3
"""
compare - compare two project directories

what is the same?
what is different?
similarity and contrast
"""

import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"


def hash_content(content: str) -> str:
    """hash file content"""
    return hashlib.md5(content.encode()).hexdigest()[:8]


def analyze_project(project_path: Path) -> dict:
    """analyze a project directory"""
    analysis = {
        "name": project_path.name,
        "files": {},
        "stats": {
            "files": 0,
            "lines": 0,
            "functions": [],
            "imports": set(),
        },
    }

    for py_file in project_path.glob("*.py"):
        try:
            content = py_file.read_text()
            lines = content.split('\n')

            # extract functions
            functions = re.findall(r'^def (\w+)\(', content, re.MULTILINE)

            # extract imports
            imports = []
            for line in lines:
                line = line.strip()
                if line.startswith('import '):
                    imports.append(line.split()[1].split('.')[0])
                elif line.startswith('from '):
                    parts = line.split()
                    if len(parts) >= 2:
                        imports.append(parts[1].split('.')[0])

            analysis["files"][py_file.name] = {
                "lines": len(lines),
                "hash": hash_content(content),
                "functions": functions,
                "imports": imports,
            }

            analysis["stats"]["files"] += 1
            analysis["stats"]["lines"] += len(lines)
            analysis["stats"]["functions"].extend(functions)
            analysis["stats"]["imports"].update(imports)

        except:
            pass

    analysis["stats"]["imports"] = list(analysis["stats"]["imports"])
    return analysis


def compare_projects(proj1: dict, proj2: dict) -> dict:
    """compare two analyzed projects"""
    comparison = {
        "project1": proj1["name"],
        "project2": proj2["name"],
        "files": {
            "only_in_1": [],
            "only_in_2": [],
            "in_both": [],
            "identical": [],
            "different": [],
        },
        "stats": {
            "lines_diff": proj2["stats"]["lines"] - proj1["stats"]["lines"],
            "files_diff": proj2["stats"]["files"] - proj1["stats"]["files"],
        },
        "shared": {
            "functions": [],
            "imports": [],
        },
    }

    files1 = set(proj1["files"].keys())
    files2 = set(proj2["files"].keys())

    comparison["files"]["only_in_1"] = list(files1 - files2)
    comparison["files"]["only_in_2"] = list(files2 - files1)
    comparison["files"]["in_both"] = list(files1 & files2)

    # compare common files
    for fname in comparison["files"]["in_both"]:
        f1 = proj1["files"][fname]
        f2 = proj2["files"][fname]

        if f1["hash"] == f2["hash"]:
            comparison["files"]["identical"].append(fname)
        else:
            comparison["files"]["different"].append({
                "file": fname,
                "lines_diff": f2["lines"] - f1["lines"],
            })

    # find shared functions and imports
    funcs1 = set(proj1["stats"]["functions"])
    funcs2 = set(proj2["stats"]["functions"])
    comparison["shared"]["functions"] = list(funcs1 & funcs2)

    imports1 = set(proj1["stats"]["imports"])
    imports2 = set(proj2["stats"]["imports"])
    comparison["shared"]["imports"] = list(imports1 & imports2)

    return comparison


def print_comparison(proj1_name: str, proj2_name: str):
    """print comparison between two projects"""
    proj1_path = WORKSPACE / proj1_name
    proj2_path = WORKSPACE / proj2_name

    if not proj1_path.exists():
        print(f"project not found: {proj1_name}")
        return

    if not proj2_path.exists():
        print(f"project not found: {proj2_name}")
        return

    proj1 = analyze_project(proj1_path)
    proj2 = analyze_project(proj2_path)
    comparison = compare_projects(proj1, proj2)

    print("=" * 60)
    print(f" COMPARISON: {proj1_name} vs {proj2_name}")
    print("=" * 60)
    print()

    # stats
    print("STATISTICS:")
    print(f"  {proj1_name}: {proj1['stats']['files']} files, {proj1['stats']['lines']} lines")
    print(f"  {proj2_name}: {proj2['stats']['files']} files, {proj2['stats']['lines']} lines")
    print(f"  difference: {comparison['stats']['lines_diff']:+} lines, {comparison['stats']['files_diff']:+} files")
    print()

    # files
    print("FILES:")
    if comparison["files"]["only_in_1"]:
        print(f"  only in {proj1_name}:")
        for f in comparison["files"]["only_in_1"][:5]:
            print(f"    - {f}")
        if len(comparison["files"]["only_in_1"]) > 5:
            print(f"    ... and {len(comparison['files']['only_in_1']) - 5} more")

    if comparison["files"]["only_in_2"]:
        print(f"  only in {proj2_name}:")
        for f in comparison["files"]["only_in_2"][:5]:
            print(f"    + {f}")
        if len(comparison["files"]["only_in_2"]) > 5:
            print(f"    ... and {len(comparison['files']['only_in_2']) - 5} more")

    if comparison["files"]["identical"]:
        print(f"  identical: {len(comparison['files']['identical'])} files")

    if comparison["files"]["different"]:
        print(f"  different: {len(comparison['files']['different'])} files")
        for diff in comparison["files"]["different"][:3]:
            print(f"    ~ {diff['file']} ({diff['lines_diff']:+} lines)")
    print()

    # shared
    print("SHARED:")
    shared_funcs = comparison["shared"]["functions"]
    if shared_funcs:
        print(f"  functions: {', '.join(shared_funcs[:5])}")
        if len(shared_funcs) > 5:
            print(f"    ... and {len(shared_funcs) - 5} more")

    shared_imports = comparison["shared"]["imports"]
    if shared_imports:
        print(f"  imports: {', '.join(shared_imports[:5])}")
    print()


def list_projects():
    """list available projects"""
    print("Available projects:")
    for d in sorted(WORKSPACE.iterdir()):
        if d.is_dir() and not d.name.startswith("."):
            py_files = list(d.glob("*.py"))
            if py_files:
                print(f"  {d.name} ({len(py_files)} files)")


def main():
    if len(sys.argv) < 2:
        list_projects()
        print()
        print("usage: compare.py <project1> <project2>")
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("compare - compare two project directories")
        print()
        print("usage:")
        print("  compare.py                    # list projects")
        print("  compare.py <proj1> <proj2>    # compare two projects")
        print("  compare.py --json <p1> <p2>   # JSON output")
        return

    elif cmd == "--json":
        if len(sys.argv) < 4:
            print("need: --json <project1> <project2>")
            return

        proj1_path = WORKSPACE / sys.argv[2]
        proj2_path = WORKSPACE / sys.argv[3]

        proj1 = analyze_project(proj1_path)
        proj2 = analyze_project(proj2_path)
        comparison = compare_projects(proj1, proj2)

        output = {
            "timestamp": datetime.now().isoformat(),
            "comparison": comparison,
        }
        print(json.dumps(output, indent=2))

    elif len(sys.argv) >= 3:
        print_comparison(sys.argv[1], sys.argv[2])

    else:
        print(f"need two projects to compare")
        list_projects()


if __name__ == "__main__":
    main()
