#!/usr/bin/env python3
"""
Virtual PC workspace for Shareya AI Agent v2.

A sandboxed folder that acts as the assistant's own little PC:

    virtual_pc/
      Desktop/      Documents/    Downloads/    Projects/
      .system/      (task queue + state, managed by the module)

Everything is confined to that folder: paths that try to escape it
(``../``, absolute paths, symlinks pointing outside) are refused.
The terminal is a small built-in allowlist implemented in Python --
it never calls a real shell. Opening a browser URL, deleting a file
and overwriting a file all go through the owner's permission gate.

This is an original, permission-first module. It does not log in to
any account, does not automate browsers, and does not bypass anything.
Pure Python standard library.
"""

import datetime
import json
import os
import re
import shlex
import webbrowser
from pathlib import Path

PC_FOLDERS = ("Desktop", "Documents", "Downloads", "Projects")
SYSTEM_DIR = ".system"
QUEUE_FILE = "task_queue.json"
TERMINAL_COMMANDS = ("help", "pwd", "ls", "dir", "cat", "head", "wc",
                     "echo", "date", "whoami", "tree")
MAX_READ_BYTES = 200_000
MAX_SEARCH_BYTES = 100_000


class VirtualPCError(ValueError):
    """Raised for sandbox escapes and other refused operations."""


class VirtualPC:
    def __init__(self, root, confirm=None, log=None, planner=None,
                 opener=None):
        self.root = Path(root).expanduser()
        if not self.root.is_absolute():
            self.root = (Path.cwd() / self.root)
        self._confirm = confirm or (lambda what: False)
        self._log = log or (lambda action, detail="": None)
        self._planner = planner  # callable(task_text) -> [step, ...]
        self._opener = opener or webbrowser.open
        self.init()

    # -- setup / sandbox -------------------------------------------------
    def init(self):
        for name in PC_FOLDERS + (SYSTEM_DIR,):
            (self.root / name).mkdir(parents=True, exist_ok=True)
        self._log("pc-init", str(self.root))
        return self.root

    def _safe(self, name):
        """Resolve *name* inside the sandbox or raise VirtualPCError."""
        if name is None or str(name).strip() == "":
            return self.root.resolve()
        raw = str(name).strip()
        if os.path.isabs(raw) or re.match(r"^[A-Za-z]:[\\/]", raw):
            raise VirtualPCError(f"Blocked: absolute path cholbe na: {raw}")
        candidate = (self.root / raw)
        resolved_root = self.root.resolve()
        resolved = candidate.resolve()
        if resolved != resolved_root and resolved_root not in resolved.parents:
            raise VirtualPCError(
                f"Blocked: virtual PC-r baire jawa jabe na: {raw}")
        return resolved

    def _rel(self, path):
        return str(Path(path).relative_to(self.root.resolve())) or "."

    # -- files ------------------------------------------------------------
    def tree(self, name="."):
        base = self._safe(name)
        if not base.exists():
            raise VirtualPCError(f"Folder nai: {name}")
        lines = [self._rel(base) + "/"]
        for path in sorted(base.rglob("*")):
            if SYSTEM_DIR in path.relative_to(self.root.resolve()).parts:
                continue
            depth = len(path.relative_to(base).parts)
            lines.append("  " * depth + path.name +
                         ("/" if path.is_dir() else ""))
        self._log("pc-tree", name)
        return "\n".join(lines)

    def list_files(self, name="."):
        base = self._safe(name)
        if not base.exists():
            raise VirtualPCError(f"Folder nai: {name}")
        if base.is_file():
            return [self._rel(base)]
        out = []
        for path in sorted(base.rglob("*")):
            rel_parts = path.relative_to(self.root.resolve()).parts
            if SYSTEM_DIR in rel_parts:
                continue
            if path.is_file():
                out.append(self._rel(path))
        self._log("pc-list", name)
        return out

    def create_file(self, name, content="", overwrite=False):
        path = self._safe(name)
        if path == self.root.resolve() or path.is_dir():
            raise VirtualPCError(f"File banano jabe na ekhane: {name}")
        if path.exists() and not overwrite:
            if not self._confirm(f"virtual PC file overwrite: {name}"):
                return None
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        self._log("pc-create-file", name)
        return self._rel(path)

    def read_file(self, name):
        path = self._safe(name)
        if not path.is_file():
            raise VirtualPCError(f"File nai: {name}")
        data = path.read_bytes()[:MAX_READ_BYTES]
        self._log("pc-read-file", name)
        return data.decode("utf-8", errors="replace")

    def mkdir(self, name):
        path = self._safe(name)
        path.mkdir(parents=True, exist_ok=True)
        self._log("pc-mkdir", name)
        return self._rel(path)

    def delete_file(self, name):
        path = self._safe(name)
        if not path.is_file():
            raise VirtualPCError(f"File nai: {name}")
        if not self._confirm(f"virtual PC file delete: {name}"):
            return False
        path.unlink()
        self._log("pc-delete-file", name)
        return True

    def search(self, query, name="."):
        """Search file names and small text-file contents in the sandbox."""
        q = query.lower()
        hits = []
        for rel in self.list_files(name):
            if q in rel.lower():
                hits.append(f"{rel}  (name match)")
                continue
            path = self._safe(rel)
            try:
                if path.stat().st_size <= MAX_SEARCH_BYTES:
                    text = path.read_text(encoding="utf-8", errors="ignore")
                    for i, line in enumerate(text.splitlines(), 1):
                        if q in line.lower():
                            hits.append(f"{rel}:{i}: {line.strip()[:120]}")
                            break
            except OSError:
                continue
        self._log("pc-search", query[:80])
        return hits

    # -- task queue ---------------------------------------------------------
    @property
    def _queue_path(self):
        return self.root / SYSTEM_DIR / QUEUE_FILE

    def _load_queue(self):
        try:
            data = json.loads(self._queue_path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def _save_queue(self, items):
        self._queue_path.parent.mkdir(parents=True, exist_ok=True)
        self._queue_path.write_text(
            json.dumps(items, ensure_ascii=False, indent=2),
            encoding="utf-8")

    def queue_add(self, task):
        items = self._load_queue()
        entry = {
            "id": max((i.get("id", 0) for i in items), default=0) + 1,
            "task": task,
            "status": "pending",
            "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "steps": [],
            "result_file": "",
        }
        items.append(entry)
        self._save_queue(items)
        self._log("pc-queue-add", task[:80])
        return entry

    def queue_list(self):
        return self._load_queue()

    def _plan_steps(self, task):
        if self._planner is not None:
            try:
                steps = list(self._planner(task))
                if steps:
                    return steps
            except Exception:
                pass
        return [f"Task bujha: {task}",
                "Virtual PC Projects folder-e result sajano",
                "Boss-ke report kora"]

    def queue_run(self, task_id=None):
        """Run one pending task (or a specific id) step by step.

        Execution is deliberately local and safe: it plans the task,
        writes a result note into Projects/, and marks the queue entry
        done. Anything outward (post/upload/send/login) is recorded as
        a permission-needed step, never performed automatically.
        """
        items = self._load_queue()
        target = None
        for item in items:
            if task_id is not None and item.get("id") != task_id:
                continue
            if item.get("status") == "pending":
                target = item
                break
        if target is None:
            return None
        steps = self._plan_steps(target["task"])
        target["status"] = "running"
        target["steps"] = steps
        self._save_queue(items)
        stamp = datetime.datetime.now().isoformat(timespec="seconds")
        body = [f"# Task #{target['id']}: {target['task']}", "",
                f"Started: {stamp}", "", "## Plan steps"]
        body += [f"{i}. {s}" for i, s in enumerate(steps, 1)]
        body += ["", "## Execution",
                 "- Plan sajano hoyeche, result ei file-e save holo.",
                 "- Baire kichu pathano/post/upload/login korte hole "
                 "boss-er permission + login lagbe; nije nije hobe na.",
                 "", f"Finished: {datetime.datetime.now().isoformat(timespec='seconds')}"]
        rel = self.create_file(
            f"Projects/task-{target['id']:03d}-result.md",
            "\n".join(body) + "\n", overwrite=True)
        target["status"] = "done"
        target["result_file"] = rel or ""
        target["finished_at"] = datetime.datetime.now().isoformat(
            timespec="seconds")
        self._save_queue(items)
        self._log("pc-queue-run", f"#{target['id']} {target['task'][:60]}")
        return target

    def queue_run_all(self):
        done = []
        while True:
            item = self.queue_run()
            if item is None:
                return done
            done.append(item)

    # -- terminal (built-in allowlist, no real shell) ----------------------
    def terminal(self, command):
        if re.search(r"[;&|><`$\\]", command):
            return "Blocked: shell operator use kora jabe na."
        try:
            parts = shlex.split(command)
        except ValueError as exc:
            return f"Blocked: command bujha jay ni ({exc})."
        if not parts:
            return ""
        cmd, args = parts[0].lower(), parts[1:]
        if cmd not in TERMINAL_COMMANDS:
            return (f"Blocked: '{cmd}' allowlist-e nai. "
                    f"Allowlist: {', '.join(TERMINAL_COMMANDS)}")
        self._log("pc-terminal", command[:80])
        try:
            if cmd == "help":
                return "Commands: " + ", ".join(TERMINAL_COMMANDS)
            if cmd == "pwd":
                return "virtual_pc/"
            if cmd == "whoami":
                return "miku (virtual PC user)"
            if cmd == "date":
                return datetime.datetime.now().isoformat(timespec="seconds")
            if cmd == "echo":
                return " ".join(args)
            if cmd in ("ls", "dir"):
                target = args[0] if args else "."
                base = self._safe(target)
                if not base.exists():
                    return f"Folder nai: {target}"
                if base.is_file():
                    return self._rel(base)
                names = [p.name + ("/" if p.is_dir() else "")
                         for p in sorted(base.iterdir())
                         if p.name != SYSTEM_DIR]
                return "\n".join(names) or "(khali)"
            if cmd == "tree":
                return self.tree(args[0] if args else ".")
            if cmd == "cat":
                if not args:
                    return "Usage: cat <file>"
                return self.read_file(args[0])
            if cmd == "head":
                if not args:
                    return "Usage: head <file>"
                return "\n".join(self.read_file(args[0]).splitlines()[:10])
            if cmd == "wc":
                if not args:
                    return "Usage: wc <file>"
                text = self.read_file(args[0])
                return (f"{len(text.splitlines())} lines, "
                        f"{len(text.split())} words, {len(text)} chars  {args[0]}")
        except VirtualPCError as exc:
            return str(exc)
        return ""

    # -- browser-open helper (permission first, no automation) -------------
    def open_url(self, url):
        if not re.match(r"^https?://[^\s]+$", url or ""):
            return "Blocked: sudhu http/https URL open hobe."
        if not self._confirm(f"browser-e URL open kora: {url}"):
            self._log("pc-open-denied", url)
            return "Permission deya hoyni, browser open hoyni."
        try:
            ok = bool(self._opener(url))
        except Exception as exc:  # no browser available etc.
            self._log("pc-open-error", f"{url} {exc}"[:120])
            return f"Browser open holo na: {exc}"
        self._log("pc-open-url", url)
        return f"Browser-e open kora hoyeche: {url}" if ok else \
            f"Browser open request pathano hoyeche: {url}"

    # -- daily work report ---------------------------------------------------
    def summary(self):
        counts = {}
        for name in PC_FOLDERS:
            counts[name] = len(self.list_files(name))
        queue = self._load_queue()
        by_status = {}
        for item in queue:
            by_status[item.get("status", "?")] = \
                by_status.get(item.get("status", "?"), 0) + 1
        return {"folders": counts, "queue": by_status,
                "total_files": sum(counts.values())}

    def daily_work_report(self, save=True):
        today = datetime.date.today().isoformat()
        info = self.summary()
        queue = self._load_queue()
        lines = [f"# Virtual PC Daily Work Report — {today}", "",
                 f"Total files: {info['total_files']}"]
        for name in PC_FOLDERS:
            lines.append(f"- {name}/: {info['folders'][name]} file")
            for rel in self.list_files(name):
                lines.append(f"  - {rel}")
        lines += ["", "## Task queue",
                  f"Status: {info['queue'] or 'khali'}"]
        for item in queue:
            lines.append(f"- #{item['id']} [{item['status']}] {item['task']}"
                         + (f" -> {item['result_file']}"
                            if item.get("result_file") else ""))
        text = "\n".join(lines) + "\n"
        if save:
            rel = self.create_file(
                f"Documents/daily-work-report-{today}.md", text,
                overwrite=True)
            self._log("pc-daily-report", today)
            return rel, text
        return None, text

    def demo(self):
        """Offline mock demo of the whole module; returns report lines."""
        out = []
        out.append("Virtual PC ready: " + ", ".join(
            f + "/" for f in PC_FOLDERS))
        rel = self.create_file(
            "Documents/demo-note.txt",
            "Assalamu Alaikum Boss, eta virtual PC demo note.\n"
            "Blog, YouTube, Facebook kajer file ekhane sajano thakbe.\n",
            overwrite=True)
        out.append(f"File banano: {rel}")
        out.append("Search 'demo': " +
                   "; ".join(self.search("demo")) )
        task = self.queue_add("Blog draft banaw Bangladesh weather niye")
        out.append(f"Queue-te task #{task['id']} add holo")
        done = self.queue_run(task["id"])
        out.append(f"Task #{done['id']} done, result: {done['result_file']}")
        out.append("Terminal ls Documents: " +
                   self.terminal("ls Documents").replace("\n", ", "))
        rel, _ = self.daily_work_report()
        out.append(f"Daily work report: {rel}")
        return out
