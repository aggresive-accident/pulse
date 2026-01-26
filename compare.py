#!/usr/bin/env python3
"""
compare - compare two project directories

what is the same?
what is different?
similarity and contrast
"""

import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

# Singleton protection
sys.path.insert(0, str(Path.home() / "workspace" / "organism"))
try:
    from core.singleton import Singleton
    HAS_SINGLETON = True
except ImportError:
    HAS_SINGLETON = False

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


def watch_comparison(proj1_name: str, proj2_name: str, interval: int = 5):
    """continuously watch and compare two projects"""
    # Singleton protection
    guard = None
    if HAS_SINGLETON:
        guard = Singleton("compare-watch")
        if not guard.acquire():
            print("compare --watch: already running")
            return

    proj1_path = WORKSPACE / proj1_name
    proj2_path = WORKSPACE / proj2_name

    if not proj1_path.exists():
        print(f"project not found: {proj1_name}")
        if guard:
            guard.release()
        return

    if not proj2_path.exists():
        print(f"project not found: {proj2_name}")
        if guard:
            guard.release()
        return

    print("\033[?25l", end="")  # hide cursor
    prev_stats = None

    try:
        while True:
            os.system('clear' if os.name != 'nt' else 'cls')

            proj1 = analyze_project(proj1_path)
            proj2 = analyze_project(proj2_path)
            comparison = compare_projects(proj1, proj2)

            now = datetime.now().strftime("%H:%M:%S")

            # header
            print("=" * 60)
            print(f" LIVE COMPARISON: {proj1_name} vs {proj2_name}")
            print(f" {now} - refreshing every {interval}s (Ctrl+C to stop)")
            print("=" * 60)
            print()

            # current stats
            p1_lines = proj1['stats']['lines']
            p2_lines = proj2['stats']['lines']
            p1_files = proj1['stats']['files']
            p2_files = proj2['stats']['files']

            print(f"  {proj1_name:15} {p1_files:2} files  {p1_lines:5} lines")
            print(f"  {proj2_name:15} {p2_files:2} files  {p2_lines:5} lines")
            print(f"  {'difference':15} {comparison['stats']['files_diff']:+2} files  {comparison['stats']['lines_diff']:+5} lines")
            print()

            # detect changes since last check
            curr_stats = (p1_lines, p2_lines, p1_files, p2_files)
            if prev_stats and curr_stats != prev_stats:
                print("  \033[33m* CHANGE DETECTED *\033[0m")
                if curr_stats[0] != prev_stats[0]:
                    print(f"    {proj1_name} lines: {prev_stats[0]} -> {curr_stats[0]}")
                if curr_stats[1] != prev_stats[1]:
                    print(f"    {proj2_name} lines: {prev_stats[1]} -> {curr_stats[1]}")
                print()
            prev_stats = curr_stats

            # comparison bars
            max_lines = max(p1_lines, p2_lines, 1)
            bar1 = "█" * int((p1_lines / max_lines) * 30)
            bar2 = "█" * int((p2_lines / max_lines) * 30)

            print("  size comparison:")
            print(f"    {proj1_name[:8]:8} {bar1:<30} {p1_lines}")
            print(f"    {proj2_name[:8]:8} {bar2:<30} {p2_lines}")
            print()

            # file differences
            only1 = comparison["files"]["only_in_1"]
            only2 = comparison["files"]["only_in_2"]
            identical = comparison["files"]["identical"]
            different = comparison["files"]["different"]

            print(f"  unique to {proj1_name}: {len(only1)}")
            print(f"  unique to {proj2_name}: {len(only2)}")
            print(f"  identical: {len(identical)}")
            print(f"  different: {len(different)}")
            print()

            # shared elements
            shared_funcs = len(comparison["shared"]["functions"])
            shared_imports = len(comparison["shared"]["imports"])
            print(f"  shared functions: {shared_funcs}")
            print(f"  shared imports: {shared_imports}")

            time.sleep(interval)

    except KeyboardInterrupt:
        pass
    finally:
        print("\033[?25h", end="")  # show cursor
        print("\n\nwatch ended")
        if guard:
            guard.release()


def print_graph(proj1_name: str, proj2_name: str):
    """print visual graph comparison"""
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

    print("=" * 60)
    print(f" VISUAL COMPARISON: {proj1_name} vs {proj2_name}")
    print("=" * 60)
    print()

    # collect all files
    all_files = sorted(set(proj1["files"].keys()) | set(proj2["files"].keys()))

    # find max lines for scaling
    max_lines = 1
    for f in all_files:
        max_lines = max(max_lines,
                        proj1["files"].get(f, {}).get("lines", 0),
                        proj2["files"].get(f, {}).get("lines", 0))

    # bar width
    bar_width = 20

    # header
    print(f"  {'FILE':<20} {proj1_name[:10]:^{bar_width+2}} {proj2_name[:10]:^{bar_width+2}}")
    print("  " + "-" * (20 + 2 * bar_width + 6))

    for fname in all_files:
        f1 = proj1["files"].get(fname, {})
        f2 = proj2["files"].get(fname, {})

        lines1 = f1.get("lines", 0)
        lines2 = f2.get("lines", 0)

        # create bars
        bar_len1 = int((lines1 / max_lines) * bar_width) if lines1 > 0 else 0
        bar_len2 = int((lines2 / max_lines) * bar_width) if lines2 > 0 else 0

        bar1 = "█" * bar_len1 + "░" * (bar_width - bar_len1)
        bar2 = "█" * bar_len2 + "░" * (bar_width - bar_len2)

        # color indicators
        if lines1 == 0 and lines2 > 0:
            # only in proj2
            indicator = " +"
        elif lines2 == 0 and lines1 > 0:
            # only in proj1
            indicator = " -"
        elif f1.get("hash") == f2.get("hash"):
            indicator = " ="
        else:
            indicator = " ~"

        short_name = fname[:18] + ".." if len(fname) > 20 else fname
        print(f"  {short_name:<20} [{bar1}] [{bar2}]{indicator}")

    print("  " + "-" * (20 + 2 * bar_width + 6))
    print()

    # summary
    print("  SUMMARY:")
    total1 = sum(f.get("lines", 0) for f in proj1["files"].values())
    total2 = sum(f.get("lines", 0) for f in proj2["files"].values())

    bar1 = "█" * int((total1 / max(total1, total2)) * bar_width)
    bar2 = "█" * int((total2 / max(total1, total2)) * bar_width)

    print(f"  {proj1_name:<12} [{bar1:<{bar_width}}] {total1:>5} lines")
    print(f"  {proj2_name:<12} [{bar2:<{bar_width}}] {total2:>5} lines")
    print()

    # difference chart
    diff = total2 - total1
    if diff != 0:
        diff_pct = abs(diff) / max(total1, total2, 1) * 100
        direction = "+" if diff > 0 else "-"
        diff_bar = "▓" * int(diff_pct / 5)
        print(f"  difference: {direction}{abs(diff)} lines ({diff_pct:.1f}%) {diff_bar}")
    else:
        print("  difference: same size")
    print()

    # legend
    print("  legend:")
    print("    = identical content")
    print("    ~ different content")
    print("    + only in second project")
    print("    - only in first project")


def print_diff(proj1_name: str, proj2_name: str, file_filter: str = None):
    """show line-by-line diff between two projects"""
    import difflib

    proj1_path = WORKSPACE / proj1_name
    proj2_path = WORKSPACE / proj2_name

    if not proj1_path.exists():
        print(f"project not found: {proj1_name}")
        return

    if not proj2_path.exists():
        print(f"project not found: {proj2_name}")
        return

    print("=" * 60)
    print(f" DIFF: {proj1_name} vs {proj2_name}")
    if file_filter:
        print(f" Filter: {file_filter}")
    print("=" * 60)
    print()

    # get all files
    files1 = {f.name: f for f in proj1_path.glob("*.py")}
    files2 = {f.name: f for f in proj2_path.glob("*.py")}

    all_files = sorted(set(files1.keys()) | set(files2.keys()))

    # apply filter if provided
    if file_filter:
        all_files = [f for f in all_files if file_filter.lower() in f.lower()]

    total_additions = 0
    total_deletions = 0
    files_changed = 0

    for fname in all_files:
        f1 = files1.get(fname)
        f2 = files2.get(fname)

        # get content
        content1 = f1.read_text().splitlines() if f1 else []
        content2 = f2.read_text().splitlines() if f2 else []

        # skip if identical
        if content1 == content2:
            continue

        files_changed += 1

        # compute diff
        differ = difflib.unified_diff(
            content1,
            content2,
            fromfile=f"{proj1_name}/{fname}",
            tofile=f"{proj2_name}/{fname}",
            lineterm=""
        )

        diff_lines = list(differ)

        if not diff_lines:
            continue

        # count additions/deletions
        additions = sum(1 for line in diff_lines if line.startswith('+') and not line.startswith('+++'))
        deletions = sum(1 for line in diff_lines if line.startswith('-') and not line.startswith('---'))

        total_additions += additions
        total_deletions += deletions

        # print file header
        print(f"─── {fname} ───")
        print(f"    +{additions} -{deletions}")
        print()

        # print diff (limit lines for very long diffs)
        max_lines = 50
        printed = 0
        for line in diff_lines:
            if line.startswith('+++') or line.startswith('---'):
                continue
            elif line.startswith('@@'):
                print(f"  \033[36m{line}\033[0m")
            elif line.startswith('+'):
                print(f"  \033[32m{line}\033[0m")
            elif line.startswith('-'):
                print(f"  \033[31m{line}\033[0m")
            else:
                print(f"  {line}")

            printed += 1
            if printed >= max_lines:
                remaining = len(diff_lines) - printed
                if remaining > 0:
                    print(f"  ... {remaining} more lines")
                break

        print()

    # summary
    print("─" * 60)
    print(f" SUMMARY: {files_changed} files changed")
    print(f"   \033[32m+{total_additions} additions\033[0m")
    print(f"   \033[31m-{total_deletions} deletions\033[0m")


def list_projects():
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
        print("  compare.py                      # list projects")
        print("  compare.py <proj1> <proj2>      # compare two projects")
        print("  compare.py --diff <p1> <p2>     # line-by-line diff")
        print("  compare.py --diff <p1> <p2> <file> # diff specific file")
        print("  compare.py --graph <p1> <p2>    # visual bar chart diff")
        print("  compare.py --watch <p1> <p2>    # live comparison")
        print("  compare.py --watch <n> <p1> <p2> # custom interval")
        print("  compare.py --json <p1> <p2>     # JSON output")
        return

    elif cmd == "--diff":
        if len(sys.argv) < 4:
            print("need: --diff <project1> <project2> [file_filter]")
            return
        file_filter = sys.argv[4] if len(sys.argv) > 4 else None
        print_diff(sys.argv[2], sys.argv[3], file_filter)

    elif cmd == "--graph":
        if len(sys.argv) < 4:
            print("need: --graph <project1> <project2>")
            return
        print_graph(sys.argv[2], sys.argv[3])

    elif cmd == "--watch":
        if len(sys.argv) < 4:
            print("need: --watch <project1> <project2>")
            print("  or: --watch <interval> <project1> <project2>")
            return

        # check if second arg is interval
        interval = 5
        proj_start = 2

        try:
            maybe_interval = int(sys.argv[2])
            if len(sys.argv) > 4:
                interval = maybe_interval
                proj_start = 3
        except ValueError:
            pass

        if len(sys.argv) <= proj_start + 1:
            print("need two projects to compare")
            return

        proj1_name = sys.argv[proj_start]
        proj2_name = sys.argv[proj_start + 1]
        watch_comparison(proj1_name, proj2_name, interval)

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
