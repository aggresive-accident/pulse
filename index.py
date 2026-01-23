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


def levenshtein(s1: str, s2: str) -> int:
    """compute levenshtein distance between two strings"""
    if len(s1) < len(s2):
        return levenshtein(s2, s1)
    if len(s2) == 0:
        return len(s1)

    prev = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        curr = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = prev[j + 1] + 1
            deletions = curr[j] + 1
            substitutions = prev[j] + (c1 != c2)
            curr.append(min(insertions, deletions, substitutions))
        prev = curr
    return prev[-1]


def fuzzy_match(query: str, text: str, threshold: float = 0.6) -> float:
    """return similarity score between 0 and 1, or -1 if below threshold"""
    query_lower = query.lower()
    text_lower = text.lower()

    # exact substring match gets highest score
    if query_lower in text_lower:
        return 1.0

    # compute similarity based on edit distance
    max_len = max(len(query), len(text))
    if max_len == 0:
        return 0.0

    distance = levenshtein(query_lower, text_lower)
    similarity = 1 - (distance / max_len)

    if similarity >= threshold:
        return similarity
    return -1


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

            # get file modification time
            try:
                mtime = py_file.stat().st_mtime
            except:
                mtime = 0

            index["files"][path] = {
                "docstring": extracted["docstring"][:100] if extracted["docstring"] else "",
                "functions": len(extracted["functions"]),
                "classes": len(extracted["classes"]),
                "mtime": mtime,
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


def fuzzy_search(query: str, index: dict = None, threshold: float = 0.6) -> dict:
    """fuzzy search the index for approximate matches"""
    if index is None:
        index = load_index()

    results = {
        "functions": [],
        "classes": [],
        "files": [],
    }

    # search functions with fuzzy matching
    for func_name, locations in index.get("functions", {}).items():
        score = fuzzy_match(query, func_name, threshold)
        if score > 0:
            results["functions"].append({
                "name": func_name,
                "score": round(score, 2),
                "locations": locations,
            })

    # search classes with fuzzy matching
    for cls_name, locations in index.get("classes", {}).items():
        score = fuzzy_match(query, cls_name, threshold)
        if score > 0:
            results["classes"].append({
                "name": cls_name,
                "score": round(score, 2),
                "locations": locations,
            })

    # search files with fuzzy matching on filename
    for filepath, info in index.get("files", {}).items():
        filename = filepath.split("/")[-1].replace(".py", "")
        score = fuzzy_match(query, filename, threshold)
        if score > 0:
            results["files"].append({
                "path": filepath,
                "score": round(score, 2),
                "docstring": info.get("docstring", ""),
            })

    # sort all results by score descending
    for key in results:
        results[key].sort(key=lambda x: -x["score"])

    return results


def print_fuzzy_search(query: str, threshold: float = 0.6):
    """print fuzzy search results"""
    results = fuzzy_search(query, threshold=threshold)

    print("=" * 60)
    print(f" FUZZY SEARCH: '{query}' (threshold: {threshold})")
    print("=" * 60)
    print()

    found = False

    if results["functions"]:
        found = True
        print("FUNCTIONS:")
        for func in results["functions"][:10]:
            score_bar = "█" * int(func["score"] * 5)
            print(f"  {func['name']} [{score_bar:<5}] {func['score']}")
            for loc in func["locations"][:2]:
                print(f"    -> {loc['file']}:{loc['line']}")
        print()

    if results["classes"]:
        found = True
        print("CLASSES:")
        for cls in results["classes"][:10]:
            score_bar = "█" * int(cls["score"] * 5)
            print(f"  {cls['name']} [{score_bar:<5}] {cls['score']}")
            for loc in cls["locations"][:2]:
                print(f"    -> {loc['file']}:{loc['line']}")
        print()

    if results["files"]:
        found = True
        print("FILES:")
        for f in results["files"][:10]:
            score_bar = "█" * int(f["score"] * 5)
            print(f"  {f['path']} [{score_bar:<5}] {f['score']}")
        print()

    if not found:
        print("  no fuzzy matches found")
        print("  try lowering threshold with --fuzzy <threshold>")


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


def print_by_age(sort_order: str = "newest", limit: int = 20):
    """print files sorted by modification time"""
    import time

    index = load_index()
    files = index.get("files", {})

    # build list with age info
    file_list = []
    now = time.time()

    for path, info in files.items():
        mtime = info.get("mtime", 0)
        if mtime == 0:
            # no mtime stored, check actual file
            full_path = WORKSPACE / path
            if full_path.exists():
                try:
                    mtime = full_path.stat().st_mtime
                except:
                    mtime = 0

        age_seconds = now - mtime if mtime > 0 else float('inf')
        file_list.append({
            "path": path,
            "mtime": mtime,
            "age": age_seconds,
            "functions": info.get("functions", 0),
            "docstring": info.get("docstring", ""),
        })

    # sort by age
    if sort_order == "newest":
        file_list.sort(key=lambda x: x["age"])
        title = "NEWEST FILES"
    else:
        file_list.sort(key=lambda x: -x["age"])
        title = "OLDEST FILES"

    print("=" * 60)
    print(f" {title} (sorted by modification time)")
    print("=" * 60)
    print()

    for f in file_list[:limit]:
        # format age
        age = f["age"]
        if age == float('inf'):
            age_str = "unknown"
        elif age < 60:
            age_str = f"{int(age)}s ago"
        elif age < 3600:
            age_str = f"{int(age/60)}m ago"
        elif age < 86400:
            age_str = f"{int(age/3600)}h ago"
        else:
            age_str = f"{int(age/86400)}d ago"

        funcs = f["functions"]
        print(f"  {f['path']:<35} {age_str:>12}  ({funcs} funcs)")

    print()
    print(f"  showing {min(limit, len(file_list))} of {len(file_list)} files")


def print_stats(compact: bool = False):
    """print index statistics"""
    index = load_index()

    files = len(index.get('files', {}))
    functions = len(index.get('functions', {}))
    classes = len(index.get('classes', {}))
    imports = len(index.get('imports', {}))

    if compact:
        print(f"index: {files} files | {functions} funcs | {classes} classes | {imports} imports")
        return

    print("=" * 60)
    print(" INDEX STATISTICS")
    print("=" * 60)
    print()

    print(f"  files indexed: {files}")
    print(f"  functions: {functions}")
    print(f"  classes: {classes}")
    print(f"  imports: {imports}")
    print()

    # most common function names
    funcs = index.get("functions", {})
    if funcs:
        print("  most common functions:")
        sorted_funcs = sorted(funcs.items(), key=lambda x: -len(x[1]))
        for name, locs in sorted_funcs[:5]:
            print(f"    {name} ({len(locs)} locations)")


def print_stale(days: int = 7, limit: int = 20):
    """print files not modified in the last N days"""
    import time

    index = load_index()
    files = index.get("files", {})

    # build list with age info
    stale_files = []
    now = time.time()
    threshold = days * 86400  # days to seconds

    for path, info in files.items():
        mtime = info.get("mtime", 0)
        if mtime == 0:
            full_path = WORKSPACE / path
            if full_path.exists():
                try:
                    mtime = full_path.stat().st_mtime
                except:
                    mtime = 0

        age_seconds = now - mtime if mtime > 0 else float('inf')

        # only include files older than threshold
        if age_seconds >= threshold:
            stale_files.append({
                "path": path,
                "mtime": mtime,
                "age": age_seconds,
                "functions": info.get("functions", 0),
            })

    # sort by age (oldest first)
    stale_files.sort(key=lambda x: -x["age"])

    print("=" * 60)
    print(f" STALE FILES (not modified in {days}+ days)")
    print("=" * 60)
    print()

    if not stale_files:
        print(f"  no files older than {days} days - everything is fresh!")
        return

    for f in stale_files[:limit]:
        age = f["age"]
        if age == float('inf'):
            age_str = "unknown"
        else:
            days_old = int(age / 86400)
            age_str = f"{days_old}d old"

        funcs = f["functions"]
        print(f"  {f['path']:<35} {age_str:>12}  ({funcs} funcs)")

    print()
    print(f"  showing {min(limit, len(stale_files))} of {len(stale_files)} stale files")

    # summary
    if len(stale_files) > 0:
        print()
        print("  these files might need:")
        print("    - review for relevance")
        print("    - update or removal")
        print("    - documentation refresh")


def analyze_cross_project() -> dict:
    """analyze shared code across projects"""
    index = load_index()

    analysis = {
        "shared_functions": [],  # functions with same name in multiple projects
        "shared_imports": [],    # imports used across multiple projects
        "similar_files": [],     # files with similar structure
    }

    # find functions that appear in multiple projects
    for func_name, locations in index.get("functions", {}).items():
        projects = set()
        for loc in locations:
            project = loc["file"].split("/")[0]
            projects.add(project)

        if len(projects) > 1:
            analysis["shared_functions"].append({
                "name": func_name,
                "projects": sorted(projects),
                "locations": locations,
            })

    # find imports used across multiple projects
    for imp_name, files in index.get("imports", {}).items():
        projects = set()
        for f in files:
            project = f.split("/")[0]
            projects.add(project)

        if len(projects) > 1:
            analysis["shared_imports"].append({
                "name": imp_name,
                "projects": sorted(projects),
                "file_count": len(files),
            })

    # find files with similar names across projects
    file_names = {}
    for filepath in index.get("files", {}).keys():
        project, filename = filepath.split("/", 1)
        if filename not in file_names:
            file_names[filename] = []
        file_names[filename].append(project)

    for filename, projects in file_names.items():
        if len(projects) > 1:
            analysis["similar_files"].append({
                "name": filename,
                "projects": sorted(projects),
            })

    # sort by number of projects
    analysis["shared_functions"].sort(key=lambda x: -len(x["projects"]))
    analysis["shared_imports"].sort(key=lambda x: -len(x["projects"]))
    analysis["similar_files"].sort(key=lambda x: -len(x["projects"]))

    return analysis


def print_cross_project():
    """print cross-project analysis"""
    analysis = analyze_cross_project()

    print("=" * 60)
    print(" CROSS-PROJECT LINKS")
    print(" shared code and patterns across projects")
    print("=" * 60)
    print()

    # shared functions
    if analysis["shared_functions"]:
        print("SHARED FUNCTIONS (same name in multiple projects):")
        for func in analysis["shared_functions"][:10]:
            projects = ", ".join(func["projects"])
            print(f"  {func['name']} -> [{projects}]")
            for loc in func["locations"][:3]:
                print(f"    {loc['file']}:{loc['line']}")
        if len(analysis["shared_functions"]) > 10:
            print(f"  ... and {len(analysis['shared_functions']) - 10} more")
        print()
    else:
        print("SHARED FUNCTIONS: none found")
        print()

    # shared imports
    if analysis["shared_imports"]:
        print("SHARED IMPORTS (used across projects):")
        for imp in analysis["shared_imports"][:15]:
            projects = ", ".join(imp["projects"])
            print(f"  {imp['name']:<15} -> [{projects}] ({imp['file_count']} files)")
        if len(analysis["shared_imports"]) > 15:
            print(f"  ... and {len(analysis['shared_imports']) - 15} more")
        print()
    else:
        print("SHARED IMPORTS: none found")
        print()

    # similar files
    if analysis["similar_files"]:
        print("SIMILAR FILE NAMES (across projects):")
        for f in analysis["similar_files"][:10]:
            projects = ", ".join(f["projects"])
            print(f"  {f['name']:<20} -> [{projects}]")
        if len(analysis["similar_files"]) > 10:
            print(f"  ... and {len(analysis['similar_files']) - 10} more")
        print()
    else:
        print("SIMILAR FILES: none found")
        print()

    # summary
    print("-" * 60)
    print(f"  shared functions: {len(analysis['shared_functions'])}")
    print(f"  shared imports:   {len(analysis['shared_imports'])}")
    print(f"  similar files:    {len(analysis['similar_files'])}")


def print_changes(hours: int = 24, show_all: bool = False):
    """print files modified within the time window"""
    import time
    import os

    print("=" * 60)
    print(f" RECENT CHANGES (last {hours} hours)")
    print(f" {datetime.now().isoformat(timespec='seconds')}")
    print("=" * 60)
    print()

    now = time.time()
    threshold = hours * 3600  # hours to seconds

    changes = []

    # scan workspace for recent changes
    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        for py_file in project_dir.glob("*.py"):
            try:
                stat = py_file.stat()
                mtime = stat.st_mtime
                age = now - mtime
                size = stat.st_size

                if show_all or age <= threshold:
                    changes.append({
                        "path": f"{project_dir.name}/{py_file.name}",
                        "mtime": mtime,
                        "age": age,
                        "size": size,
                    })
            except:
                pass

    if not changes:
        print(f"  no changes in the last {hours} hours")
        return

    # sort by most recent first
    changes.sort(key=lambda x: x["age"])

    # group by time bucket
    buckets = {
        "< 1 hour": [],
        "1-6 hours": [],
        "6-24 hours": [],
        "> 24 hours": [],
    }

    for f in changes:
        age_h = f["age"] / 3600
        if age_h < 1:
            buckets["< 1 hour"].append(f)
        elif age_h < 6:
            buckets["1-6 hours"].append(f)
        elif age_h < 24:
            buckets["6-24 hours"].append(f)
        else:
            buckets["> 24 hours"].append(f)

    # display by bucket
    for bucket_name, files in buckets.items():
        if not files:
            continue

        print(f"  {bucket_name}:")
        for f in files[:10]:  # limit per bucket
            age = f["age"]
            if age < 60:
                age_str = f"{int(age)}s"
            elif age < 3600:
                age_str = f"{int(age/60)}m"
            else:
                age_str = f"{age/3600:.1f}h"

            size_str = f"{f['size']:,}b"
            print(f"    {f['path']:<35} {age_str:>8} ago  ({size_str})")

        if len(files) > 10:
            print(f"    ... and {len(files) - 10} more")
        print()

    # summary
    total = len(changes)
    recent = len(buckets["< 1 hour"]) + len(buckets["1-6 hours"])
    print("-" * 60)
    print(f"  total: {total} files | recent (< 6h): {recent}")


def main():
    # check for --json flag first
    output_json = "--json" in sys.argv
    if output_json and sys.argv.index("--json") != 1:
        sys.argv.remove("--json")

    # check for --compact flag
    compact_mode = "--compact" in sys.argv
    if compact_mode:
        sys.argv.remove("--compact")

    if len(sys.argv) < 2:
        if output_json:
            index = load_index()
            stats = {
                "timestamp": datetime.now().isoformat(),
                "files": len(index.get("files", {})),
                "functions": len(index.get("functions", {})),
                "classes": len(index.get("classes", {})),
                "imports": len(index.get("imports", {})),
            }
            print(json.dumps(stats, indent=2))
        elif compact_mode:
            print_stats(compact=True)
        else:
            print_stats()
            print()
            print("usage: index.py <search_query>")
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("index - generate searchable index of all code")
        print()
        print("usage:")
        print("  index.py <query>         # search for query")
        print("  index.py <query> --json  # search with JSON output")
        print("  index.py --fuzzy <query> # fuzzy search (approximate)")
        print("  index.py --fuzzy <q> --json # fuzzy with JSON output")
        print("  index.py --fuzzy <n> <q> # fuzzy with custom threshold")
        print("  index.py --age           # show files by age (newest first)")
        print("  index.py --age oldest    # show oldest files first")
        print("  index.py --age newest N  # show N newest files")
        print("  index.py --stale         # show files not modified in 7+ days")
        print("  index.py --stale N       # show files not modified in N+ days")
        print("  index.py --changes       # show recently changed files (24h)")
        print("  index.py --changes N     # show changes in last N hours")
        print("  index.py --changes --all # show all files grouped by recency")
        print("  index.py --links         # show cross-project shared code")
        print("  index.py --links --json  # cross-project analysis as JSON")
        print("  index.py --rebuild       # rebuild index")
        print("  index.py --stats         # show statistics")
        print("  index.py --stats --json  # stats as JSON")
        print("  index.py --compact       # compact one-line stats")
        print("  index.py --stats --compact # same as above")
        print("  index.py --json          # full index as JSON")
        print()
        print("--json can be combined with search/fuzzy/stats for machine output")
        print("fuzzy threshold: 0.0-1.0 (default 0.6)")
        return

    elif cmd == "--rebuild":
        index = save_index()
        print(f"index rebuilt: {len(index['files'])} files")

    elif cmd == "--age":
        sort_order = "newest"
        limit = 20

        # parse options
        if len(sys.argv) > 2:
            arg = sys.argv[2]
            if arg == "oldest":
                sort_order = "oldest"
                if len(sys.argv) > 3:
                    try:
                        limit = int(sys.argv[3])
                    except:
                        pass
            elif arg == "newest":
                if len(sys.argv) > 3:
                    try:
                        limit = int(sys.argv[3])
                    except:
                        pass
            else:
                # might be a number
                try:
                    limit = int(arg)
                except:
                    pass

        print_by_age(sort_order, limit)

    elif cmd == "--stale":
        days = 7
        if len(sys.argv) > 2:
            try:
                days = int(sys.argv[2])
            except:
                pass
        print_stale(days)

    elif cmd == "--changes":
        hours = 24
        show_all = "--all" in sys.argv
        for arg in sys.argv[2:]:
            if arg != "--all":
                try:
                    hours = int(arg)
                except:
                    pass
        print_changes(hours, show_all)

    elif cmd == "--links":
        if output_json:
            analysis = analyze_cross_project()
            output = {
                "timestamp": datetime.now().isoformat(),
                "analysis": analysis,
            }
            print(json.dumps(output, indent=2))
        else:
            print_cross_project()

    elif cmd == "--stats":
        print_stats(compact=compact_mode)

    elif cmd == "--json":
        index = load_index()
        print(json.dumps(index, indent=2))

    elif cmd == "--fuzzy":
        if len(sys.argv) < 3:
            print("usage: index.py --fuzzy <query>")
            print("       index.py --fuzzy <threshold> <query>")
            return

        # check if first arg after --fuzzy is a threshold
        threshold = 0.6
        query_start = 2

        try:
            maybe_threshold = float(sys.argv[2])
            if 0 <= maybe_threshold <= 1 and len(sys.argv) > 3:
                threshold = maybe_threshold
                query_start = 3
        except ValueError:
            pass

        query = " ".join(sys.argv[query_start:])

        if output_json:
            results = fuzzy_search(query, threshold=threshold)
            output = {
                "timestamp": datetime.now().isoformat(),
                "query": query,
                "threshold": threshold,
                "results": results,
            }
            print(json.dumps(output, indent=2))
        else:
            print_fuzzy_search(query, threshold)

    else:
        # search query
        if output_json:
            results = search(cmd)
            output = {
                "timestamp": datetime.now().isoformat(),
                "query": cmd,
                "results": results,
            }
            print(json.dumps(output, indent=2))
        else:
            print_search(cmd)


if __name__ == "__main__":
    main()
