#!/usr/bin/env python3
"""
bundle - package workspace for sharing

wrap it up
prepare for transport
everything in one place
"""

import json
import shutil
import sys
import tarfile
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"
BUNDLE_DIR = HOME / ".bundles"


def get_bundle_manifest() -> dict:
    """create manifest of what will be bundled"""
    manifest = {
        "timestamp": datetime.now().isoformat(),
        "projects": {},
        "totals": {
            "projects": 0,
            "files": 0,
            "lines": 0,
        }
    }

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        py_files = list(project_dir.glob("*.py"))
        if not py_files:
            continue

        lines = 0
        for py_file in py_files:
            try:
                lines += len(py_file.read_text().split('\n'))
            except:
                pass

        manifest["projects"][project_dir.name] = {
            "files": len(py_files),
            "lines": lines,
        }

        manifest["totals"]["projects"] += 1
        manifest["totals"]["files"] += len(py_files)
        manifest["totals"]["lines"] += lines

    return manifest


def create_bundle(name: str = None, include_git: bool = False) -> Path:
    """create a bundle tarball of the workspace"""
    BUNDLE_DIR.mkdir(exist_ok=True)

    if not name:
        name = datetime.now().strftime("bundle_%Y%m%d_%H%M%S")

    bundle_path = BUNDLE_DIR / f"{name}.tar.gz"

    # create manifest
    manifest = get_bundle_manifest()

    with tarfile.open(bundle_path, "w:gz") as tar:
        # add manifest
        manifest_content = json.dumps(manifest, indent=2)
        manifest_file = BUNDLE_DIR / "manifest.json"
        manifest_file.write_text(manifest_content)
        tar.add(manifest_file, arcname="manifest.json")
        manifest_file.unlink()

        # add projects
        for project_dir in WORKSPACE.iterdir():
            if not project_dir.is_dir() or project_dir.name.startswith("."):
                continue

            for py_file in project_dir.glob("*.py"):
                arcname = f"{project_dir.name}/{py_file.name}"
                tar.add(py_file, arcname=arcname)

            # optionally include .git
            if include_git and (project_dir / ".git").exists():
                tar.add(project_dir / ".git", arcname=f"{project_dir.name}/.git")

    return bundle_path


def list_bundles():
    """list existing bundles"""
    if not BUNDLE_DIR.exists():
        print("no bundles directory")
        return

    bundles = sorted(BUNDLE_DIR.glob("*.tar.gz"), reverse=True)

    if not bundles:
        print("no bundles found")
        return

    print("bundles:")
    for bundle in bundles:
        size_mb = bundle.stat().st_size / (1024 * 1024)
        mtime = datetime.fromtimestamp(bundle.stat().st_mtime).isoformat()[:19]
        print(f"  {bundle.name}")
        print(f"    size: {size_mb:.2f} MB")
        print(f"    created: {mtime}")
        print()


def inspect_bundle(bundle_path: Path):
    """inspect contents of a bundle"""
    if not bundle_path.exists():
        print(f"bundle not found: {bundle_path}")
        return

    with tarfile.open(bundle_path, "r:gz") as tar:
        # try to get manifest
        try:
            manifest_file = tar.extractfile("manifest.json")
            if manifest_file:
                manifest = json.loads(manifest_file.read().decode())
                print("bundle contents:")
                print(f"  created: {manifest.get('timestamp', '?')[:19]}")
                print()

                totals = manifest.get("totals", {})
                print(f"  {totals.get('projects', '?')} projects")
                print(f"  {totals.get('files', '?')} files")
                print(f"  {totals.get('lines', '?')} lines")
                print()

                print("  projects:")
                for proj, data in manifest.get("projects", {}).items():
                    print(f"    {proj}: {data.get('files', '?')} files, {data.get('lines', '?')} lines")
                return
        except:
            pass

        # fallback to listing files
        print("files in bundle:")
        for member in tar.getmembers()[:20]:
            print(f"  {member.name}")
        if len(tar.getmembers()) > 20:
            print(f"  ... and {len(tar.getmembers()) - 20} more")


def extract_bundle(bundle_path: Path, dest: Path = None):
    """extract a bundle to a destination"""
    if not bundle_path.exists():
        print(f"bundle not found: {bundle_path}")
        return

    if dest is None:
        dest = Path.cwd() / bundle_path.stem

    dest.mkdir(parents=True, exist_ok=True)

    with tarfile.open(bundle_path, "r:gz") as tar:
        tar.extractall(dest)

    print(f"extracted to: {dest}")


def main():
    if len(sys.argv) < 2:
        manifest = get_bundle_manifest()
        print("bundle - package workspace for sharing")
        print()
        print(f"workspace has {manifest['totals']['projects']} projects")
        print(f"  {manifest['totals']['files']} files")
        print(f"  {manifest['totals']['lines']} lines")
        print()
        print("usage: bundle.py create [name]")
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("bundle - package workspace for sharing")
        print()
        print("usage:")
        print("  bundle.py create [name]   # create bundle")
        print("  bundle.py create --git    # include git history")
        print("  bundle.py list            # list bundles")
        print("  bundle.py inspect <file>  # inspect bundle")
        print("  bundle.py extract <file>  # extract bundle")
        return

    elif cmd == "create":
        name = None
        include_git = "--git" in sys.argv

        for arg in sys.argv[2:]:
            if not arg.startswith("--"):
                name = arg
                break

        path = create_bundle(name, include_git)
        size_mb = path.stat().st_size / (1024 * 1024)
        print(f"created: {path}")
        print(f"size: {size_mb:.2f} MB")

    elif cmd == "list":
        list_bundles()

    elif cmd == "inspect":
        if len(sys.argv) < 3:
            print("usage: bundle.py inspect <file>")
            return
        inspect_bundle(Path(sys.argv[2]))

    elif cmd == "extract":
        if len(sys.argv) < 3:
            print("usage: bundle.py extract <file> [dest]")
            return
        bundle = Path(sys.argv[2])
        dest = Path(sys.argv[3]) if len(sys.argv) > 3 else None
        extract_bundle(bundle, dest)

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
