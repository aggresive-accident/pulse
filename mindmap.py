#!/usr/bin/env python3
"""
mindmap - generate mindmap from code structure

see the shape of thought
branches of logic
the tree of what was built
"""

import re
import sys
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"


def extract_structure(filepath: Path) -> dict:
    """extract structural elements from a file"""
    try:
        content = filepath.read_text()

        # get docstring
        docstring = ""
        if '"""' in content:
            start = content.find('"""') + 3
            end = content.find('"""', start)
            if end > start:
                docstring = content[start:end].strip().split('\n')[0][:50]

        # get functions
        functions = []
        for match in re.finditer(r'^def (\w+)\(', content, re.MULTILINE):
            functions.append(match.group(1))

        # get classes
        classes = []
        for match in re.finditer(r'^class (\w+)', content, re.MULTILINE):
            classes.append(match.group(1))

        return {
            "docstring": docstring,
            "functions": functions,
            "classes": classes,
        }
    except:
        return {"docstring": "", "functions": [], "classes": []}


def generate_mindmap(project: str = None, show_functions: bool = True) -> list:
    """generate mindmap structure"""
    lines = []

    if project:
        projects = [WORKSPACE / project]
    else:
        projects = [d for d in WORKSPACE.iterdir()
                   if d.is_dir() and not d.name.startswith(".")]

    # center node
    lines.append("                    WORKSPACE")
    lines.append("                        |")
    lines.append("        +---------------+---------------+")
    lines.append("")

    project_data = []

    for project_path in sorted(projects):
        if not project_path.exists():
            continue

        py_files = list(project_path.glob("*.py"))
        if not py_files:
            continue

        proj_name = project_path.name
        files_data = []

        for py_file in sorted(py_files):
            structure = extract_structure(py_file)
            files_data.append({
                "name": py_file.stem,
                "docstring": structure["docstring"],
                "functions": structure["functions"],
                "classes": structure["classes"],
            })

        project_data.append({
            "name": proj_name,
            "files": files_data,
        })

    # generate branches
    for i, proj in enumerate(project_data):
        is_last = (i == len(project_data) - 1)
        connector = "└── " if is_last else "├── "

        lines.append(f"{connector}[{proj['name']}]")

        for j, f in enumerate(proj["files"]):
            file_is_last = (j == len(proj["files"]) - 1)
            prefix = "    " if is_last else "│   "
            file_connector = "└── " if file_is_last else "├── "

            desc = f" - {f['docstring']}" if f["docstring"] else ""
            lines.append(f"{prefix}{file_connector}{f['name']}.py{desc}")

            if show_functions and f["functions"]:
                func_prefix = prefix + ("    " if file_is_last else "│   ")
                for k, func in enumerate(f["functions"][:5]):
                    func_is_last = (k == len(f["functions"][:5]) - 1)
                    func_connector = "└── " if func_is_last else "├── "
                    lines.append(f"{func_prefix}{func_connector}{func}()")

                if len(f["functions"]) > 5:
                    lines.append(f"{func_prefix}    ... +{len(f['functions']) - 5} more")

        lines.append("")

    return lines


def generate_compact(project: str = None) -> list:
    """generate compact mindmap without functions"""
    lines = []
    lines.append("╭─────────────────────────────────────────────────╮")
    lines.append("│              CODE MINDMAP                       │")
    lines.append("╰─────────────────────────────────────────────────╯")
    lines.append("")

    if project:
        projects = [WORKSPACE / project]
    else:
        projects = [d for d in WORKSPACE.iterdir()
                   if d.is_dir() and not d.name.startswith(".")]

    for project_path in sorted(projects):
        if not project_path.exists():
            continue

        py_files = list(project_path.glob("*.py"))
        if not py_files:
            continue

        proj_name = project_path.name
        lines.append(f"  {proj_name}")
        lines.append("  │")

        file_names = [f.stem for f in sorted(py_files)]
        for i, name in enumerate(file_names):
            connector = "└── " if i == len(file_names) - 1 else "├── "
            lines.append(f"  {connector}{name}")

        lines.append("")

    return lines


def generate_radial() -> list:
    """generate radial-style mindmap"""
    lines = []

    projects = [d for d in WORKSPACE.iterdir()
               if d.is_dir() and not d.name.startswith(".")]

    # count files per project
    project_sizes = []
    for p in projects:
        count = len(list(p.glob("*.py")))
        if count > 0:
            project_sizes.append((p.name, count))

    project_sizes.sort(key=lambda x: -x[1])

    lines.append("         ╭────────────────────────────╮")
    lines.append("         │        CONSTELLATION       │")
    lines.append("         ╰────────────────────────────╯")
    lines.append("")

    # draw as spokes
    for i, (name, count) in enumerate(project_sizes):
        bar = "─" * min(count, 20)
        lines.append(f"  {name:15} ──{bar}─● ({count} files)")

    lines.append("")
    lines.append(f"  total projects: {len(project_sizes)}")
    lines.append(f"  total files: {sum(c for _, c in project_sizes)}")

    return lines


def main():
    if len(sys.argv) < 2:
        lines = generate_mindmap()
        print('\n'.join(lines))
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("mindmap - generate mindmap from code structure")
        print()
        print("usage:")
        print("  mindmap.py              # full mindmap with functions")
        print("  mindmap.py <project>    # specific project")
        print("  mindmap.py --compact    # compact without functions")
        print("  mindmap.py --radial     # radial style")
        print("  mindmap.py --no-funcs   # tree without functions")
        return

    elif cmd == "--compact":
        project = sys.argv[2] if len(sys.argv) > 2 else None
        lines = generate_compact(project)
        print('\n'.join(lines))

    elif cmd == "--radial":
        lines = generate_radial()
        print('\n'.join(lines))

    elif cmd == "--no-funcs":
        project = sys.argv[2] if len(sys.argv) > 2 else None
        lines = generate_mindmap(project, show_functions=False)
        print('\n'.join(lines))

    elif not cmd.startswith("--"):
        # specific project
        lines = generate_mindmap(cmd)
        print('\n'.join(lines))

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
