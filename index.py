#!/usr/bin/env python3
"""
index - generate searchable index of all code

every function catalogued
every file mapped
find anything instantly
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"
INDEX_FILE = HOME / ".code-index.json"


def extract_from_file(filepath: Path) -> dict:
    """extract indexable elements from a file"""
    result = {
        "functions": [],
        "classes": [],
        "imports": [],
        "docstring": "",
        "comments": [],
        "strings": [],
    }

    try:
        content = filepath.read_text()

        # functions with line numbers
        for match in re.finditer(r'^def (\w+)\(', content, re.MULTILINE):
            line_num = content[:match.start()].count('\n') + 1
            result["functions"].append({
                "name": match.group(1),
                "line": line_num,
            })

        # classes
        for match in re.finditer(r'^class (\w+)', content, re.MULTILINE):
            line_num = content[:match.start()].count('\n') + 1
            result["classes"].append({
                "name": match.group(1),
                "line": line_num,
            })

        # imports
        for match in re.finditer(r'^(?:import|from)\s+(\S+)', content, re.MULTILINE):
            result["imports"].append(match.group(1).split('.')[0])

        # docstring
        if '"""' in content:
            start = content.find('"""') + 3
            end = content.find('"""', start)
            if end > start:
                result["docstring"] = content[start:end].strip()[:200]

        # significant comments
        for line in content.split('\n'):
            line = line.strip()
            if line.startswith('#') and not line.startswith('#!'):
                comment = line[1:].strip()
                if len(comment) > 10:
                    result["comments"].append(comment[:100])

        # unique imports
        result["imports"] = list(set(result["imports"]))

    except:
        pass

    return result


def build_index() -> dict:
    """build complete index of all code"""
    index = {
        "timestamp": datetime.now().isoformat(),
        "files": {},
        "functions": {},
        "classes": {},
        "imports": {},
    }

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        project = project_dir.name

        for py_file in project_dir.glob("*.py"):
            path = f"{project}/{py_file.name}"
            extracted = extract_from_file(py_file)

            index["files"][path] = {
                "docstring": extracted["docstring"][:100] if extracted["docstring"] else "",
                "functions": len(extracted["functions"]),
                "classes": len(extracted["classes"]),
            }

            # index functions
            for func in extracted["functions"]:
                func_name = func["name"]
                if func_name not in index["functions"]:
                    index["functions"][func_name] = []
                index["functions"][func_name].append({
                    "file": path,
                    "line": func["line"],
                })

            # index classes
            for cls in extracted["classes"]:
                cls_name = cls["name"]
                if cls_name not in index["classes"]:
                    index["classes"][cls_name] = []
                index["classes"][cls_name].append({
                    "file": path,
                    "line": cls["line"],
                })

            # index imports
            for imp in extracted["imports"]:
                if imp not in index["imports"]:
                    index["imports"][imp] = []
                index["imports"][imp].append(path)

    return index


def save_index():
    """build and save index to file"""
    index = build_index()
    INDEX_FILE.write_text(json.dumps(index, indent=2))
    return index


def load_index() -> dict:
    """load index from file"""
    if INDEX_FILE.exists():
        try:
            return json.loads(INDEX_FILE.read_text())
        except:
            pass
    return build_index()


def search(query: str, index: dict = None) -> dict:
    """search the index for a query"""
    if index is None:
        index = load_index()

    query_lower = query.lower()
    results = {
        "functions": [],
        "classes": [],
        "files": [],
        "imports": [],
    }

    # search functions
    for func_name, locations in index.get("functions", {}).items():
        if query_lower in func_name.lower():
            results["functions"].append({
                "name": func_name,
                "locations": locations,
            })

    # search classes
    for cls_name, locations in index.get("classes", {}).items():
        if query_lower in cls_name.lower():
            results["classes"].append({
                "name": cls_name,
                "locations": locations,
            })

    # search files
    for filepath, info in index.get("files", {}).items():
        if query_lower in filepath.lower() or query_lower in info.get("docstring", "").lower():
            results["files"].append({
                "path": filepath,
                "docstring": info.get("docstring", ""),
            })

    # search imports
    for imp_name, files in index.get("imports", {}).items():
        if query_lower in imp_name.lower():
            results["imports"].append({
                "name": imp_name,
                "used_in": files,
            })

    return results


def print_search(query: str):
    """print search results"""
    results = search(query)

    print("=" * 60)
    print(f" SEARCH: '{query}'")
    print("=" * 60)
    print()

    found = False

    if results["functions"]:
        found = True
        print("FUNCTIONS:")
        for func in results["functions"][:10]:
            print(f"  {func['name']}")
            for loc in func["locations"][:3]:
                print(f"    -> {loc['file']}:{loc['line']}")
        print()

    if results["classes"]:
        found = True
        print("CLASSES:")
        for cls in results["classes"][:10]:
            print(f"  {cls['name']}")
            for loc in cls["locations"][:3]:
                print(f"    -> {loc['file']}:{loc['line']}")
        print()

    if results["files"]:
        found = True
        print("FILES:")
        for f in results["files"][:10]:
            print(f"  {f['path']}")
            if f["docstring"]:
                print(f"    {f['docstring'][:50]}...")
        print()

    if results["imports"]:
        found = True
        print("IMPORTS:")
        for imp in results["imports"][:10]:
            print(f"  {imp['name']} (used in {len(imp['used_in'])} files)")
        print()

    if not found:
        print("  no results found")


def print_stats():
    """print index statistics"""
    index = load_index()

    print("=" * 60)
    print(" INDEX STATISTICS")
    print("=" * 60)
    print()

    print(f"  files indexed: {len(index.get('files', {}))}")
    print(f"  functions: {len(index.get('functions', {}))}")
    print(f"  classes: {len(index.get('classes', {}))}")
    print(f"  imports: {len(index.get('imports', {}))}")
    print()

    # most common function names
    funcs = index.get("functions", {})
    if funcs:
        print("  most common functions:")
        sorted_funcs = sorted(funcs.items(), key=lambda x: -len(x[1]))
        for name, locs in sorted_funcs[:5]:
            print(f"    {name} ({len(locs)} locations)")


def main():
    if len(sys.argv) < 2:
        print_stats()
        print()
        print("usage: index.py <search_query>")
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("index - generate searchable index of all code")
        print()
        print("usage:")
        print("  index.py <query>    # search for query")
        print("  index.py --rebuild  # rebuild index")
        print("  index.py --stats    # show statistics")
        print("  index.py --json     # full index as JSON")
        return

    elif cmd == "--rebuild":
        index = save_index()
        print(f"index rebuilt: {len(index['files'])} files")

    elif cmd == "--stats":
        print_stats()

    elif cmd == "--json":
        index = load_index()
        print(json.dumps(index, indent=2))

    else:
        # search query
        print_search(cmd)


if __name__ == "__main__":
    main()
