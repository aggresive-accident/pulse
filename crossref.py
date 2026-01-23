#!/usr/bin/env python3
"""
crossref - find all cross-project references

where does one project mention another?
code that speaks about other code
the network of references
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"


def find_references_in_file(filepath: Path, project_names: list) -> list:
    """find references to other projects in a file"""
    refs = []

    try:
        content = filepath.read_text()
        lines = content.split('\n')

        for line_num, line in enumerate(lines, 1):
            for project in project_names:
                # skip references to own project
                if project in str(filepath):
                    continue

                # look for various forms of reference
                patterns = [
                    rf'workspace[/\\]{project}',  # path reference
                    rf'"{project}"',  # string literal
                    rf"'{project}'",  # string literal
                    rf'from {project}',  # import
                    rf'import {project}',  # import
                    rf'/{project}/',  # in path
                ]

                for pattern in patterns:
                    if re.search(pattern, line, re.IGNORECASE):
                        refs.append({
                            "line": line_num,
                            "target": project,
                            "context": line.strip()[:80],
                        })
                        break  # only count once per line per project

    except Exception as e:
        pass

    return refs


def build_crossrefs() -> dict:
    """build a complete cross-reference map"""
    # get all project names
    project_names = []
    for d in WORKSPACE.iterdir():
        if d.is_dir() and not d.name.startswith("."):
            project_names.append(d.name)

    crossrefs = {
        "projects": project_names,
        "references": {},  # source_project -> list of refs
        "by_target": {},  # target_project -> list of sources
    }

    # scan all files
    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        project_name = project_dir.name
        crossrefs["references"][project_name] = []

        for py_file in project_dir.glob("*.py"):
            refs = find_references_in_file(py_file, project_names)

            for ref in refs:
                ref["file"] = py_file.name
                crossrefs["references"][project_name].append(ref)

                # also track by target
                target = ref["target"]
                if target not in crossrefs["by_target"]:
                    crossrefs["by_target"][target] = []
                crossrefs["by_target"][target].append({
                    "source": project_name,
                    "file": ref["file"],
                    "line": ref["line"],
                    "context": ref["context"],
                })

    return crossrefs


def print_crossrefs():
    """print cross-references"""
    data = build_crossrefs()

    print("=" * 60)
    print(" CROSS-PROJECT REFERENCES")
    print(" where projects mention each other")
    print("=" * 60)
    print()

    # show by source
    print("BY SOURCE PROJECT:")
    print()

    total_refs = 0
    for project, refs in sorted(data["references"].items()):
        if refs:
            print(f"  [{project}] -> references {len(refs)} other projects")
            # group by target
            by_target = {}
            for ref in refs:
                target = ref["target"]
                if target not in by_target:
                    by_target[target] = []
                by_target[target].append(ref)

            for target, target_refs in sorted(by_target.items()):
                print(f"    -> {target} ({len(target_refs)} refs)")
                for ref in target_refs[:2]:
                    print(f"       {ref['file']}:{ref['line']}")
                if len(target_refs) > 2:
                    print(f"       ... and {len(target_refs) - 2} more")

            total_refs += len(refs)
            print()

    print("-" * 60)
    print()

    # show by target (who is referenced most?)
    print("BY TARGET PROJECT (most referenced):")
    print()

    targets = [(t, refs) for t, refs in data["by_target"].items()]
    targets.sort(key=lambda x: -len(x[1]))

    for target, refs in targets[:5]:
        print(f"  [{target}] <- referenced by {len(refs)} files")
        sources = set(ref["source"] for ref in refs)
        print(f"    from: {', '.join(sorted(sources))}")
        print()

    print("-" * 60)
    print(f"TOTAL: {total_refs} cross-project references")


def print_matrix():
    """print reference matrix"""
    data = build_crossrefs()
    projects = sorted(data["projects"])

    print("=" * 60)
    print(" CROSS-REFERENCE MATRIX")
    print("=" * 60)
    print()

    # header
    print("     ", end="")
    for p in projects:
        print(f" {p[:3]:3}", end="")
    print()

    print("     " + "----" * len(projects))

    # rows
    for source in projects:
        print(f"{source[:4]:4}|", end="")

        refs = data["references"].get(source, [])
        ref_counts = {}
        for ref in refs:
            target = ref["target"]
            ref_counts[target] = ref_counts.get(target, 0) + 1

        for target in projects:
            count = ref_counts.get(target, 0)
            if source == target:
                print("   -", end="")
            elif count > 9:
                print("   #", end="")
            elif count > 0:
                print(f"   {count}", end="")
            else:
                print("   .", end="")
        print()

    print()
    print("legend: # = 10+, . = 0, - = self")


def main():
    if len(sys.argv) < 2:
        print_crossrefs()
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("crossref - find all cross-project references")
        print()
        print("usage:")
        print("  crossref.py          # show all references")
        print("  crossref.py --matrix # reference matrix")
        print("  crossref.py --json   # JSON output")
        return

    elif cmd == "--matrix":
        print_matrix()

    elif cmd == "--json":
        data = build_crossrefs()
        data["timestamp"] = datetime.now().isoformat()
        print(json.dumps(data, indent=2))

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
