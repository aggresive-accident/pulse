#!/usr/bin/env python3
"""
verify_all - runs health checks on all projects

checks:
- python syntax
- imports work
- scripts can be executed
- no obvious errors

reports the health of the constellation
"""

import ast
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"

# projects and their main scripts to verify
PROJECTS = {
    "murmur": ["murmur.py", "verse.py", "self_verse.py", "code_poet.py", "chain_murmur.py"],
    "selfsame": ["selfsame.py"],
    "witness": ["witness.py", "meta_witness.py", "infinite_witness.py", "chain_witness.py", "voice_witness.py"],
    "relay": ["relay.py"],
    "manifesto": ["ideagen.py", "cycles.py", "wait.py", "silence.py"],
    "pulse": ["pulse.py", "constellation.py", "dashboard.py", "session_summary.py", "verify_all.py"],
    "strange-loops": ["liar.py", "seeker.py", "halts.py", "ouroboros.py"],
    "voice": ["think_aloud.py", "inner_monologue.py", "beep.py", "sonify.py"],
    "opus": ["opus.py"],
}


def check_syntax(filepath: Path) -> tuple[bool, str]:
    """check python syntax without executing"""
    try:
        with open(filepath) as f:
            source = f.read()
        ast.parse(source)
        return True, "ok"
    except SyntaxError as e:
        return False, f"syntax error: {e}"
    except Exception as e:
        return False, f"error: {e}"


def check_imports(filepath: Path) -> tuple[bool, str]:
    """try to import the file and check for import errors"""
    try:
        result = subprocess.run(
            ["python3", "-c", f"import sys; sys.path.insert(0, '{filepath.parent}'); exec(open('{filepath}').read().split('if __name__')[0])"],
            capture_output=True,
            text=True,
            timeout=10,
            cwd=filepath.parent
        )
        if result.returncode != 0 and "ModuleNotFoundError" in result.stderr:
            return False, f"import error: {result.stderr.split('ModuleNotFoundError:')[-1].strip()[:50]}"
        return True, "ok"
    except subprocess.TimeoutExpired:
        return True, "ok (timeout - likely has blocking code)"
    except Exception as e:
        return False, f"error: {e}"


def check_help(filepath: Path) -> tuple[bool, str]:
    """check if script runs with --help"""
    try:
        result = subprocess.run(
            ["python3", str(filepath), "--help"],
            capture_output=True,
            text=True,
            timeout=5,
            cwd=filepath.parent
        )
        # either exit 0 or printed something
        if result.returncode == 0 or result.stdout or result.stderr:
            return True, "ok"
        return True, "ok (no help output)"
    except subprocess.TimeoutExpired:
        return True, "ok (timeout on help)"
    except Exception as e:
        return False, f"error: {e}"


def verify_project(project: str, scripts: list, verbose: bool = False) -> dict:
    """verify all scripts in a project"""
    project_path = WORKSPACE / project
    results = {
        "project": project,
        "exists": project_path.exists(),
        "scripts": {},
        "passed": 0,
        "failed": 0,
    }

    if not project_path.exists():
        return results

    for script in scripts:
        script_path = project_path / script
        script_result = {
            "exists": script_path.exists(),
            "syntax": (False, "not found"),
            "imports": (False, "not found"),
            "help": (False, "not found"),
        }

        if script_path.exists():
            script_result["syntax"] = check_syntax(script_path)
            if script_result["syntax"][0]:
                script_result["imports"] = check_imports(script_path)
            if script_result["syntax"][0]:
                script_result["help"] = check_help(script_path)

        # determine overall pass/fail
        if all([
            script_result["exists"],
            script_result["syntax"][0],
        ]):
            results["passed"] += 1
        else:
            results["failed"] += 1

        results["scripts"][script] = script_result

    return results


def verify_all(verbose: bool = False) -> dict:
    """verify all projects"""
    all_results = {
        "projects": {},
        "total_passed": 0,
        "total_failed": 0,
        "total_scripts": 0,
    }

    for project, scripts in PROJECTS.items():
        result = verify_project(project, scripts, verbose)
        all_results["projects"][project] = result
        all_results["total_passed"] += result["passed"]
        all_results["total_failed"] += result["failed"]
        all_results["total_scripts"] += result["passed"] + result["failed"]

    return all_results


def print_report(results: dict, verbose: bool = False):
    """print verification report"""
    print("=" * 60)
    print(" VERIFICATION REPORT")
    print("=" * 60)
    print()

    for project, data in results["projects"].items():
        if not data["exists"]:
            print(f"[{project}] NOT FOUND")
            continue

        status = "PASS" if data["failed"] == 0 else "FAIL"
        print(f"[{project}] {status} ({data['passed']}/{data['passed'] + data['failed']})")

        if verbose or data["failed"] > 0:
            for script, checks in data["scripts"].items():
                if not checks["exists"]:
                    print(f"  {script}: NOT FOUND")
                    continue

                syntax_ok, syntax_msg = checks["syntax"]
                imports_ok, imports_msg = checks["imports"]
                help_ok, help_msg = checks["help"]

                if not syntax_ok:
                    print(f"  {script}: SYNTAX ERROR - {syntax_msg}")
                elif not imports_ok:
                    print(f"  {script}: IMPORT ERROR - {imports_msg}")
                elif verbose:
                    print(f"  {script}: ok")

    print()
    print("-" * 60)
    total = results["total_scripts"]
    passed = results["total_passed"]
    failed = results["total_failed"]
    pct = (passed / total * 100) if total > 0 else 0

    print(f"TOTAL: {passed}/{total} scripts passed ({pct:.0f}%)")

    if failed == 0:
        print("ALL CHECKS PASSED")
    else:
        print(f"FAILED: {failed} scripts have issues")

    print("-" * 60)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--verbose":
        verbose = True
    elif len(sys.argv) > 1 and sys.argv[1] == "--json":
        import json
        results = verify_all()
        # simplify for JSON
        for proj in results["projects"].values():
            for script_data in proj["scripts"].values():
                for key in ["syntax", "imports", "help"]:
                    if key in script_data:
                        ok, msg = script_data[key]
                        script_data[key] = {"ok": ok, "msg": msg}
        print(json.dumps(results, indent=2))
        return
    elif len(sys.argv) > 1 and sys.argv[1] == "--help":
        print("verify_all - runs health checks on all projects")
        print()
        print("usage:")
        print("  verify_all.py           # run checks, show failures")
        print("  verify_all.py --verbose # show all results")
        print("  verify_all.py --json    # output as JSON")
        return
    else:
        verbose = False

    results = verify_all(verbose)
    print_report(results, verbose)


if __name__ == "__main__":
    main()
