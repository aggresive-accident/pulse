#!/usr/bin/env python3
"""
archive - bundle all projects into single file

preservation
all code in one place
a snapshot in time
"""

import base64
import json
import sys
import tarfile
from datetime import datetime
from io import BytesIO
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"
ARCHIVE_DIR = HOME / ".archives"


def collect_all_code() -> dict:
    """collect all code into a dictionary structure"""
    archive = {
        "timestamp": datetime.now().isoformat(),
        "projects": {},
        "stats": {
            "projects": 0,
            "files": 0,
            "lines": 0,
        },
    }

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        project_name = project_dir.name
        archive["projects"][project_name] = {"files": {}}
        archive["stats"]["projects"] += 1

        for py_file in project_dir.glob("*.py"):
            try:
                content = py_file.read_text()
                archive["projects"][project_name]["files"][py_file.name] = content
                archive["stats"]["files"] += 1
                archive["stats"]["lines"] += len(content.split('\n'))
            except:
                pass

    return archive


def create_json_archive(filename: str = None) -> Path:
    """create a JSON archive of all code"""
    archive = collect_all_code()

    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"archive_{timestamp}.json"

    ARCHIVE_DIR.mkdir(exist_ok=True)
    filepath = ARCHIVE_DIR / filename

    filepath.write_text(json.dumps(archive, indent=2))
    return filepath


def create_tar_archive(filename: str = None) -> Path:
    """create a tar.gz archive of all code"""
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"archive_{timestamp}.tar.gz"

    ARCHIVE_DIR.mkdir(exist_ok=True)
    filepath = ARCHIVE_DIR / filename

    with tarfile.open(filepath, "w:gz") as tar:
        for project_dir in WORKSPACE.iterdir():
            if not project_dir.is_dir() or project_dir.name.startswith("."):
                continue

            for py_file in project_dir.glob("*.py"):
                arcname = f"{project_dir.name}/{py_file.name}"
                tar.add(py_file, arcname=arcname)

    return filepath


def create_single_file(filename: str = None) -> Path:
    """create a single python file containing all code as strings"""
    archive = collect_all_code()

    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"archive_{timestamp}.py"

    ARCHIVE_DIR.mkdir(exist_ok=True)
    filepath = ARCHIVE_DIR / filename

    lines = []
    lines.append('#!/usr/bin/env python3')
    lines.append('"""')
    lines.append(f'Archive created: {archive["timestamp"]}')
    lines.append(f'Projects: {archive["stats"]["projects"]}')
    lines.append(f'Files: {archive["stats"]["files"]}')
    lines.append(f'Lines: {archive["stats"]["lines"]}')
    lines.append('"""')
    lines.append('')
    lines.append('ARCHIVE = {')

    for project_name, project_data in archive["projects"].items():
        lines.append(f'    "{project_name}": {{')
        for fname, content in project_data["files"].items():
            # encode content as base64 to avoid escaping issues
            encoded = base64.b64encode(content.encode()).decode()
            lines.append(f'        "{fname}": """{encoded}""",')
        lines.append('    },')

    lines.append('}')
    lines.append('')
    lines.append('def extract(project=None, filename=None):')
    lines.append('    """Extract files from archive."""')
    lines.append('    import base64')
    lines.append('    for proj, files in ARCHIVE.items():')
    lines.append('        if project and proj != project:')
    lines.append('            continue')
    lines.append('        for fname, encoded in files.items():')
    lines.append('            if filename and fname != filename:')
    lines.append('                continue')
    lines.append('            content = base64.b64decode(encoded).decode()')
    lines.append('            print(f"--- {proj}/{fname} ---")')
    lines.append('            print(content)')
    lines.append('            print()')
    lines.append('')
    lines.append('if __name__ == "__main__":')
    lines.append('    import sys')
    lines.append('    if len(sys.argv) > 1:')
    lines.append('        extract(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)')
    lines.append('    else:')
    lines.append('        print(f"Archive contains {len(ARCHIVE)} projects")')
    lines.append('        for proj, files in ARCHIVE.items():')
    lines.append('            print(f"  {proj}: {len(files)} files")')

    filepath.write_text('\n'.join(lines))
    return filepath


def list_archives() -> list:
    """list existing archives"""
    if not ARCHIVE_DIR.exists():
        return []

    archives = []
    for f in ARCHIVE_DIR.iterdir():
        if f.is_file():
            stat = f.stat()
            archives.append({
                "name": f.name,
                "size": stat.st_size,
                "created": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            })

    return sorted(archives, key=lambda x: x["created"], reverse=True)


def print_status():
    """print archive status"""
    archive = collect_all_code()

    print("=" * 60)
    print(" ARCHIVE STATUS")
    print("=" * 60)
    print()

    print(f"  timestamp: {archive['timestamp']}")
    print(f"  projects: {archive['stats']['projects']}")
    print(f"  files: {archive['stats']['files']}")
    print(f"  lines: {archive['stats']['lines']:,}")
    print()

    print("  projects:")
    for proj, data in sorted(archive["projects"].items()):
        file_count = len(data["files"])
        print(f"    {proj}: {file_count} files")
    print()

    # existing archives
    archives = list_archives()
    if archives:
        print("  existing archives:")
        for a in archives[:5]:
            size_kb = a["size"] / 1024
            print(f"    {a['name']} ({size_kb:.1f} KB)")
        if len(archives) > 5:
            print(f"    ... and {len(archives) - 5} more")


def main():
    if len(sys.argv) < 2:
        print_status()
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("archive - bundle all projects into single file")
        print()
        print("usage:")
        print("  archive.py           # show status")
        print("  archive.py --json    # create JSON archive")
        print("  archive.py --tar     # create tar.gz archive")
        print("  archive.py --single  # create single Python file")
        print("  archive.py --list    # list existing archives")
        return

    elif cmd == "--json":
        filepath = create_json_archive()
        print(f"created: {filepath}")
        print(f"size: {filepath.stat().st_size / 1024:.1f} KB")

    elif cmd == "--tar":
        filepath = create_tar_archive()
        print(f"created: {filepath}")
        print(f"size: {filepath.stat().st_size / 1024:.1f} KB")

    elif cmd == "--single":
        filepath = create_single_file()
        print(f"created: {filepath}")
        print(f"size: {filepath.stat().st_size / 1024:.1f} KB")

    elif cmd == "--list":
        archives = list_archives()
        if archives:
            print(f"archives ({len(archives)}):")
            for a in archives:
                size_kb = a["size"] / 1024
                print(f"  {a['name']:30} {size_kb:8.1f} KB  {a['created'][:19]}")
        else:
            print("no archives found")

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
