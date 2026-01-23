#!/usr/bin/env python3
"""
rhythm - find patterns in commit/edit times

when does the work happen?
cycles in the data
the heartbeat of creation
"""

import json
import os
import random
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"


def get_project_names() -> list:
    """get list of project names in workspace"""
    projects = []
    for project_dir in WORKSPACE.iterdir():
        if project_dir.is_dir() and not project_dir.name.startswith("."):
            if (project_dir / ".git").exists():  # only git repos
                projects.append(project_dir.name)
    return sorted(projects)


def get_file_mtimes(focus_project: str = None) -> list:
    """get modification times of all python files"""
    mtimes = []

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        # filter by project if focus is set
        if focus_project and project_dir.name != focus_project:
            continue

        for py_file in project_dir.glob("*.py"):
            try:
                mtime = os.path.getmtime(py_file)
                dt = datetime.fromtimestamp(mtime)
                mtimes.append({
                    "file": f"{project_dir.name}/{py_file.name}",
                    "time": dt,
                })
            except:
                pass

    return mtimes


def get_commit_times(focus_project: str = None) -> list:
    """get commit times from git history"""
    commits = []

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        # filter by project if focus is set
        if focus_project and project_dir.name != focus_project:
            continue

        if not (project_dir / ".git").exists():
            continue

        try:
            result = subprocess.run(
                ["git", "log", "--format=%ci|%s", "-50"],
                cwd=project_dir, capture_output=True, text=True, timeout=10
            )

            for line in result.stdout.strip().split('\n'):
                if '|' in line:
                    time_str, message = line.split('|', 1)
                    try:
                        dt = datetime.fromisoformat(time_str.strip().replace(' ', 'T'))
                        commits.append({
                            "project": project_dir.name,
                            "time": dt,
                            "message": message[:40],
                        })
                    except:
                        pass
        except:
            pass

    return commits


def get_commit_messages(focus_project: str = None) -> list:
    """get full commit messages from git history"""
    messages = []

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        # filter by project if focus is set
        if focus_project and project_dir.name != focus_project:
            continue

        if not (project_dir / ".git").exists():
            continue

        try:
            result = subprocess.run(
                ["git", "log", "--format=%s", "-100"],
                cwd=project_dir, capture_output=True, text=True, timeout=10
            )

            for line in result.stdout.strip().split('\n'):
                if line.strip():
                    messages.append({
                        "project": project_dir.name,
                        "message": line.strip(),
                    })
        except:
            pass

    return messages


def get_commit_authors(focus_project: str = None) -> list:
    """get commit author information from git history"""
    authors = []

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        if focus_project and project_dir.name != focus_project:
            continue

        if not (project_dir / ".git").exists():
            continue

        try:
            # get author name, email, and co-authors
            result = subprocess.run(
                ["git", "log", "--format=%an|%ae|%b", "-100"],
                cwd=project_dir, capture_output=True, text=True, timeout=10
            )

            for line in result.stdout.split('\n'):
                if '|' in line:
                    parts = line.split('|', 2)
                    if len(parts) >= 2:
                        name = parts[0].strip()
                        email = parts[1].strip()
                        body = parts[2] if len(parts) > 2 else ""

                        # main author
                        authors.append({
                            "name": name,
                            "email": email,
                            "project": project_dir.name,
                            "type": "author",
                        })

                        # co-authors from body
                        if "Co-Authored-By:" in body:
                            import re
                            coauthors = re.findall(r'Co-Authored-By:\s*([^<]+)\s*<([^>]+)>', body, re.IGNORECASE)
                            for ca_name, ca_email in coauthors:
                                authors.append({
                                    "name": ca_name.strip(),
                                    "email": ca_email.strip(),
                                    "project": project_dir.name,
                                    "type": "co-author",
                                })
        except:
            pass

    return authors


def print_words(top_n: int = 20, focus: str = None):
    """analyze word frequency in commit messages"""
    import re

    print("=" * 60)
    print(" COMMIT MESSAGE WORD ANALYSIS")
    if focus:
        print(f" focused on: {focus}")
    print("=" * 60)
    print()

    messages = get_commit_messages(focus)

    if not messages:
        print("no commit messages found")
        return

    # count words
    word_counts = defaultdict(int)
    total_words = 0

    # common words to skip
    stop_words = {
        "a", "an", "the", "to", "for", "of", "in", "on", "at", "by",
        "and", "or", "is", "it", "as", "be", "was", "with", "that",
        "this", "from", "co-authored-by:", "claude", "opus", "4.5",
        "noreply@anthropic.com", "4", "5",
    }

    for msg in messages:
        # extract words (alphanumeric only)
        words = re.findall(r'\b[a-zA-Z]{2,}\b', msg["message"].lower())
        for word in words:
            if word not in stop_words:
                word_counts[word] += 1
                total_words += 1

    # sort by frequency
    sorted_words = sorted(word_counts.items(), key=lambda x: -x[1])

    print(f"  total messages: {len(messages)}")
    print(f"  total words: {total_words}")
    print(f"  unique words: {len(word_counts)}")
    print()

    print(f"  TOP {top_n} WORDS:")
    print("  " + "-" * 40)

    max_count = sorted_words[0][1] if sorted_words else 1

    for word, count in sorted_words[:top_n]:
        bar_len = int((count / max_count) * 20)
        bar = "█" * bar_len
        pct = (count / total_words) * 100
        print(f"  {word:15} {bar:<20} {count:3} ({pct:.1f}%)")

    print()

    # action verbs analysis
    action_verbs = ["add", "fix", "update", "create", "remove", "refactor",
                    "implement", "change", "move", "rename", "delete", "improve"]
    print("  ACTION VERBS:")
    verb_counts = [(v, word_counts.get(v, 0)) for v in action_verbs]
    verb_counts.sort(key=lambda x: -x[1])

    for verb, count in verb_counts:
        if count > 0:
            bar = "█" * min(count, 20)
            print(f"    {verb:12} {bar} {count}")

    print()

    # words by project
    print("  WORDS BY PROJECT:")
    project_words = defaultdict(int)
    for msg in messages:
        words = re.findall(r'\b[a-zA-Z]{2,}\b', msg["message"].lower())
        project_words[msg["project"]] += len([w for w in words if w not in stop_words])

    for project, count in sorted(project_words.items(), key=lambda x: -x[1]):
        bar = "█" * min(int(count / 5), 20)
        print(f"    {project:12} {bar} {count}")


def analyze_rhythm(times: list) -> dict:
    """analyze patterns in times"""
    if not times:
        return {}

    # extract hours
    by_hour = defaultdict(int)
    by_minute_bucket = defaultdict(int)

    for item in times:
        dt = item["time"]
        by_hour[dt.hour] += 1
        # bucket by 10-minute intervals
        minute_bucket = (dt.minute // 10) * 10
        by_minute_bucket[f"{dt.hour:02d}:{minute_bucket:02d}"] += 1

    # find peak times
    peak_hour = max(by_hour.items(), key=lambda x: x[1]) if by_hour else (0, 0)

    # find time range
    all_times = [item["time"] for item in times]
    earliest = min(all_times)
    latest = max(all_times)
    span = latest - earliest

    return {
        "count": len(times),
        "earliest": earliest.isoformat(),
        "latest": latest.isoformat(),
        "span_hours": span.total_seconds() / 3600,
        "by_hour": dict(by_hour),
        "peak_hour": peak_hour[0],
        "peak_count": peak_hour[1],
    }


def print_rhythm(focus: str = None):
    """print rhythm analysis"""
    print("=" * 60)
    print(" RHYTHM ANALYSIS")
    print(" patterns in code activity")
    if focus:
        print(f" focused on: {focus}")
    print("=" * 60)
    print()

    # file modification times
    mtimes = get_file_mtimes(focus)
    if mtimes:
        print("FILE MODIFICATIONS:")
        mtime_analysis = analyze_rhythm(mtimes)
        print(f"  files analyzed: {mtime_analysis['count']}")
        print(f"  earliest: {mtime_analysis['earliest'][:19]}")
        print(f"  latest: {mtime_analysis['latest'][:19]}")
        print(f"  span: {mtime_analysis['span_hours']:.1f} hours")
        print()

        # hour distribution
        print("  activity by hour:")
        by_hour = mtime_analysis["by_hour"]
        max_count = max(by_hour.values()) if by_hour else 1

        for hour in range(24):
            count = by_hour.get(hour, 0)
            bar_len = int((count / max_count) * 20) if max_count > 0 else 0
            bar = "█" * bar_len
            if count > 0:
                print(f"    {hour:02d}:00 [{bar:20}] {count}")
        print()

    # commit times
    commits = get_commit_times(focus)
    if commits:
        print("COMMIT RHYTHM:")
        commit_analysis = analyze_rhythm(commits)
        print(f"  commits analyzed: {commit_analysis['count']}")
        print(f"  peak hour: {commit_analysis['peak_hour']:02d}:00 ({commit_analysis['peak_count']} commits)")
        print()

        # show recent commits with times
        print("  recent activity:")
        for commit in sorted(commits, key=lambda x: x["time"], reverse=True)[:5]:
            time_str = commit["time"].strftime("%H:%M:%S")
            print(f"    {time_str} [{commit['project']}] {commit['message']}")
        print()


def print_histogram(bucket_type: str = "hour", focus: str = None):
    """print histogram of activity distribution"""
    print("=" * 60)
    print(f" ACTIVITY HISTOGRAM (by {bucket_type})")
    if focus:
        print(f" focused on: {focus}")
    print("=" * 60)
    print()

    mtimes = get_file_mtimes(focus)
    commits = get_commit_times(focus)

    all_times = [m["time"] for m in mtimes] + [c["time"] for c in commits]

    if not all_times:
        print("no activity data found")
        return

    # bucket by type
    if bucket_type == "hour":
        buckets = {h: 0 for h in range(24)}
        for dt in all_times:
            buckets[dt.hour] += 1
        labels = [f"{h:02d}:00" for h in range(24)]
        values = [buckets[h] for h in range(24)]

    elif bucket_type == "minute":
        # 10-minute buckets
        buckets = {m: 0 for m in range(0, 60, 10)}
        for dt in all_times:
            bucket = (dt.minute // 10) * 10
            buckets[bucket] += 1
        labels = [f":{m:02d}" for m in range(0, 60, 10)]
        values = [buckets[m] for m in range(0, 60, 10)]

    elif bucket_type == "day":
        # day of week
        day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        buckets = {d: 0 for d in range(7)}
        for dt in all_times:
            buckets[dt.weekday()] += 1
        labels = day_names
        values = [buckets[d] for d in range(7)]

    else:
        print(f"unknown bucket type: {bucket_type}")
        return

    # find max for scaling
    max_val = max(values) if values else 1

    # print histogram
    print(f"  total events: {len(all_times)}")
    print(f"  peak: {max_val}")
    print()

    # vertical histogram style
    max_height = 15
    for level in range(max_height, 0, -1):
        line = "  "
        threshold = (level / max_height) * max_val
        for v in values:
            if v >= threshold:
                line += " ▓ "
            else:
                line += "   "
        if level == max_height:
            line += f"  {max_val}"
        print(line)

    # axis
    print("  " + "───" * len(values))

    # labels
    if len(labels[0]) <= 3:
        print("  " + "".join(f" {l} " for l in labels))
    else:
        # two-row labels for longer labels
        row1 = "  "
        row2 = "  "
        for i, l in enumerate(labels):
            if i % 2 == 0:
                row1 += f" {l:>2} "
                row2 += "    "
            else:
                row1 += "    "
                row2 += f" {l:>2} "
        print(row1.rstrip())
        print(row2.rstrip())

    print()

    # summary stats
    total = sum(values)
    if total > 0:
        print("  distribution:")
        for i, (label, val) in enumerate(zip(labels, values)):
            if val > 0:
                pct = (val / total) * 100
                bar = "█" * int(pct / 5)
                print(f"    {label}: {bar:<20} {val} ({pct:.1f}%)")


def print_timeline(days: int = 14, focus: str = None, reverse: bool = False):
    """print commit timeline visualization"""
    order = "newest first" if reverse else "oldest first"
    print("=" * 60)
    print(f" COMMIT TIMELINE (last {days} days, {order})")
    if focus:
        print(f" focused on: {focus}")
    print("=" * 60)
    print()

    commits = get_commit_times(focus)

    if not commits:
        print("no commits found")
        return

    # filter to last N days (handle both timezone-aware and naive datetimes)
    cutoff = datetime.now() - timedelta(days=days)
    recent = []
    for c in commits:
        ctime = c["time"]
        # remove timezone info for comparison if present
        if hasattr(ctime, 'tzinfo') and ctime.tzinfo is not None:
            ctime = ctime.replace(tzinfo=None)
        if ctime > cutoff:
            recent.append(c)

    if not recent:
        print(f"no commits in the last {days} days")
        return

    # group by date and project
    by_date = defaultdict(lambda: defaultdict(list))
    projects = set()

    for commit in recent:
        date_str = commit["time"].strftime("%Y-%m-%d")
        by_date[date_str][commit["project"]].append(commit)
        projects.add(commit["project"])

    projects = sorted(projects)

    # header
    print(f"  {'DATE':<12}", end="")
    for proj in projects:
        abbrev = proj[:6]
        print(f" {abbrev:^6}", end="")
    print(" TOTAL")
    print("  " + "-" * (12 + 7 * len(projects) + 6))

    # generate date range
    all_dates = []
    current = datetime.now()
    for i in range(days):
        d = current - timedelta(days=i)
        all_dates.append(d.strftime("%Y-%m-%d"))
    if not reverse:
        all_dates.reverse()  # oldest first by default

    # intensity characters
    intensity_chars = " ·▪▫▬▰█"

    for date_str in all_dates:
        # day of week indicator
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        dow = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"][dt.weekday()]

        print(f"  {date_str} ", end="")

        total = 0
        for proj in projects:
            count = len(by_date[date_str][proj])
            total += count

            # intensity visualization
            if count == 0:
                char = "  ·  "
            elif count <= 2:
                char = f"  {count}  "
            elif count <= 5:
                char = f" [{count}] "
            else:
                char = f"[{count:>2}] "

            print(f"{char}", end="")

        # total column
        if total == 0:
            print(f"  {dow}")
        else:
            print(f"  {total:2} {dow}")

    print("  " + "-" * (12 + 7 * len(projects) + 6))

    # totals row
    print(f"  {'TOTAL':<12}", end="")
    grand_total = 0
    for proj in projects:
        proj_total = sum(len(by_date[d][proj]) for d in all_dates)
        grand_total += proj_total
        print(f" {proj_total:^5} ", end="")
    print(f" {grand_total:3}")

    print()
    print("  legend: · = no activity, N = commit count")
    print()

    # most active day
    if by_date:
        most_active = max(by_date.items(), key=lambda x: sum(len(c) for c in x[1].values()))
        count = sum(len(c) for c in most_active[1].values())
        print(f"  most active: {most_active[0]} ({count} commits)")


def print_intensity():
    print("=" * 60)
    print(" ACTIVITY INTENSITY")
    print("=" * 60)
    print()

    mtimes = get_file_mtimes()
    if not mtimes:
        print("no files found")
        return

    # sort by time
    mtimes.sort(key=lambda x: x["time"])

    # bucket into time windows
    if len(mtimes) < 2:
        print("not enough data")
        return

    earliest = mtimes[0]["time"]
    latest = mtimes[-1]["time"]
    span = (latest - earliest).total_seconds()

    if span < 60:
        print("span too short for analysis")
        return

    # create buckets (10 buckets across the span)
    num_buckets = 10
    bucket_size = span / num_buckets
    buckets = [0] * num_buckets

    for item in mtimes:
        offset = (item["time"] - earliest).total_seconds()
        bucket_idx = min(int(offset / bucket_size), num_buckets - 1)
        buckets[bucket_idx] += 1

    max_bucket = max(buckets)

    # draw intensity chart
    print(f"  span: {span/60:.1f} minutes")
    print()
    print("  intensity over time:")
    print("  " + "─" * 40)

    for i, count in enumerate(buckets):
        bar_len = int((count / max_bucket) * 20) if max_bucket > 0 else 0
        bar = "▓" * bar_len + "░" * (20 - bar_len)
        time_offset = i * bucket_size / 60
        print(f"  {time_offset:5.0f}m [{bar}] {count}")

    print("  " + "─" * 40)


def print_insight(focus: str = None):
    """analyze commit messages for patterns and insights"""
    messages = get_commit_messages(focus)

    print("=" * 60)
    print(" COMMIT MESSAGE INSIGHTS")
    print(f" {datetime.now().isoformat(timespec='seconds')}")
    if focus:
        print(f" focused on: {focus}")
    print("=" * 60)
    print()

    if not messages:
        print("  no commits found")
        return

    # action verb analysis
    action_verbs = {
        "add": 0, "create": 0, "implement": 0, "build": 0,
        "fix": 0, "repair": 0, "resolve": 0, "patch": 0,
        "update": 0, "change": 0, "modify": 0, "adjust": 0,
        "remove": 0, "delete": 0, "clean": 0, "drop": 0,
        "refactor": 0, "restructure": 0, "reorganize": 0,
        "improve": 0, "enhance": 0, "optimize": 0,
        "move": 0, "rename": 0, "migrate": 0,
        "test": 0, "verify": 0, "check": 0,
        "document": 0, "describe": 0, "explain": 0,
    }

    # categorize by theme
    themes = {
        "creation": ["add", "create", "implement", "build", "new"],
        "fixing": ["fix", "repair", "resolve", "patch", "bug"],
        "updating": ["update", "change", "modify", "adjust"],
        "removal": ["remove", "delete", "clean", "drop"],
        "refactoring": ["refactor", "restructure", "reorganize"],
        "improvement": ["improve", "enhance", "optimize"],
    }

    theme_counts = {t: 0 for t in themes}

    # project focus
    project_counts = defaultdict(int)

    # extract patterns
    for m in messages:
        msg_lower = m["message"].lower()
        project_counts[m["project"]] += 1

        # count action verbs
        for verb in action_verbs:
            if msg_lower.startswith(verb) or f" {verb}" in msg_lower:
                action_verbs[verb] += 1

        # categorize by theme
        for theme, keywords in themes.items():
            for kw in keywords:
                if kw in msg_lower:
                    theme_counts[theme] += 1
                    break

    print(f"  analyzed: {len(messages)} commit messages")
    print()

    # theme breakdown
    print("  COMMIT THEMES:")
    total_themed = sum(theme_counts.values())
    for theme, count in sorted(theme_counts.items(), key=lambda x: -x[1]):
        if count > 0:
            pct = (count / total_themed) * 100 if total_themed > 0 else 0
            bar_len = int(pct / 5)
            bar = "█" * bar_len
            print(f"    {theme:<15} {count:>3} ({pct:>4.1f}%) {bar}")
    print()

    # top action verbs
    print("  TOP ACTION VERBS:")
    sorted_verbs = sorted(action_verbs.items(), key=lambda x: -x[1])[:10]
    for verb, count in sorted_verbs:
        if count > 0:
            print(f"    {verb:<12} {count:>3}")
    print()

    # project focus
    print("  PROJECT FOCUS:")
    sorted_projects = sorted(project_counts.items(), key=lambda x: -x[1])
    for proj, count in sorted_projects[:5]:
        pct = (count / len(messages)) * 100
        print(f"    {proj:<15} {count:>3} ({pct:.1f}%)")
    print()

    # extract common patterns
    print("  PATTERNS DETECTED:")

    # check for feature additions
    feature_count = sum(1 for m in messages if "add" in m["message"].lower() and "--" in m["message"])
    if feature_count > 0:
        print(f"    - {feature_count} flag/feature additions (add --flag)")

    # check for file creations
    create_count = sum(1 for m in messages if "create" in m["message"].lower() and ".py" in m["message"])
    if create_count > 0:
        print(f"    - {create_count} new file creations")

    # check for co-authored commits
    coauth_count = sum(1 for m in messages if "co-authored" in m["message"].lower())
    if coauth_count > 0:
        print(f"    - {coauth_count} co-authored commits")

    # average message length
    avg_len = sum(len(m["message"]) for m in messages) / len(messages)
    print(f"    - average message length: {avg_len:.0f} characters")


def print_contributors(focus: str = None):
    """analyze commit contributors"""
    authors = get_commit_authors(focus)

    print("=" * 60)
    print(" CONTRIBUTORS")
    print(f" {datetime.now().isoformat(timespec='seconds')}")
    if focus:
        print(f" focused on: {focus}")
    print("=" * 60)
    print()

    if not authors:
        print("  no commits found")
        return

    # count by name
    author_counts = defaultdict(lambda: {"commits": 0, "projects": set(), "types": set()})

    for a in authors:
        key = a["name"]
        author_counts[key]["commits"] += 1
        author_counts[key]["projects"].add(a["project"])
        author_counts[key]["types"].add(a["type"])
        author_counts[key]["email"] = a["email"]

    # sort by commit count
    sorted_authors = sorted(author_counts.items(), key=lambda x: -x[1]["commits"])

    total_commits = sum(a["commits"] for a in author_counts.values())

    print(f"  total contributions: {total_commits}")
    print(f"  unique contributors: {len(author_counts)}")
    print()

    print("  CONTRIBUTORS:")
    for name, info in sorted_authors[:10]:
        pct = (info["commits"] / total_commits) * 100
        type_str = ", ".join(info["types"])
        proj_count = len(info["projects"])
        bar = "█" * int(pct / 5)
        print(f"    {name[:20]:<20} {info['commits']:>4} ({pct:>5.1f}%) {bar}")
        print(f"      {info['email'][:40]}")
        print(f"      {proj_count} projects, {type_str}")
        print()

    if len(sorted_authors) > 10:
        print(f"    ... and {len(sorted_authors) - 10} more")
        print()

    # by project
    print("  BY PROJECT:")
    project_authors = defaultdict(set)
    for a in authors:
        project_authors[a["project"]].add(a["name"])

    for proj, names in sorted(project_authors.items()):
        print(f"    {proj}: {len(names)} contributor(s)")

    print()

    # collaboration check
    co_author_count = sum(1 for a in authors if a["type"] == "co-author")
    if co_author_count > 0:
        collab_pct = (co_author_count / len(authors)) * 100
        print(f"  COLLABORATION:")
        print(f"    {co_author_count} co-authored contributions ({collab_pct:.1f}%)")


def print_summary(focus: str = None):
    """print quick project overview summary"""
    print("=" * 50)
    print(" RHYTHM SUMMARY")
    if focus:
        print(f" project: {focus}")
    print("=" * 50)
    print()

    # get data
    mtimes = get_file_mtimes(focus)
    commits = get_commit_times(focus)

    # files summary
    if mtimes:
        file_analysis = analyze_rhythm(mtimes)
        print(f"FILES: {len(mtimes)} python files")
        if file_analysis.get("peak_hour"):
            print(f"  peak hour: {file_analysis['peak_hour']}:00")
    else:
        print("FILES: none found")
    print()

    # commits summary
    if commits:
        commit_analysis = analyze_rhythm(commits)
        print(f"COMMITS: {len(commits)} total")
        if commit_analysis.get("peak_hour"):
            print(f"  peak hour: {commit_analysis['peak_hour']}:00")
        if commit_analysis.get("peak_day"):
            days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
            day_name = days[commit_analysis['peak_day']]
            print(f"  peak day: {day_name}")

        # recent activity - handle timezone-aware vs naive datetimes
        now = datetime.now()
        recent_24h = 0
        recent_7d = 0
        for c in commits:
            commit_time = c["time"]
            # make both naive for comparison
            if hasattr(commit_time, 'tzinfo') and commit_time.tzinfo is not None:
                commit_time = commit_time.replace(tzinfo=None)
            age = (now - commit_time).total_seconds()
            if age < 86400:
                recent_24h += 1
            if age < 604800:
                recent_7d += 1
        print(f"  last 24h: {recent_24h} commits")
        print(f"  last 7d: {recent_7d} commits")
    else:
        print("COMMITS: none found")
    print()

    # projects overview
    projects = get_project_names()
    if not focus:
        print(f"PROJECTS: {len(projects)} total")

        # count commits per project
        project_commits = {}
        all_commits = get_commit_times()
        for c in all_commits:
            proj = c.get("project", "unknown")
            project_commits[proj] = project_commits.get(proj, 0) + 1

        # top 5 by commits
        sorted_projects = sorted(project_commits.items(), key=lambda x: -x[1])
        print("  most active:")
        for proj, count in sorted_projects[:5]:
            print(f"    {proj}: {count} commits")

    print()
    print("-" * 50)


def main():
    # parse --focus and --random flags first
    focus = None
    args = sys.argv[1:]

    # handle --random flag
    if "--random" in args:
        projects = get_project_names()
        if projects:
            focus = random.choice(projects)
            print(f"randomly selected: {focus}")
            print()
        args.remove("--random")

    # handle --focus flag (overrides --random)
    if "--focus" in args:
        idx = args.index("--focus")
        if idx + 1 < len(args):
            focus = args[idx + 1]
            args = args[:idx] + args[idx+2:]  # remove --focus and its value
        else:
            print("--focus requires a project name")
            return

    if len(args) < 1:
        print_rhythm(focus)
        return

    cmd = args[0]

    if cmd == "--help":
        print("rhythm - find patterns in commit/edit times")
        print()
        print("usage:")
        print("  rhythm.py               # rhythm analysis")
        print("  rhythm.py --focus <project> # filter to specific project")
        print("  rhythm.py --random      # pick a random project")
        print("  rhythm.py --histogram   # hourly histogram")
        print("  rhythm.py --histogram hour   # by hour")
        print("  rhythm.py --histogram minute # by 10-min bucket")
        print("  rhythm.py --histogram day    # by day of week")
        print("  rhythm.py --timeline    # commit timeline (14 days)")
        print("  rhythm.py --timeline N  # timeline for N days")
        print("  rhythm.py --timeline --reverse # newest first")
        print("  rhythm.py --words       # commit message word analysis")
        print("  rhythm.py --words N     # show top N words")
        print("  rhythm.py --insight     # commit message insights")
        print("  rhythm.py --contributors # analyze commit authors")
        print("  rhythm.py --intensity   # activity intensity")
        print("  rhythm.py --summary     # quick project overview")
        print("  rhythm.py --json        # JSON output")
        print()
        print("  --focus and --random can be combined with any command:")
        print("  rhythm.py --random --insight")
        return

    elif cmd == "--histogram":
        bucket_type = "hour"
        if len(args) > 1:
            bucket_type = args[1]
        print_histogram(bucket_type, focus)

    elif cmd == "--intensity":
        print_intensity()

    elif cmd == "--summary":
        print_summary(focus)

    elif cmd == "--words":
        top_n = 20
        if len(args) > 1:
            try:
                top_n = int(args[1])
            except:
                pass
        print_words(top_n, focus)

    elif cmd == "--timeline":
        days = 14
        reverse = "--reverse" in sys.argv
        # filter numeric args
        num_args = [a for a in args[1:] if a != "--reverse"]
        if num_args:
            try:
                days = int(num_args[0])
            except:
                pass
        print_timeline(days, focus, reverse)

    elif cmd == "--insight":
        print_insight(focus)

    elif cmd == "--contributors":
        print_contributors(focus)

    elif cmd == "--json":
        mtimes = get_file_mtimes(focus)
        commits = get_commit_times(focus)

        output = {
            "timestamp": datetime.now().isoformat(),
            "focus": focus,
            "file_modifications": analyze_rhythm(mtimes),
            "commits": analyze_rhythm(commits),
        }
        print(json.dumps(output, indent=2))

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
