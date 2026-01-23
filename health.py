#!/usr/bin/env python3
"""
health - comprehensive system health check

is everything working?
what needs attention?
the doctor's report
"""

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"
CHAIN_STATE = HOME / ".infinite-chain" / "state.json"


def check_system() -> dict:
    """check basic system health"""
    return {
        "name": "system",
        "checks": [
            {
                "check": "python version",
                "status": "ok" if sys.version_info >= (3, 9) else "warn",
                "value": f"{sys.version_info.major}.{sys.version_info.minor}",
            },
            {
                "check": "workspace exists",
                "status": "ok" if WORKSPACE.exists() else "fail",
                "value": str(WORKSPACE),
            },
            {
                "check": "home writable",
                "status": "ok" if os.access(HOME, os.W_OK) else "fail",
                "value": str(HOME),
            },
        ],
    }


def check_git() -> dict:
    """check git health"""
    checks = []

    try:
        result = subprocess.run(
            ["git", "--version"],
            capture_output=True, text=True, timeout=5
        )
        checks.append({
            "check": "git installed",
            "status": "ok" if result.returncode == 0 else "fail",
            "value": result.stdout.strip() if result.returncode == 0 else "not found",
        })
    except:
        checks.append({
            "check": "git installed",
            "status": "fail",
            "value": "error checking",
        })

    # check repos
    repos = 0
    dirty = 0

    for project_dir in WORKSPACE.iterdir():
        if project_dir.is_dir() and (project_dir / ".git").exists():
            repos += 1
            try:
                result = subprocess.run(
                    ["git", "status", "--porcelain"],
                    cwd=project_dir, capture_output=True, text=True, timeout=5
                )
                if result.stdout.strip():
                    dirty += 1
            except:
                pass

    checks.append({
        "check": "git repos",
        "status": "ok",
        "value": f"{repos} repos ({dirty} dirty)",
    })

    return {"name": "git", "checks": checks}


def check_chain() -> dict:
    """check infinite chain health"""
    checks = []

    if CHAIN_STATE.exists():
        try:
            data = json.loads(CHAIN_STATE.read_text())

            iteration = data.get("iteration", 0)
            checks.append({
                "check": "chain iteration",
                "status": "ok",
                "value": str(iteration),
            })

            # check if chain is stalled
            last_run = data.get("last_run")
            if last_run:
                last_dt = datetime.fromisoformat(last_run)
                elapsed = (datetime.now() - last_dt).total_seconds()

                if elapsed > 3600:
                    status = "warn"
                    value = f"stalled ({elapsed/60:.0f}m ago)"
                else:
                    status = "ok"
                    value = f"active ({elapsed:.0f}s ago)"

                checks.append({
                    "check": "chain activity",
                    "status": status,
                    "value": value,
                })

            # ideas queue
            ideas = data.get("ideas", [])
            checks.append({
                "check": "ideas queue",
                "status": "ok" if ideas else "warn",
                "value": f"{len(ideas)} ideas",
            })

        except Exception as e:
            checks.append({
                "check": "chain state",
                "status": "fail",
                "value": f"error: {e}",
            })
    else:
        checks.append({
            "check": "chain state",
            "status": "warn",
            "value": "not initialized",
        })

    return {"name": "chain", "checks": checks}


def check_code() -> dict:
    """check code health"""
    checks = []

    total_files = 0
    syntax_errors = 0

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        for py_file in project_dir.glob("*.py"):
            total_files += 1
            try:
                # check syntax
                result = subprocess.run(
                    ["python3", "-m", "py_compile", str(py_file)],
                    capture_output=True, text=True, timeout=5
                )
                if result.returncode != 0:
                    syntax_errors += 1
            except:
                syntax_errors += 1

    checks.append({
        "check": "python files",
        "status": "ok",
        "value": f"{total_files} files",
    })

    checks.append({
        "check": "syntax errors",
        "status": "ok" if syntax_errors == 0 else "warn",
        "value": f"{syntax_errors} errors",
    })

    return {"name": "code", "checks": checks}


def check_storage() -> dict:
    """check storage health"""
    checks = []

    # workspace size
    total_size = 0
    for project_dir in WORKSPACE.iterdir():
        if project_dir.is_dir():
            for f in project_dir.rglob("*"):
                if f.is_file():
                    total_size += f.stat().st_size

    size_mb = total_size / (1024 * 1024)
    checks.append({
        "check": "workspace size",
        "status": "ok",
        "value": f"{size_mb:.1f} MB",
    })

    # check disk space (via df)
    try:
        result = subprocess.run(
            ["df", "-h", str(HOME)],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            if len(lines) >= 2:
                parts = lines[1].split()
                if len(parts) >= 4:
                    avail = parts[3]
                    checks.append({
                        "check": "disk available",
                        "status": "ok",
                        "value": avail,
                    })
    except:
        pass

    return {"name": "storage", "checks": checks}


def run_all_checks() -> list:
    """run all health checks"""
    return [
        check_system(),
        check_git(),
        check_chain(),
        check_code(),
        check_storage(),
    ]


def output_csv(results: list):
    """output results as CSV"""
    print("category,check,status,value")
    for category in results:
        cat_name = category["name"]
        for check in category["checks"]:
            # escape commas in values
            value = str(check["value"]).replace(",", ";")
            print(f"{cat_name},{check['check']},{check['status']},{value}")


def output_text(results: list):
    """output results as formatted text (default)"""
    print("=" * 60)
    print(" HEALTH CHECK")
    print(f" {datetime.now().isoformat(timespec='seconds')}")
    print("=" * 60)
    print()

    total_ok = 0
    total_warn = 0
    total_fail = 0

    for category in results:
        print(f"[{category['name'].upper()}]")

        for check in category["checks"]:
            status = check["status"]
            name = check["check"]
            value = check["value"]

            if status == "ok":
                icon = "+"
                total_ok += 1
            elif status == "warn":
                icon = "!"
                total_warn += 1
            else:
                icon = "x"
                total_fail += 1

            print(f"  {icon} {name:20} {value}")

        print()

    # summary
    print("-" * 60)
    total = total_ok + total_warn + total_fail
    health_pct = (total_ok / total * 100) if total > 0 else 0

    if total_fail > 0:
        status_emoji = "!"
        status_text = "NEEDS ATTENTION"
    elif total_warn > 0:
        status_emoji = "~"
        status_text = "MOSTLY HEALTHY"
    else:
        status_emoji = "+"
        status_text = "ALL HEALTHY"

    print(f" {status_emoji} {status_text} ({health_pct:.0f}% ok)")
    print(f"   {total_ok} ok, {total_warn} warnings, {total_fail} failures")


def print_health(fmt: str = "text"):
    """print health report in specified format"""
    results = run_all_checks()

    if fmt == "csv":
        output_csv(results)
    elif fmt == "json":
        output = {
            "timestamp": datetime.now().isoformat(),
            "results": results,
        }
        print(json.dumps(output, indent=2))
    else:  # text
        output_text(results)


def main():
    # check for --format flag
    fmt = "text"
    if "--format" in sys.argv:
        idx = sys.argv.index("--format")
        if idx + 1 < len(sys.argv):
            fmt = sys.argv[idx + 1]
            sys.argv.pop(idx + 1)
        sys.argv.remove("--format")

    if len(sys.argv) < 2:
        print_health(fmt)
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("health - comprehensive system health check")
        print()
        print("usage:")
        print("  health.py          # full health check")
        print("  health.py --format text|csv|json # specify output format")
        print("  health.py --verbose # detailed output")
        print("  health.py --json   # JSON output (shortcut)")
        print("  health.py --export [file] # export to JSON file")
        print("  health.py --quick  # quick summary")
        print("  health.py --summary # one-line status")
        print("  health.py --oneline # minimal one-line (ok/warn/fail)")
        return

    elif cmd == "--verbose":
        # detailed health check
        results = run_all_checks()
        print("=" * 60)
        print(" VERBOSE HEALTH CHECK")
        print(f" {datetime.now().isoformat(timespec='seconds')}")
        print("=" * 60)
        print()

        for category in results:
            print(f"[{category['name'].upper()}]")
            for check in category["checks"]:
                print(f"  {check['check']}:")
                print(f"    status: {check['status']}")
                print(f"    value: {check['value']}")
                # add extra details based on check type
                if 'git' in check['check'].lower() and 'dirty' in check.get('value', ''):
                    print("    note: uncommitted changes detected")
                if check['status'] == 'warn':
                    print("    action: may need attention")
                if check['status'] == 'fail':
                    print("    action: requires immediate attention")
            print()
        return

    elif cmd == "--json":
        results = run_all_checks()
        output = {
            "timestamp": datetime.now().isoformat(),
            "results": results,
        }
        print(json.dumps(output, indent=2))

    elif cmd == "--quick":
        results = run_all_checks()
        ok = sum(1 for cat in results for c in cat["checks"] if c["status"] == "ok")
        warn = sum(1 for cat in results for c in cat["checks"] if c["status"] == "warn")
        fail = sum(1 for cat in results for c in cat["checks"] if c["status"] == "fail")

        if fail > 0:
            print(f"! {ok} ok, {warn} warn, {fail} FAIL")
        elif warn > 0:
            print(f"~ {ok} ok, {warn} warn")
        else:
            print(f"✓ {ok} ok - all healthy")

    elif cmd == "--export":
        # export health report to file
        results = run_all_checks()

        ok = sum(1 for cat in results for c in cat["checks"] if c["status"] == "ok")
        warn = sum(1 for cat in results for c in cat["checks"] if c["status"] == "warn")
        fail = sum(1 for cat in results for c in cat["checks"] if c["status"] == "fail")

        output = {
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "ok": ok,
                "warnings": warn,
                "failures": fail,
                "status": "healthy" if fail == 0 and warn == 0 else "degraded" if fail == 0 else "unhealthy",
            },
            "results": results,
        }

        # determine output file
        if len(sys.argv) > 2:
            out_path = Path(sys.argv[2])
        else:
            out_dir = HOME / "outputs"
            out_dir.mkdir(exist_ok=True)
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            out_path = out_dir / f"health_{ts}.json"

        out_path.write_text(json.dumps(output, indent=2))
        print(f"exported to: {out_path}")
        print(f"status: {output['summary']['status']} ({ok} ok, {warn} warn, {fail} fail)")

    elif cmd == "--summary":
        # one-line summary with key stats
        results = run_all_checks()

        # extract key values
        repos = 0
        files = 0
        chain_iter = 0
        ideas = 0

        for cat in results:
            for check in cat["checks"]:
                val = str(check.get("value", ""))
                check_name = check["check"].lower()

                if "git repos" in check_name:
                    try:
                        repos = int(val.split()[0])
                    except:
                        pass
                elif "python files" in check_name:
                    try:
                        files = int(val.split()[0])
                    except:
                        pass
                elif check_name == "chain iteration":
                    try:
                        chain_iter = int(val)
                    except:
                        pass
                elif "ideas queue" in check_name:
                    try:
                        ideas = int(val.split()[0])
                    except:
                        pass

        ok = sum(1 for cat in results for c in cat["checks"] if c["status"] == "ok")
        fail = sum(1 for cat in results for c in cat["checks"] if c["status"] == "fail")

        if fail > 0:
            status = "WARN"
        else:
            status = "OK"

        print(f"{status}: {repos} repos | {files} files | iteration {chain_iter} | {ideas} ideas")

    elif cmd == "--oneline":
        # minimal single-line status
        results = run_all_checks()
        ok = sum(1 for cat in results for c in cat["checks"] if c["status"] == "ok")
        warn = sum(1 for cat in results for c in cat["checks"] if c["status"] == "warn")
        fail = sum(1 for cat in results for c in cat["checks"] if c["status"] == "fail")

        if fail > 0:
            print(f"FAIL({ok}/{warn}/{fail})")
        elif warn > 0:
            print(f"WARN({ok}/{warn}/{fail})")
        else:
            print(f"OK({ok}/{warn}/{fail})")

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
