#!/usr/bin/env python3
"""Scan a log file and summarize log levels and top recurring errors."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

LOG_LEVEL_PATTERN = re.compile(r"\b(ERROR|WARNING|WARN|CRITICAL|INFO)\b")


def analyze_log(file_path: Path, top_n: int) -> dict:
    level_counts: Counter[str] = Counter()
    error_messages: Counter[str] = Counter()

    with file_path.open("r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            match = LOG_LEVEL_PATTERN.search(line)
            if not match:
                continue

            level = match.group(1)
            level_counts[level] += 1

            if level in {"ERROR", "CRITICAL"}:
                # Strip timestamp/prefix up to the log level for cleaner grouping
                cleaned = line[match.end():].strip(" :-")
                if cleaned:
                    error_messages[cleaned] += 1

    return {
        "file": str(file_path),
        "level_counts": dict(level_counts),
        "top_errors": [
            {"message": msg, "count": count}
            for msg, count in error_messages.most_common(top_n)
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze server/app log files.")
    parser.add_argument("logfile", type=Path, help="Path to the log file")
    parser.add_argument("--top", type=int, default=5, help="Number of top errors to show")
    parser.add_argument("--json", action="store_true", help="Output results as JSON")
    args = parser.parse_args()

    if not args.logfile.is_file():
        raise SystemExit(f"Error: File not found: {args.logfile}")

    report = analyze_log(args.logfile, args.top)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"\nLog Summary: {report['file']}")
        print("-" * 40)
        for level, count in report["level_counts"].items():
            print(f"  {level:<10}: {count}")
        print(f"\nTop {args.top} Errors:")
        for item in report["top_errors"]:
            print(f"  [{item['count']}x] {item['message']}")


if __name__ == "__main__":
    main()
