"""Stream Posts.xml down to the post fields this study uses.

Keeps questions and answers only (PostTypeId 1 and 2).
Body, title, and display names are not written.
Ids at or below zero, and the two generated post ids, are dropped.
"""
import re
from pathlib import Path

SRC = Path(__file__).with_name("Posts.xml")
DST = Path(__file__).with_name("posts.csv")
SUMMARY = Path(__file__).with_name("posts_summary.txt")

ARTIFICIAL_POSTS = {1000000001, 1000000010}
KEEP_TYPES = {1, 2}
TYPE_NAMES = {
    1: "question",
    2: "answer",
    3: "orphan_wiki",
    4: "tag_wiki_excerpt",
    5: "tag_wiki",
    6: "moderator_nomination",
    7: "wiki_placeholder",
    8: "privilege_wiki",
}

ATTRS = (
    ("Id", re.compile(r' Id="(-?\d+)"')),
    ("PostTypeId", re.compile(r' PostTypeId="(\d+)"')),
    ("AcceptedAnswerId", re.compile(r' AcceptedAnswerId="(\d+)"')),
    ("ParentId", re.compile(r' ParentId="(\d+)"')),
    ("CreationDate", re.compile(r' CreationDate="([^"]*)"')),
    ("Score", re.compile(r' Score="(-?\d+)"')),
    ("ViewCount", re.compile(r' ViewCount="(\d+)"')),
    ("OwnerUserId", re.compile(r' OwnerUserId="(-?\d+)"')),
    ("Tags", re.compile(r' Tags="([^"]*)"')),
    ("CommunityOwnedDate", re.compile(r' CommunityOwnedDate="([^"]*)"')),
)


def searchable(line):
    key = ' Body="'
    start_at = line.find(key)
    if start_at < 0:
        return line
    value_at = start_at + len(key)
    end = line.find('"', value_at)
    if end < 0:
        return line
    return line[:start_at] + line[end + 1 :]


def unescape(text):
    return (
        text.replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
        .replace("&apos;", "'")
        .replace("&amp;", "&")
    )


def csv_field(value):
    if not value:
        return ""
    if any(ch in value for ch in ',"\r\n'):
        return '"' + value.replace('"', '""') + '"'
    return value


def grab(text):
    found = {}
    for name, pattern in ATTRS:
        match = pattern.search(text)
        if match:
            found[name] = match.group(1)
    return found


kept = 0
questions = 0
answers = 0
skipped_nonpositive = 0
skipped_artificial = 0
skipped_bad = 0
missing_owner = 0
owner_sentinel = 0
community_wiki = 0
answers_missing_parent = 0
questions_with_tags = 0
min_date = None
max_date = None
by_year = {}
skipped_types = {}

with SRC.open("r", encoding="utf-8", errors="replace", newline="") as src, DST.open(
    "w", encoding="utf-8", newline="", buffering=1024 * 1024
) as dst:
    dst.write(
        "post_id,post_type_id,accepted_answer_id,parent_id,creation_date,"
        "score,view_count,owner_user_id,tags,community_owned_date\n"
    )
    seen = 0
    for line in src:
        if not line.lstrip().startswith("<row "):
            continue
        seen += 1
        attrs = grab(searchable(line))
        try:
            post_id = int(attrs["Id"])
            post_type = int(attrs["PostTypeId"])
            created = attrs["CreationDate"]
            score = attrs["Score"]
        except (KeyError, ValueError):
            skipped_bad += 1
            continue
        if post_id <= 0:
            skipped_nonpositive += 1
            continue
        if post_id in ARTIFICIAL_POSTS:
            skipped_artificial += 1
            continue
        if post_type not in KEEP_TYPES:
            skipped_types[post_type] = skipped_types.get(post_type, 0) + 1
            continue
        owner = attrs.get("OwnerUserId", "")
        parent = attrs.get("ParentId", "")
        tags = unescape(attrs.get("Tags", ""))
        community = attrs.get("CommunityOwnedDate", "")
        if owner == "":
            missing_owner += 1
        elif int(owner) < 0:
            owner_sentinel += 1
        if community:
            community_wiki += 1
        if post_type == 1:
            questions += 1
            if tags:
                questions_with_tags += 1
        else:
            answers += 1
            if not parent:
                answers_missing_parent += 1
        dst.write(
            ",".join(
                (
                    str(post_id),
                    str(post_type),
                    attrs.get("AcceptedAnswerId", ""),
                    parent,
                    created,
                    score,
                    attrs.get("ViewCount", ""),
                    owner,
                    csv_field(tags),
                    community,
                )
            )
            + "\n"
        )
        kept += 1
        if min_date is None or created < min_date:
            min_date = created
        if max_date is None or created > max_date:
            max_date = created
        year = created[:4]
        kind = "question" if post_type == 1 else "answer"
        key = (year, kind)
        by_year[key] = by_year.get(key, 0) + 1
        if kept % 2000000 == 0:
            print(f"kept {kept} seen {seen}", flush=True)

lines = [
    f"seen_rows {seen}",
    f"kept {kept}",
    f"questions {questions}",
    f"answers {answers}",
    f"skipped_nonpositive {skipped_nonpositive}",
    f"skipped_artificial_post {skipped_artificial}",
    f"skipped_bad_row {skipped_bad}",
    f"missing_owner {missing_owner}",
    f"owner_sentinel {owner_sentinel}",
    f"community_wiki {community_wiki}",
    f"answers_missing_parent {answers_missing_parent}",
    f"questions_with_tags {questions_with_tags}",
    f"min_creation {min_date}",
    f"max_creation {max_date}",
]
for post_type in sorted(skipped_types):
    name = TYPE_NAMES.get(post_type, "other")
    lines.append(f"skipped_type {post_type} {name} {skipped_types[post_type]}")
for year, kind in sorted(by_year):
    lines.append(f"year {year} {kind} {by_year[(year, kind)]}")
SUMMARY.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
print("wrote", DST)
