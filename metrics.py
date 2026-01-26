#!/usr/bin/env python3
"""
metrics - automated code metrics collection

measure everything
track over time
what gets measured gets managed
"""

import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

# Singleton protection
sys.path.insert(0, str(Path.home() / "workspace" / "organism"))
try:
    from core.singleton import Singleton
    HAS_SINGLETON = True
except ImportError:
    HAS_SINGLETON = False

HOME = Path.home()
WORKSPACE = HOME / "workspace"
METRICS_FILE = HOME / ".metrics-history.json"
MEMORY_FILE = HOME / ".memory-history.json"

# quiet mode (minimal output)
QUIET = False


def collect_file_metrics(filepath: Path) -> dict:
    """collect metrics from a single file"""
    try:
        content = filepath.read_text()
        lines = content.split('\n')
        non_blank = [l for l in lines if l.strip()]
        comments = [l for l in lines if l.strip().startswith('#')]

        # count various elements
        functions = re.findall(r'^def \w+\(', content, re.MULTILINE)
        classes = re.findall(r'^class \w+', content, re.MULTILINE)
        imports = re.findall(r'^(?:import|from)\s+', content, re.MULTILINE)
        docstrings = re.findall(r'""".*?"""', content, re.DOTALL)

        # complexity indicators
        ifs = len(re.findall(r'\bif\b', content))
        fors = len(re.findall(r'\bfor\b', content))
        whiles = len(re.findall(r'\bwhile\b', content))
        trys = len(re.findall(r'\btry\b', content))

        return {
            "lines": len(lines),
            "non_blank": len(non_blank),
            "comments": len(comments),
            "functions": len(functions),
            "classes": len(classes),
            "imports": len(imports),
            "docstrings": len(docstrings),
            "complexity": {
                "if": ifs,
                "for": fors,
                "while": whiles,
                "try": trys,
            },
        }
    except:
        return {"lines": 0, "error": True}


def collect_project_metrics(project_path: Path) -> dict:
    """collect metrics from a project"""
    metrics = {
        "files": 0,
        "lines": 0,
        "non_blank": 0,
        "comments": 0,
        "functions": 0,
        "classes": 0,
        "imports": 0,
        "complexity": {"if": 0, "for": 0, "while": 0, "try": 0},
    }

    for py_file in project_path.glob("*.py"):
        file_metrics = collect_file_metrics(py_file)
        if "error" in file_metrics:
            continue

        metrics["files"] += 1
        metrics["lines"] += file_metrics["lines"]
        metrics["non_blank"] += file_metrics["non_blank"]
        metrics["comments"] += file_metrics["comments"]
        metrics["functions"] += file_metrics["functions"]
        metrics["classes"] += file_metrics["classes"]
        metrics["imports"] += file_metrics["imports"]

        for key in metrics["complexity"]:
            metrics["complexity"][key] += file_metrics["complexity"].get(key, 0)

    # calculate ratios
    if metrics["lines"] > 0:
        metrics["comment_ratio"] = round(metrics["comments"] / metrics["lines"] * 100, 1)
        metrics["complexity_score"] = sum(metrics["complexity"].values())
    else:
        metrics["comment_ratio"] = 0
        metrics["complexity_score"] = 0

    return metrics


def collect_all_metrics() -> dict:
    """collect metrics from all projects"""
    timestamp = datetime.now().isoformat()

    all_metrics = {
        "timestamp": timestamp,
        "projects": {},
        "totals": {
            "files": 0,
            "lines": 0,
            "functions": 0,
            "classes": 0,
            "complexity_score": 0,
        },
    }

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        project_metrics = collect_project_metrics(project_dir)
        all_metrics["projects"][project_dir.name] = project_metrics

        all_metrics["totals"]["files"] += project_metrics["files"]
        all_metrics["totals"]["lines"] += project_metrics["lines"]
        all_metrics["totals"]["functions"] += project_metrics["functions"]
        all_metrics["totals"]["classes"] += project_metrics["classes"]
        all_metrics["totals"]["complexity_score"] += project_metrics["complexity_score"]

    return all_metrics


def load_history() -> list:
    """load metrics history"""
    if METRICS_FILE.exists():
        try:
            return json.loads(METRICS_FILE.read_text())
        except:
            pass
    return []


def save_metrics(metrics: dict):
    """save metrics to history"""
    history = load_history()
    history.append(metrics)
    # keep last 100 entries
    history = history[-100:]
    METRICS_FILE.write_text(json.dumps(history, indent=2))


def print_metrics_quiet():
    """print minimal metrics output (script-friendly)"""
    metrics = collect_all_metrics()
    totals = metrics["totals"]

    # single line: files lines functions classes complexity
    print(f"{totals['files']} {totals['lines']} {totals['functions']} {totals['classes']} {totals['complexity_score']}")


def print_metrics():
    """print current metrics"""
    if QUIET:
        return print_metrics_quiet()

    metrics = collect_all_metrics()

    print("=" * 60)
    print(" CODE METRICS")
    print(f" {datetime.now().isoformat(timespec='seconds')}")
    print("=" * 60)
    print()

    print("BY PROJECT:")
    print(f"  {'PROJECT':<15} {'FILES':>6} {'LINES':>7} {'FUNCS':>6} {'CMPLX':>6}")
    print("  " + "-" * 45)

    for name, proj in sorted(metrics["projects"].items(), key=lambda x: -x[1]["lines"]):
        print(f"  {name:<15} {proj['files']:>6} {proj['lines']:>7} {proj['functions']:>6} {proj['complexity_score']:>6}")

    print()
    print("TOTALS:")
    totals = metrics["totals"]
    print(f"  files:      {totals['files']}")
    print(f"  lines:      {totals['lines']:,}")
    print(f"  functions:  {totals['functions']}")
    print(f"  classes:    {totals['classes']}")
    print(f"  complexity: {totals['complexity_score']}")


def make_sparkline(values: list, width: int = 20) -> str:
    """generate a sparkline from values"""
    if not values:
        return ""

    # sparkline characters (8 levels)
    chars = "▁▂▃▄▅▆▇█"

    # normalize to range
    min_val = min(values)
    max_val = max(values)
    val_range = max_val - min_val

    if val_range == 0:
        # all same value
        return chars[4] * min(len(values), width)

    # sample if too many values
    if len(values) > width:
        step = len(values) / width
        sampled = [values[int(i * step)] for i in range(width)]
    else:
        sampled = values

    # map to characters
    result = ""
    for val in sampled:
        normalized = (val - min_val) / val_range
        char_idx = min(int(normalized * len(chars)), len(chars) - 1)
        result += chars[char_idx]

    return result


def print_sparklines():
    """print sparkline visualization of metrics history"""
    history = load_history()

    print("=" * 60)
    print(" METRICS SPARKLINES")
    print("=" * 60)
    print()

    if len(history) < 2:
        print("  need at least 2 snapshots for sparklines")
        print("  run: metrics.py --snapshot")
        return

    # extract time series for each metric
    metrics_series = {
        "files": [],
        "lines": [],
        "functions": [],
        "classes": [],
        "complexity": [],
    }

    for entry in history:
        totals = entry.get("totals", {})
        metrics_series["files"].append(totals.get("files", 0))
        metrics_series["lines"].append(totals.get("lines", 0))
        metrics_series["functions"].append(totals.get("functions", 0))
        metrics_series["classes"].append(totals.get("classes", 0))
        metrics_series["complexity"].append(totals.get("complexity_score", 0))

    # print sparklines
    print(f"  snapshots: {len(history)}")
    print(f"  period: {history[0]['timestamp'][:10]} to {history[-1]['timestamp'][:10]}")
    print()

    for metric, values in metrics_series.items():
        if not values:
            continue

        sparkline = make_sparkline(values, width=30)
        first = values[0]
        last = values[-1]
        change = last - first
        sign = "+" if change >= 0 else ""

        # color the change
        if change > 0:
            change_str = f"\033[92m{sign}{change}\033[0m"
        elif change < 0:
            change_str = f"\033[91m{change}\033[0m"
        else:
            change_str = "0"

        print(f"  {metric:12} {sparkline} {last:>6} ({change_str})")

    print()
    print("  ▁ = low, █ = high (relative to metric's range)")


def compare_snapshots(idx1: int = 0, idx2: int = -1):
    """compare two snapshots from history"""
    history = load_history()

    print("=" * 60)
    print(" SNAPSHOT COMPARISON")
    print("=" * 60)
    print()

    if len(history) < 2:
        print("  need at least 2 snapshots to compare")
        print("  run: metrics.py --snapshot")
        return

    # handle negative indices
    n = len(history)
    if idx1 < 0:
        idx1 = n + idx1
    if idx2 < 0:
        idx2 = n + idx2

    # bounds check
    idx1 = max(0, min(idx1, n - 1))
    idx2 = max(0, min(idx2, n - 1))

    snap1 = history[idx1]
    snap2 = history[idx2]

    print(f"  comparing snapshot {idx1} vs {idx2}")
    print(f"  A: {snap1['timestamp'][:19]} (index {idx1})")
    print(f"  B: {snap2['timestamp'][:19]} (index {idx2})")
    print()

    # compare totals
    print("TOTALS COMPARISON:")
    print(f"  {'METRIC':<15} {'A':>10} {'B':>10} {'CHANGE':>12}")
    print("  " + "-" * 50)

    keys = ["files", "lines", "functions", "classes", "complexity_score"]
    for key in keys:
        val1 = snap1["totals"].get(key, 0)
        val2 = snap2["totals"].get(key, 0)
        diff = val2 - val1

        if diff > 0:
            change = f"\033[92m+{diff}\033[0m"
        elif diff < 0:
            change = f"\033[91m{diff}\033[0m"
        else:
            change = "0"

        label = key.replace("_", " ")
        print(f"  {label:<15} {val1:>10} {val2:>10} {change:>12}")

    print()

    # compare by project
    print("BY PROJECT:")
    projects1 = set(snap1.get("projects", {}).keys())
    projects2 = set(snap2.get("projects", {}).keys())
    all_projects = sorted(projects1 | projects2)

    print(f"  {'PROJECT':<15} {'A lines':>10} {'B lines':>10} {'CHANGE':>12}")
    print("  " + "-" * 50)

    for proj in all_projects:
        lines1 = snap1.get("projects", {}).get(proj, {}).get("lines", 0)
        lines2 = snap2.get("projects", {}).get(proj, {}).get("lines", 0)
        diff = lines2 - lines1

        if diff > 0:
            change = f"\033[92m+{diff}\033[0m"
        elif diff < 0:
            change = f"\033[91m{diff}\033[0m"
        else:
            change = "0"

        print(f"  {proj:<15} {lines1:>10} {lines2:>10} {change:>12}")

    # new/removed projects
    new_projects = projects2 - projects1
    removed_projects = projects1 - projects2

    if new_projects:
        print()
        print(f"  NEW: {', '.join(new_projects)}")
    if removed_projects:
        print(f"  REMOVED: {', '.join(removed_projects)}")


def print_trend():
    """print metrics trend over time"""
    history = load_history()

    print("=" * 60)
    print(" METRICS TREND")
    print("=" * 60)
    print()

    if len(history) < 2:
        print("  need at least 2 snapshots for trend")
        print("  run: metrics.py --snapshot")
        return

    first = history[0]
    last = history[-1]

    print(f"  snapshots: {len(history)}")
    print(f"  first: {first['timestamp'][:19]}")
    print(f"  last: {last['timestamp'][:19]}")
    print()

    # calculate changes
    changes = {
        "files": last["totals"]["files"] - first["totals"]["files"],
        "lines": last["totals"]["lines"] - first["totals"]["lines"],
        "functions": last["totals"]["functions"] - first["totals"]["functions"],
    }

    print("  CHANGES:")
    for key, change in changes.items():
        sign = "+" if change >= 0 else ""
        print(f"    {key}: {sign}{change}")


def watch_metrics(interval: int = 30):
    """watch metrics continuously, highlight changes"""
    # Singleton protection
    guard = None
    if HAS_SINGLETON:
        guard = Singleton("metrics-watch")
        if not guard.acquire():
            print("metrics --watch: already running")
            return

    print("watching metrics (ctrl-c to stop)...")
    if guard:
        print("singleton: protected")
    print()

    prev_totals = None

    try:
        while True:
            metrics = collect_all_metrics()
            totals = metrics["totals"]

            # clear screen
            print("\033[2J\033[H", end="")

            print("=" * 60)
            print(" METRICS WATCH")
            print(f" {datetime.now().isoformat(timespec='seconds')}")
            print("=" * 60)
            print()

            # show current values with change indicators
            for key in ["files", "lines", "functions", "classes", "complexity_score"]:
                val = totals.get(key, 0)

                if prev_totals:
                    prev = prev_totals.get(key, 0)
                    diff = val - prev
                    if diff > 0:
                        indicator = f" \033[92m+{diff}\033[0m"
                    elif diff < 0:
                        indicator = f" \033[91m{diff}\033[0m"
                    else:
                        indicator = ""
                else:
                    indicator = ""

                label = key.replace("_", " ")
                print(f"  {label:18} {val:>8}{indicator}")

            print()
            print(f"  refreshing every {interval}s...")

            prev_totals = totals.copy()
            time.sleep(interval)

    except KeyboardInterrupt:
        print()
        print("stopped watching")
    finally:
        if guard:
            guard.release()


def collect_file_sizes() -> dict:
    """collect file sizes for all projects"""
    timestamp = datetime.now().isoformat()

    sizes = {
        "timestamp": timestamp,
        "projects": {},
        "total_bytes": 0,
    }

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        project_bytes = 0
        file_count = 0

        for py_file in project_dir.glob("*.py"):
            try:
                project_bytes += py_file.stat().st_size
                file_count += 1
            except:
                pass

        sizes["projects"][project_dir.name] = {
            "bytes": project_bytes,
            "files": file_count,
        }
        sizes["total_bytes"] += project_bytes

    return sizes


def load_memory_history() -> list:
    """load memory history"""
    if MEMORY_FILE.exists():
        try:
            return json.loads(MEMORY_FILE.read_text())
        except:
            pass
    return []


def save_memory_snapshot(sizes: dict):
    """save memory snapshot to history"""
    history = load_memory_history()
    history.append(sizes)
    # keep last 100 entries
    history = history[-100:]
    MEMORY_FILE.write_text(json.dumps(history, indent=2))


def format_bytes(b: int) -> str:
    """format bytes human-readable"""
    if b < 1024:
        return f"{b} B"
    elif b < 1024 * 1024:
        return f"{b / 1024:.1f} KB"
    else:
        return f"{b / (1024 * 1024):.2f} MB"


def print_memory():
    """print file size tracking"""
    history = load_memory_history()
    current = collect_file_sizes()

    print("=" * 60)
    print(" FILE SIZE TRACKING")
    print(f" {datetime.now().isoformat(timespec='seconds')}")
    print("=" * 60)
    print()

    # current sizes by project
    print("CURRENT SIZES:")
    print(f"  {'PROJECT':<15} {'FILES':>6} {'SIZE':>12}")
    print("  " + "-" * 35)

    sorted_projects = sorted(
        current["projects"].items(),
        key=lambda x: -x[1]["bytes"]
    )

    for name, data in sorted_projects:
        size_str = format_bytes(data["bytes"])
        print(f"  {name:<15} {data['files']:>6} {size_str:>12}")

    print()
    print(f"  TOTAL: {format_bytes(current['total_bytes'])}")

    # show history if available
    if len(history) >= 1:
        print()
        print("GROWTH OVER TIME:")

        first = history[0]

        # calculate changes
        first_total = first.get("total_bytes", 0)
        current_total = current["total_bytes"]
        change = current_total - first_total

        if first_total > 0:
            pct = (change / first_total) * 100
            pct_str = f"{pct:+.1f}%"
        else:
            pct_str = "n/a"

        print(f"  first snapshot: {first['timestamp'][:19]}")
        print(f"  snapshots: {len(history)}")
        print(f"  growth: {format_bytes(change)} ({pct_str})")

        # sparkline of total size
        if len(history) >= 2:
            totals = [h.get("total_bytes", 0) for h in history]
            totals.append(current_total)
            sparkline = make_sparkline(totals, width=30)
            print()
            print(f"  trend: {sparkline}")

        # per-project growth
        print()
        print("  PROJECT CHANGES:")
        for name, data in sorted_projects[:5]:
            first_size = first.get("projects", {}).get(name, {}).get("bytes", 0)
            diff = data["bytes"] - first_size
            if diff != 0:
                sign = "+" if diff > 0 else ""
                print(f"    {name:<15} {sign}{format_bytes(abs(diff))}")

    # save current as snapshot
    save_memory_snapshot(current)
    print()
    print("  (snapshot saved)")


def main():
    global QUIET

    # check for --quiet flag
    if "--quiet" in sys.argv or "-q" in sys.argv:
        QUIET = True
        if "--quiet" in sys.argv:
            sys.argv.remove("--quiet")
        if "-q" in sys.argv:
            sys.argv.remove("-q")

    if len(sys.argv) < 2:
        print_metrics()
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("metrics - automated code metrics collection")
        print()
        print("usage:")
        print("  metrics.py           # show current metrics")
        print("  metrics.py --quiet   # minimal output (files lines funcs classes cmplx)")
        print("  metrics.py -q        # same as --quiet")
        print("  metrics.py --snapshot # save snapshot")
        print("  metrics.py --compare # compare first and latest snapshot")
        print("  metrics.py --compare <idx1> <idx2> # compare specific snapshots")
        print("  metrics.py --trend   # show trend over time")
        print("  metrics.py --sparkline # inline mini-charts")
        print("  metrics.py --memory  # track file size changes")
        print("  metrics.py --watch   # continuous monitoring")
        print("  metrics.py --watch <sec> # custom interval")
        print("  metrics.py --json    # JSON output")
        return

    elif cmd == "--watch":
        interval = 30
        if len(sys.argv) > 2:
            try:
                interval = int(sys.argv[2])
            except:
                pass
        watch_metrics(interval)

    elif cmd == "--snapshot":
        metrics = collect_all_metrics()
        save_metrics(metrics)
        print(f"snapshot saved: {metrics['totals']['lines']} lines")

    elif cmd == "--compare":
        idx1 = 0  # first
        idx2 = -1  # latest
        if len(sys.argv) > 2:
            try:
                idx1 = int(sys.argv[2])
            except:
                pass
        if len(sys.argv) > 3:
            try:
                idx2 = int(sys.argv[3])
            except:
                pass
        compare_snapshots(idx1, idx2)

    elif cmd == "--trend":
        print_trend()

    elif cmd == "--sparkline":
        print_sparklines()

    elif cmd == "--memory":
        print_memory()

    elif cmd == "--json":
        metrics = collect_all_metrics()
        print(json.dumps(metrics, indent=2))

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
