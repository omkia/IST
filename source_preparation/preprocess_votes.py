"""Stream Votes.xml down to the vote fields this study uses.

Writes vote_id, post_id, vote_type_id, creation_date, bounty_amount.
UserId is counted when the dump still has it, and is not written.
Ids at or below zero, and the two generated post ids, are dropped.
"""
import re
from pathlib import Path

SRC = Path(__file__).with_name("Votes.xml")
DST = Path(__file__).with_name("votes.csv")
SUMMARY = Path(__file__).with_name("votes_summary.txt")

COMMON = re.compile(
    r'\s*<row Id="(-?\d+)" PostId="(-?\d+)" VoteTypeId="(-?\d+)" CreationDate="([^"]*)"'
    r'(?: BountyAmount="(-?\d+)")? */>'
)
ATTR = re.compile(r'([A-Za-z]+)="([^"]*)"')
ARTIFICIAL_POSTS = {1000000001, 1000000010}
VOTE_NAMES = {
    1: "accepted",
    2: "upvote",
    3: "downvote",
    4: "offensive",
    5: "favorite",
    6: "close",
    7: "reopen",
    8: "bounty_start",
    9: "bounty_close",
    10: "deletion",
    11: "undeletion",
    12: "spam",
    13: "inform_moderator",
    15: "moderator_review",
    16: "approve_edit",
}

kept = 0
skipped_nonpositive = 0
skipped_artificial = 0
skipped_bad = 0
rows_with_user_id = 0
rows_with_bounty = 0
min_date = None
max_date = None
by_year = {}
by_type = {}


def remember(created, vote_type):
    global min_date, max_date
    if min_date is None or created < min_date:
        min_date = created
    if max_date is None or created > max_date:
        max_date = created
    year = created[:4]
    by_year[year] = by_year.get(year, 0) + 1
    by_type[vote_type] = by_type.get(vote_type, 0) + 1


with SRC.open("r", encoding="utf-8", errors="replace", newline="") as src, DST.open(
    "w", encoding="utf-8", newline="", buffering=1024 * 1024
) as dst:
    dst.write("vote_id,post_id,vote_type_id,creation_date,bounty_amount\n")
    for line in src:
        match = COMMON.match(line)
        if match:
            vote_id = int(match.group(1))
            post_id = int(match.group(2))
            vote_type = int(match.group(3))
            created = match.group(4)
            bounty = match.group(5) or ""
        else:
            if not line.lstrip().startswith("<row "):
                continue
            attrs = dict(ATTR.findall(line))
            if "UserId" in attrs:
                rows_with_user_id += 1
            try:
                vote_id = int(attrs["Id"])
                post_id = int(attrs["PostId"])
                vote_type = int(attrs["VoteTypeId"])
                created = attrs["CreationDate"]
            except (KeyError, ValueError):
                skipped_bad += 1
                continue
            bounty = attrs.get("BountyAmount", "")
        if vote_id <= 0 or post_id <= 0:
            skipped_nonpositive += 1
            continue
        if post_id in ARTIFICIAL_POSTS:
            skipped_artificial += 1
            continue
        if bounty:
            rows_with_bounty += 1
        dst.write(f"{vote_id},{post_id},{vote_type},{created},{bounty}\n")
        kept += 1
        remember(created, vote_type)
        if kept % 5000000 == 0:
            print(f"kept {kept}", flush=True)

lines = [
    f"kept {kept}",
    f"skipped_nonpositive {skipped_nonpositive}",
    f"skipped_artificial_post {skipped_artificial}",
    f"skipped_bad_row {skipped_bad}",
    f"rows_with_user_id {rows_with_user_id}",
    f"rows_with_bounty {rows_with_bounty}",
    f"min_creation {min_date}",
    f"max_creation {max_date}",
]
for vote_type in sorted(by_type):
    name = VOTE_NAMES.get(vote_type, "other")
    lines.append(f"type {vote_type} {name} {by_type[vote_type]}")
for year in sorted(by_year):
    lines.append(f"year {year} {by_year[year]}")
SUMMARY.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
print("wrote", DST)
