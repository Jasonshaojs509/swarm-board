"""Local coordination for one Codex swarm. Run with --help for usage."""

import argparse
import json
import re
import sqlite3
import sys
import tempfile
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identifier(value):
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}", value):
        raise argparse.ArgumentTypeError("Use a short name with letters, digits, _, . or -")
    return value


def arguments():
    parser = argparse.ArgumentParser(usage="%(prog)s init | DB ACTOR COMMAND ...")
    if sys.argv[1:] == ["init"]:
        return None
    parser.add_argument("db", type=Path)
    parser.add_argument("actor", type=identifier)
    commands = parser.add_subparsers(dest="action", required=True)
    sync = commands.add_parser("sync", help="show tasks and events after a cursor")
    sync.add_argument("since", nargs="?", type=int, default=0)
    post = commands.add_parser("post", help="address a peer or all")
    post.add_argument("target", type=identifier)
    post.add_argument("note")
    for action in ("add", "claim", "done", "block", "handoff", "requeue"):
        command = commands.add_parser(action)
        command.add_argument("task", type=identifier)
        if action == "add":
            command.add_argument("goal")
            command.add_argument("--after", action="append", type=identifier, default=[])
            command.add_argument("--write", action="append", default=[])
            command.add_argument("--to", dest="target", type=identifier)
        if action == "handoff":
            command.add_argument("target", type=identifier)
        if action == "requeue":
            command.add_argument("previous", type=identifier)
        if action in ("done", "block", "handoff", "requeue"):
            command.add_argument("note")
    return parser.parse_args()


def initialize():
    path = Path(tempfile.mkdtemp(prefix="codex-swarm-")).resolve() / "board.db"
    with sqlite3.connect(path) as database:
        database.executescript("""
            CREATE TABLE workspace (root TEXT NOT NULL);
            CREATE TABLE tasks (
                id TEXT PRIMARY KEY, goal TEXT, deps TEXT, files TEXT,
                state TEXT DEFAULT 'open', owner TEXT, target TEXT, note TEXT
            );
            CREATE TABLE events (
                seq INTEGER PRIMARY KEY, actor TEXT, action TEXT, task TEXT,
                target TEXT, note TEXT
            );
        """)
        database.execute("INSERT INTO workspace VALUES (?)", (str(Path.cwd()),))
    database.close()
    print(path)


def write_paths(root, names):
    paths = set()
    for name in names:
        path = (root / name).resolve()
        require(root in path.parents, f"Outside workspace: {name}")
        require(not path.exists() or path.is_file(), f"Expected a file: {name}")
        require(not any(char in name for char in "*?[]"), "Use exact file names")
        paths.add(str(path.relative_to(root)))
    return sorted(paths)


def snapshot(database):
    tasks = {}
    active = {}
    for row in database.execute("SELECT * FROM tasks ORDER BY rowid"):
        task = dict(row)
        task["deps"] = json.loads(task["deps"])
        task["files"] = json.loads(task["files"])
        tasks[task["id"]] = task
        if task["state"] == "active":
            active.update(dict.fromkeys(task["files"], task["id"]))
    for task in tasks.values():
        if task["state"] == "open":
            waiting = {dep for dep in task["deps"] if tasks[dep]["state"] != "done"}
            waiting.update(active[name] for name in task["files"] if name in active)
            task["waiting"] = sorted(waiting)
    return tasks


def transition(database, args, tasks, root):
    action, actor, key = args.action, args.actor, args.task
    target = getattr(args, "target", None)
    if action == "add":
        require(key not in tasks, "Duplicate task")
        require(args.goal.strip(), "Give a goal and acceptance check")
        require(all(dep in tasks for dep in args.after), "Add dependencies first")
        require(actor == "lead" or not args.write, "Ask lead for write scope")
        files = write_paths(root, args.write)
        database.execute(
            "INSERT INTO tasks (id,goal,deps,files,target) VALUES (?,?,?,?,?)",
            (key, args.goal, json.dumps(args.after), json.dumps(files), target),
        )
        return
    require(key in tasks, "Unknown task")
    task = tasks[key]
    if action == "claim":
        require(task["state"] == "open", "Task is not open")
        require(task["target"] in (None, actor), "Assigned to another peer")
        require(not task["waiting"], f"Waiting on {task['waiting']}")
        require(not any(item["owner"] == actor and item["state"] == "active"
                        for item in tasks.values()), "Finish or hand off your active task")
        require(write_paths(root, task["files"]) == task["files"], "Write paths changed")
        database.execute("UPDATE tasks SET state='active',owner=? WHERE id=?", (actor, key))
        return
    if action == "requeue":
        require(actor == "lead", "Only lead can recover work")
        previous = task["owner"] or task["target"]
        require(task["state"] != "done" and previous == args.previous, "State or owner changed")
        state, owner = "open", None
    else:
        require(task["state"] == "active" and task["owner"] == actor, "Not your active task")
        state = {"done": "done", "block": "blocked", "handoff": "open"}[action]
        owner = None if action == "handoff" else actor
    database.execute(
        "UPDATE tasks SET state=?,owner=?,target=?,note=? WHERE id=?",
        (state, owner, target, args.note, key),
    )


def run(database, args):
    database.row_factory = sqlite3.Row
    database.execute("BEGIN" if args.action == "sync" else "BEGIN IMMEDIATE")
    root = Path(database.execute("SELECT root FROM workspace").fetchone()[0])
    require(args.actor != "all", "all is reserved for broadcasts")
    target = getattr(args, "target", None)
    note = getattr(args, "note", None)
    require(note is None or note.strip(), "Supply evidence or a reason")
    if args.action == "sync":
        cursor = database.execute("SELECT coalesce(max(seq),0) FROM events").fetchone()[0]
        require(0 <= args.since <= cursor, "Invalid cursor for this run")
        events = database.execute(
            "SELECT * FROM events WHERE seq>? AND (action='post' OR action='handoff') ORDER BY seq",
            (args.since,),
        )
        messages = [dict(event) for event in events
                    if args.actor == "lead" or event["target"] in ("all", args.actor)]
        return dict(root=str(root), cursor=cursor, tasks=list(snapshot(database).values()),
                    messages=messages)
    if args.action != "post":
        require(target != "all", "Omit --to for an open task")
        transition(database, args, snapshot(database), root)
    event = database.execute(
        "INSERT INTO events (actor,action,task,target,note) VALUES (?,?,?,?,?)",
        (args.actor, args.action, getattr(args, "task", None), target, note),
    )
    return dict(seq=event.lastrowid, action=args.action, task=getattr(args, "task", None))


def main():
    args = arguments()
    if args is None:
        initialize()
        return
    database = sqlite3.connect(args.db.resolve().as_uri() + "?mode=rw",
                               uri=True, isolation_level=None, timeout=10)
    try:
        with database:
            result = run(database, args)
        print(json.dumps(result, ensure_ascii=False))
    finally:
        database.close()


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, sqlite3.Error) as error:
        sys.exit(f"board: {error}")
