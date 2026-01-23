#!/usr/bin/env python3
"""
synopsis - generates a one-paragraph summary of the codebase

distills the whole into essence
what is this? what does it do?
a single breath explanation
"""

import json
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"


def count_stats() -> dict:
    """count basic stats about the codebase"""
    stats = {
        "projects": 0,
        "files": 0,
        "lines": 0,
        "functions": 0,
    }

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        stats["projects"] += 1

        for py_file in project_dir.glob("*.py"):
            stats["files"] += 1

            try:
                content = py_file.read_text()
                stats["lines"] += len(content.split('\n'))

                # count functions
                import re
                funcs = re.findall(r'^def \w+\(', content, re.MULTILINE)
                stats["functions"] += len(funcs)
            except:
                pass

    return stats


def get_project_themes() -> list:
    """extract high-level themes from project names and docstrings"""
    themes = []

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        # project name is a theme
        themes.append(project_dir.name)

        # look for main docstring
        main_files = list(project_dir.glob("*.py"))
        if main_files:
            try:
                content = main_files[0].read_text()
                # extract docstring
                if '"""' in content:
                    start = content.find('"""') + 3
                    end = content.find('"""', start)
                    if end > start:
                        docstring = content[start:end].strip()
                        # first line is usually the summary
                        first_line = docstring.split('\n')[0].strip()
                        if first_line and len(first_line) < 60:
                            themes.append(first_line)
            except:
                pass

    return themes


def generate_synopsis() -> str:
    """generate a one-paragraph summary"""
    stats = count_stats()
    themes = get_project_themes()

    # identify key projects
    key_projects = []
    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue
        key_projects.append(project_dir.name)

    # build the synopsis
    parts = []

    parts.append(f"This codebase contains {stats['projects']} projects")
    parts.append(f"with {stats['files']} Python files")
    parts.append(f"totaling {stats['lines']:,} lines of code")
    parts.append(f"and {stats['functions']} functions.")

    # describe the nature
    project_list = ", ".join(key_projects[:5])
    if len(key_projects) > 5:
        project_list += f", and {len(key_projects) - 5} more"

    parts.append(f"The projects include {project_list}.")

    # thematic summary
    theme_words = ["self-examination", "observation", "signals", "philosophy", "loops"]
    relevant_themes = [t for t in theme_words if any(t in th.lower() for th in themes)]

    if relevant_themes:
        parts.append(f"Common themes include {', '.join(relevant_themes)}.")
    else:
        parts.append("The work explores code as a medium for thought.")

    parts.append("Each program is small, focused, and often self-referential.")

    return " ".join(parts)


def generate_detailed() -> dict:
    """generate a detailed synopsis as structured data"""
    stats = count_stats()

    projects = []
    for project_dir in sorted(WORKSPACE.iterdir()):
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        project_info = {
            "name": project_dir.name,
            "files": [],
            "summary": "",
        }

        for py_file in sorted(project_dir.glob("*.py")):
            try:
                content = py_file.read_text()
                lines = len(content.split('\n'))

                # extract docstring
                docstring = ""
                if '"""' in content:
                    start = content.find('"""') + 3
                    end = content.find('"""', start)
                    if end > start:
                        docstring = content[start:end].strip().split('\n')[0]

                project_info["files"].append({
                    "name": py_file.name,
                    "lines": lines,
                    "summary": docstring[:60] if docstring else "",
                })
            except:
                pass

        if project_info["files"]:
            # project summary from first file
            project_info["summary"] = project_info["files"][0].get("summary", "")
            projects.append(project_info)

    return {
        "timestamp": datetime.now().isoformat(),
        "stats": stats,
        "projects": projects,
        "synopsis": generate_synopsis(),
    }


def print_synopsis():
    """print the synopsis"""
    print("=" * 60)
    print(" CODEBASE SYNOPSIS")
    print("=" * 60)
    print()
    print(generate_synopsis())
    print()
    print("-" * 60)
    stats = count_stats()
    print(f"  {stats['projects']} projects | {stats['files']} files | {stats['lines']:,} lines | {stats['functions']} functions")
    print()


def print_detailed():
    """print detailed synopsis"""
    data = generate_detailed()

    print("=" * 60)
    print(" DETAILED CODEBASE SYNOPSIS")
    print("=" * 60)
    print()

    for project in data["projects"]:
        print(f"[{project['name']}]")
        if project["summary"]:
            print(f"  {project['summary']}")
        print(f"  files: {len(project['files'])}")
        for f in project["files"][:3]:
            print(f"    - {f['name']} ({f['lines']} lines)")
        if len(project["files"]) > 3:
            print(f"    ... and {len(project['files']) - 3} more")
        print()

    print("-" * 60)
    print("SUMMARY:")
    print()
    print(data["synopsis"])


def main():
    if len(sys.argv) < 2:
        print_synopsis()
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("synopsis - generates a one-paragraph summary of the codebase")
        print()
        print("usage:")
        print("  synopsis.py           # one-paragraph summary")
        print("  synopsis.py --detailed  # detailed breakdown")
        print("  synopsis.py --json    # JSON output")
        print("  synopsis.py --one     # just the paragraph")
        return

    elif cmd == "--detailed":
        print_detailed()

    elif cmd == "--json":
        print(json.dumps(generate_detailed(), indent=2))

    elif cmd == "--one":
        print(generate_synopsis())

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
