#!/usr/bin/env python3
"""Save the current leaderboard files as the snapshot of the current pay period.

Pay periods are the 1st-15th and the 16th-end of month. Run this after
data.json, allstars.json, sessions.json and revenue.json are rebuilt. It copies
them into history/<YYYY-MM>-<1|2>/ and updates history/index.json. Each run
overwrites the snapshot of the period it is in, so once a period ends its
snapshot holds the last data loaded for it.

Usage: python3 tools/snapshot.py   (from the repo root)
"""
import calendar
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = os.path.join(ROOT, "history")


def load(name):
    with open(os.path.join(ROOT, name)) as f:
        return json.load(f)


def main():
    data = load("data.json")
    if not data:
        print("data.json is empty; nothing saved")
        return
    through = max(r["date"] for r in data)
    y, m, d = (int(x) for x in through.split("-"))
    ym = through[:7]
    half = 1 if d <= 15 else 2
    start = 1 if half == 1 else 16
    end = 15 if half == 1 else calendar.monthrange(y, m)[1]
    pid = f"{ym}-{half}"
    folder = os.path.join(HIST, pid)
    os.makedirs(folder, exist_ok=True)

    copied = []
    for name in ("data.json", "allstars.json"):
        shutil.copyfile(os.path.join(ROOT, name), os.path.join(folder, name))
        copied.append(name)
    # Sessions and Gross only when they are for the same month (a missing
    # report leaves an older month's file in place; keep the prior snapshot then).
    for name in ("sessions.json", "revenue.json"):
        try:
            t = load(name).get("through", "")
        except (OSError, ValueError):
            continue
        if t[:7] == ym:
            shutil.copyfile(os.path.join(ROOT, name), os.path.join(folder, name))
            copied.append(name)

    idx_path = os.path.join(HIST, "index.json")
    try:
        with open(idx_path) as f:
            index = json.load(f)
    except (OSError, ValueError):
        index = []
    mon = calendar.month_abbr[m]
    entry = {
        "id": pid,
        "label": f"{mon} {start} - {end}, {y}",
        "start": f"{ym}-{start:02d}",
        "end": f"{ym}-{end:02d}",
        "through": through,
    }
    index = [e for e in index if e.get("id") != pid] + [entry]
    index.sort(key=lambda e: e["id"], reverse=True)
    with open(idx_path, "w") as f:
        json.dump(index, f, indent=1)
        f.write("\n")
    print(f"Saved {pid} through {through}: {', '.join(copied)}")


if __name__ == "__main__":
    main()
