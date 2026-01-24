#!/usr/bin/env python3
"""
examine.py - repurpose selfsame's introspection for any file

This is selfsame's pattern, applied outward instead of inward.
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

# borrow from workspace siblings
WORKSPACE = Path.home() / "workspace"


def introspect_file(filepath: Path) -> dict:
    """examine any file the way selfsame examines itself"""
    if not filepath.exists():
        return {"error": f"file not found: {filepath}"}

    source = filepath.read_text()
    lines = source.strip().split('\n')

    result = {
        "timestamp": datetime.now().isoformat(),
        "path": str(filepath.resolve()),
        "name": filepath.stem,
        "lines": len(lines),
        "size_bytes": filepath.stat().st_size,
    }

    # if it's python, analyze structure
    if filepath.suffix == '.py':
        functions = re.findall(r'^def (\w+)\(', source, re.MULTILINE)
        classes = re.findall(r'^class (\w+)', source, re.MULTILINE)
        imports = re.findall(r'^(?:import|from) (\w+)', source, re.MULTILINE)

        result["functions"] = functions
        result["classes"] = classes
        result["imports"] = list(set(imports))
        result["self_references"] = source.count('self')

        # look for comments about intent
        comments = re.findall(r'#\s*(.+)$', source, re.MULTILINE)
        docstrings = re.findall(r'"""(.+?)"""', source, re.DOTALL)
        result["comment_count"] = len(comments)
        result["docstring_count"] = len(docstrings)

    # if it's markdown, analyze structure
    elif filepath.suffix == '.md':
        headers = re.findall(r'^#+\s+(.+)$', source, re.MULTILINE)
        links = re.findall(r'\[([^\]]+)\]\(([^)]+)\)', source)
        code_blocks = re.findall(r'```(\w*)\n', source)

        result["headers"] = headers
        result["links"] = [{"text": t, "url": u} for t, u in links]
        result["code_blocks"] = len(code_blocks)

    return result


def narrate(data: dict) -> list:
    """generate observations in selfsame's voice"""
    observations = []

    observations.append(f"i see a file named {data.get('name', 'unknown')}")
    observations.append(f"it is {data.get('lines', 0)} lines long")

    if "functions" in data:
        funcs = data["functions"]
        if funcs:
            observations.append(f"it contains {len(funcs)} functions: {', '.join(funcs[:5])}")
            if len(funcs) > 5:
                observations.append(f"  ...and {len(funcs) - 5} more")

        if data.get("self_references", 0) > 10:
            observations.append(f"it references 'self' {data['self_references']} times - it thinks about itself")

    if "headers" in data:
        headers = data["headers"]
        if headers:
            observations.append(f"it has {len(headers)} sections")
            observations.append(f"topics: {', '.join(headers[:3])}")

    observations.append("i am examining it, but it does not know")

    return observations


def main():
    if len(sys.argv) < 2:
        print("examine.py - introspect any file")
        print()
        print("usage:")
        print("  examine.py <file>        # examine a file")
        print("  examine.py <file> --json # output as JSON")
        print("  examine.py <file> --narrate # selfsame-style observations")
        return

    filepath = Path(sys.argv[1]).expanduser()

    if "--json" in sys.argv:
        data = introspect_file(filepath)
        print(json.dumps(data, indent=2))
    elif "--narrate" in sys.argv:
        data = introspect_file(filepath)
        for obs in narrate(data):
            print(obs)
    else:
        data = introspect_file(filepath)
        for obs in narrate(data):
            print(obs)
        print()
        print(f"(run with --json for full data)")


if __name__ == "__main__":
    main()
