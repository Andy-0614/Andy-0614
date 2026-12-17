"""Rewrite the (public/total) repo counts after each organisation in README.md.
重寫 README.md 裡每個組織後面的（公開/全部）repo 數。

How it works / 運作方式:
1. Find every line like "- [andy0614-xxx](https://github.com/andy0614-xxx) - text".
   找出每一行形如「- [andy0614-xxx](https://github.com/andy0614-xxx) - 說明」的組織。
2. Ask the GitHub API for that organisation's repos and count public and total, without
   the ".github" profile repo.
   向 GitHub API 取得該組織的 repo，數出公開與全部，不含「.github」首頁 repo。
3. Put " (public/total)" at the end of the line, replacing the old numbers.
   把「 (公開/全部)」放在行尾，取代舊的數字。

The token comes from the ORG_STATS_TOKEN environment variable. It only needs to read.
Without it private repos are invisible and the total would be wrong, so the script stops.
token 來自環境變數 ORG_STATS_TOKEN，只需要讀取權限。沒有它就看不到私有 repo，
全部數會算錯，所以腳本直接停止。
"""

import json
import os
import re
import sys
import urllib.request

API = "https://api.github.com"
README = "README.md"
PAGE_SIZE = 100
# The organisation profile repo is not a project, so it is not counted.
# 組織首頁 repo 不是專案，不計入。
PROFILE_REPO = ".github"
# Group 1: the line without numbers. Group 2: the old " (a/b)" if it exists.
# 第 1 組：不含數字的行。第 2 組：舊的「 (a/b)」，有的話。
ORG_LINE = re.compile(r"^(- \[(andy0614-[a-z0-9-]+)\]\(https://github\.com/[^)]+\) .*?)( \(\d+/\d+\))?$")


def fetch_page(org: str, page: int, token: str) -> list[dict]:
    """Return one page of an organisation's repos. 回傳組織 repo 的一頁。"""
    url = f"{API}/orgs/{org}/repos?type=all&per_page={PAGE_SIZE}&page={page}"
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def count_repos(org: str, token: str) -> tuple[int, int]:
    """Return (public, total) for one organisation. 回傳單一組織的（公開，全部）。"""
    public = 0
    total = 0
    page = 1
    while True:
        items = fetch_page(org, page, token)
        for item in items:
            if item["name"] == PROFILE_REPO:
                continue
            total += 1
            if not item["private"]:
                public += 1
        if len(items) < PAGE_SIZE:
            break
        page += 1
    return public, total


def main() -> int:
    token = os.environ.get("ORG_STATS_TOKEN", "")
    if not token:
        print("ORG_STATS_TOKEN is not set. ORG_STATS_TOKEN 沒有設定。", file=sys.stderr)
        return 1

    with open(README, encoding="utf-8", newline="") as handle:
        lines = handle.read().split("\n")

    cache: dict[str, tuple[int, int]] = {}
    changed = 0
    for index, line in enumerate(lines):
        match = ORG_LINE.match(line)
        if match is None:
            continue
        org = match.group(2)
        if org not in cache:
            cache[org] = count_repos(org, token)
        public, total = cache[org]
        new_line = f"{match.group(1)} ({public}/{total})"
        if new_line != line:
            lines[index] = new_line
            changed += 1
            print(f"{org}: {public}/{total}")

    with open(README, "w", encoding="utf-8", newline="") as handle:
        handle.write("\n".join(lines))
    print(f"changed lines / 改動的行數: {changed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
