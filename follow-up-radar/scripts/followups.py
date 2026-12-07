#!/usr/bin/env python3
"""Keep an follow-ups.md tracker valid. Python 3.8+, standard library only.

The file path comes from --file, else $FOLLOW_UPS_FILE, else ./follow-ups.md.

  followups.py init
  followups.py add --type reply|promise|waiting|deadline|event --title "..." [--priority high|normal|low]
               [--due YYYY-MM-DD] [--who "..."] [--source "..."] [--ref "..."] [--draft "..."]
  followups.py list [--status open|done|all] [--json]
  followups.py update <id> [--title ...] [--priority ...] [--due ...] [--who ...] [--source ...]
               [--ref ...] [--draft ...] [--note ...]
  followups.py remind <id>
  followups.py done <id> [--note "..."]
  followups.py reopen <id>
  followups.py check
  followups.py prune [--keep 50]

Every command prints JSON. Exit status is 0 on success, 1 on a usage or data error.
"""
import argparse
import json
import os
import re
import secrets
import sys
import tempfile
from datetime import datetime

TYPES = ["reply", "promise", "waiting", "deadline", "event"]
PRIORITIES = ["high", "normal", "low"]
FIELD_ORDER = [
    "id", "type", "priority", "due", "who", "source", "ref",
    "added", "reminded", "draft", "closed", "note",
]
ITEM_RE = re.compile(r"^- \[( |x|X)\] (.+?)\s*$")
FIELD_RE = re.compile(r"^\s{2,}- ([a-z_]+):\s?(.*)$")
HEADER = "# Follow-ups\n"


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def path_from(args):
    return args.file or os.environ.get("FOLLOW_UPS_FILE") or "follow-ups.md"


def parse(text):
    """Returns (open_items, done_items). Each item: {"done": bool, "title": str, "fields": dict}."""
    sections = {"open": [], "done": []}
    current = None
    item = None
    for raw in text.splitlines():
        line = raw.rstrip("\n")
        heading = line.strip().lower()
        if heading == "## open":
            current, item = "open", None
            continue
        if heading == "## done":
            current, item = "done", None
            continue
        if line.startswith("## "):
            current, item = None, None
            continue
        match = ITEM_RE.match(line)
        if match and current:
            item = {"done": match.group(1) != " ", "title": match.group(2), "fields": {}}
            sections[current].append(item)
            continue
        field = FIELD_RE.match(line)
        if field and item is not None:
            item["fields"][field.group(1)] = field.group(2).strip()
    return sections["open"], sections["done"]


def render_item(item):
    box = "x" if item["done"] else " "
    lines = [f"- [{box}] {one_line(item['title'])}"]
    fields = item["fields"]
    keys = [k for k in FIELD_ORDER if k in fields] + sorted(k for k in fields if k not in FIELD_ORDER)
    for key in keys:
        value = one_line(str(fields[key]))
        if value != "":
            lines.append(f"  - {key}: {value}")
    return "\n".join(lines)


def render(open_items, done_items):
    blocks = [HEADER.strip(), "## Open"]
    blocks += [render_item(i) for i in open_items]
    blocks.append("## Done")
    blocks += [render_item(i) for i in done_items]
    return "\n\n".join(blocks) + "\n"


def one_line(value):
    return re.sub(r"\s+", " ", value).strip()


def load(path):
    if not os.path.exists(path):
        return [], []
    with open(path, "r", encoding="utf-8") as handle:
        return parse(handle.read())


def save(path, open_items, done_items):
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".follow-ups.", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(render(open_items, done_items))
        if os.path.exists(path):
            os.chmod(tmp, os.stat(path).st_mode & 0o777)
        else:
            os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def public(item):
    out = {"title": item["title"], "status": "done" if item["done"] else "open"}
    out.update(item["fields"])
    return out


def emit(payload, code=0):
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    sys.exit(code)


def fail(message, **extra):
    emit({"error": message, **extra}, 1)


def new_id(existing):
    while True:
        candidate = secrets.token_hex(3)
        if candidate not in existing:
            return candidate


def find(items, item_id):
    for item in items:
        if item["fields"].get("id") == item_id:
            return item
    return None


def same_item(item, title, ref):
    if ref and item["fields"].get("ref") == ref:
        return True
    return one_line(item["title"]).lower() == one_line(title).lower()


def cmd_init(args):
    path = path_from(args)
    if os.path.exists(path):
        emit({"exists": True, "file": path})
    save(path, [], [])
    emit({"created": True, "file": path})


def cmd_add(args):
    path = path_from(args)
    open_items, done_items = load(path)
    if not one_line(args.title):
        fail("title is empty")
    for item in open_items:
        if same_item(item, args.title, args.ref):
            emit({"deduped": True, "item": public(item)})
    ids = {i["fields"].get("id") for i in open_items + done_items}
    fields = {
        "id": new_id(ids),
        "type": args.type,
        "priority": args.priority,
        "due": args.due,
        "who": args.who,
        "source": args.source,
        "ref": args.ref,
        "added": now(),
        "reminded": "0",
        "draft": args.draft,
    }
    item = {"done": False, "title": one_line(args.title), "fields": {k: v for k, v in fields.items() if v}}
    open_items.append(item)
    save(path, open_items, done_items)
    emit({"added": True, "item": public(item)})


def sort_key(item):
    fields = item["fields"]
    due = fields.get("due") or "9999-99-99"
    return (PRIORITIES.index(fields.get("priority", "normal")) if fields.get("priority", "normal") in PRIORITIES else 1, due, fields.get("added", ""))


def overdue(item, today):
    due = item["fields"].get("due", "")
    return bool(due) and due[:10] < today


def cmd_list(args):
    open_items, done_items = load(path_from(args))
    today = datetime.now().strftime("%Y-%m-%d")
    chosen = {"open": open_items, "done": done_items, "all": open_items + done_items}[args.status]
    if args.status != "done":
        chosen = sorted(chosen, key=lambda i: (i["done"], not overdue(i, today), sort_key(i)))
    items = [dict(public(i), overdue=overdue(i, today)) if not i["done"] else public(i) for i in chosen]
    if args.json:
        emit({"count": len(items), "items": items})
    lines = []
    for item in items:
        flag = "!" if item.get("overdue") else ("x" if item["status"] == "done" else "-")
        extra = ", ".join(v for v in [item.get("type"), item.get("priority"), item.get("due"), item.get("who")] if v)
        lines.append(f"{flag} [{item.get('id')}] {item['title']}" + (f"  ({extra})" if extra else ""))
    print("\n".join(lines) if lines else "No items.")


def editable(args):
    keys = ["title", "priority", "due", "who", "source", "ref", "draft", "note"]
    return {k: getattr(args, k) for k in keys if getattr(args, k, None) is not None}


def cmd_update(args):
    path = path_from(args)
    open_items, done_items = load(path)
    item = find(open_items, args.id) or find(done_items, args.id)
    if not item:
        fail("not found", id=args.id)
    changes = editable(args)
    if not changes:
        fail("nothing to update")
    for key, value in changes.items():
        if key == "title":
            item["title"] = one_line(value)
        elif value == "":
            item["fields"].pop(key, None)
        else:
            item["fields"][key] = value
    save(path, open_items, done_items)
    emit({"updated": True, "item": public(item)})


def cmd_remind(args):
    path = path_from(args)
    open_items, done_items = load(path)
    item = find(open_items, args.id)
    if not item:
        fail("not found among open items", id=args.id)
    try:
        count = int(item["fields"].get("reminded", "0")) + 1
    except ValueError:
        count = 1
    item["fields"]["reminded"] = str(count)
    save(path, open_items, done_items)
    emit({"reminded": count, "ask_user_to_keep_or_drop": count >= 3, "item": public(item)})


def cmd_done(args):
    path = path_from(args)
    open_items, done_items = load(path)
    item = find(open_items, args.id)
    if not item:
        if find(done_items, args.id):
            emit({"already_done": True, "id": args.id})
        fail("not found", id=args.id)
    open_items.remove(item)
    item["done"] = True
    item["fields"]["closed"] = now()
    if args.note:
        item["fields"]["note"] = args.note
    done_items.insert(0, item)
    save(path, open_items, done_items)
    emit({"closed": True, "item": public(item)})


def cmd_reopen(args):
    path = path_from(args)
    open_items, done_items = load(path)
    item = find(done_items, args.id)
    if not item:
        fail("not found among done items", id=args.id)
    done_items.remove(item)
    item["done"] = False
    item["fields"].pop("closed", None)
    open_items.append(item)
    save(path, open_items, done_items)
    emit({"reopened": True, "item": public(item)})


def problems_in(open_items, done_items):
    problems = []
    seen = set()
    for item in open_items + done_items:
        fields = item["fields"]
        item_id = fields.get("id")
        label = item_id or item["title"][:40]
        if not item_id or not re.fullmatch(r"[0-9a-f]{6}", item_id):
            problems.append(f"{label}: id must be 6 lowercase hex characters")
        elif item_id in seen:
            problems.append(f"{label}: duplicate id")
        seen.add(item_id)
        if fields.get("type") not in TYPES:
            problems.append(f"{label}: type must be one of {', '.join(TYPES)}")
        if fields.get("priority", "normal") not in PRIORITIES:
            problems.append(f"{label}: priority must be one of {', '.join(PRIORITIES)}")
        if not fields.get("added"):
            problems.append(f"{label}: missing added")
        if item["done"] and not fields.get("closed"):
            problems.append(f"{label}: done item without closed")
    for item in open_items:
        if item["done"]:
            problems.append(f"{item['fields'].get('id', item['title'][:40])}: ticked item under ## Open")
    for item in done_items:
        if not item["done"]:
            problems.append(f"{item['fields'].get('id', item['title'][:40])}: unticked item under ## Done")
    return problems


def cmd_check(args):
    path = path_from(args)
    if not os.path.exists(path):
        fail("file not found", file=path)
    open_items, done_items = load(path)
    problems = problems_in(open_items, done_items)
    emit({"ok": not problems, "open": len(open_items), "done": len(done_items), "problems": problems}, 0 if not problems else 1)


def cmd_prune(args):
    path = path_from(args)
    open_items, done_items = load(path)
    removed = done_items[args.keep:]
    save(path, open_items, done_items[: args.keep])
    emit({"pruned": len(removed), "kept": min(len(done_items), args.keep)})


def main():
    parser = argparse.ArgumentParser(description="Keep an follow-ups.md tracker valid.")
    parser.add_argument("--file", help="tracker path (default: $FOLLOW_UPS_FILE or ./follow-ups.md)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init").set_defaults(fn=cmd_init)

    add = sub.add_parser("add")
    add.add_argument("--type", required=True, choices=TYPES)
    add.add_argument("--title", required=True)
    add.add_argument("--priority", default="normal", choices=PRIORITIES)
    for key in ["due", "who", "source", "ref", "draft"]:
        add.add_argument(f"--{key}", default="")
    add.set_defaults(fn=cmd_add)

    lst = sub.add_parser("list")
    lst.add_argument("--status", default="open", choices=["open", "done", "all"])
    lst.add_argument("--json", action="store_true")
    lst.set_defaults(fn=cmd_list)

    upd = sub.add_parser("update")
    upd.add_argument("id")
    upd.add_argument("--title")
    upd.add_argument("--priority", choices=PRIORITIES)
    for key in ["due", "who", "source", "ref", "draft", "note"]:
        upd.add_argument(f"--{key}")
    upd.set_defaults(fn=cmd_update)

    rem = sub.add_parser("remind")
    rem.add_argument("id")
    rem.set_defaults(fn=cmd_remind)

    done = sub.add_parser("done")
    done.add_argument("id")
    done.add_argument("--note", default="")
    done.set_defaults(fn=cmd_done)

    reopen = sub.add_parser("reopen")
    reopen.add_argument("id")
    reopen.set_defaults(fn=cmd_reopen)

    sub.add_parser("check").set_defaults(fn=cmd_check)

    prune = sub.add_parser("prune")
    prune.add_argument("--keep", type=int, default=50)
    prune.set_defaults(fn=cmd_prune)

    args = parser.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
