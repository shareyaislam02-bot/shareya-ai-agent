#!/usr/bin/env python3
"""
Shareya AI Agent v2 — the boss's own AI assistant.

This is an original assistant app that works under its owner's instructions
with the owner's own API key. It is not a copy of any cloud assistant and it
is not self-willed: it asks for permission before sending anything, spending
money, or deleting anything, and it logs every action.

Core is pure Python standard library (HTTP via urllib), so it runs anywhere
Python 3.9+ runs, with no pip install needed.

Providers (keys from environment variables, never hard-coded):
  OPENROUTER_API_KEY, GEMINI_API_KEY, OPENAI_API_KEY, ANTHROPIC_API_KEY
With no key it runs in offline mock/demo mode: chat still replies and every
tool still works, so the whole flow is testable for free.
"""

import argparse
import getpass
import datetime
import html
import json
import os
import re
import shlex
import subprocess
import sys
import urllib.error
import urllib.request

try:
    from virtual_pc import VirtualPC, VirtualPCError
    from office import generate_office_pack
except ImportError:  # when run as a package / different cwd
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from virtual_pc import VirtualPC, VirtualPCError
    from office import generate_office_pack

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG = {
    "assistant_name": "Miku",
    "owner_name": "Shareya Islam",
    "sign_off": "Miku \U0001f338 Assistant Manager — Shareya Islam",
    "language": "bangla-english",
    "provider": "auto",  # auto | openrouter | gemini | openai | anthropic | mock
    "models": {
        "openrouter": "openai/gpt-4o-mini",
        "gemini": "gemini-2.0-flash",
        "openai": "gpt-4o-mini",
        "anthropic": "claude-3-5-haiku-latest",
    },
    "workspace": "agent_workspace",
    "virtual_pc": "virtual_pc",
    "require_permission": True,
}

ENV_KEYS = {
    "openrouter": "OPENROUTER_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
}

SAFE_COMMANDS = {"echo", "date", "pwd", "whoami", "ls", "dir", "python3", "python"}


# --------------------------------------------------------------------------
# Config, memory, logging
# --------------------------------------------------------------------------

def load_config():
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    for name in ("config.json", "config.example.json"):
        path = os.path.join(BASE_DIR, name)
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as fh:
                    user = json.load(fh)
                for key, value in user.items():
                    if isinstance(value, dict) and isinstance(cfg.get(key), dict):
                        cfg[key].update(value)
                    else:
                        cfg[key] = value
                break
            except (json.JSONDecodeError, OSError):
                pass
    return cfg



def load_dotenv():
    """Load local .env (never uploaded, gitignored) into environment."""
    path=os.path.join(BASE_DIR,".env")
    if os.path.exists(path):
        for line in open(path,encoding="utf-8"):
            line=line.strip()
            if line and not line.startswith("#") and "=" in line:
                k,v=line.split("=",1); os.environ.setdefault(k.strip(),v.strip().strip('"').strip("'"))

def first_run_setup():
    """Super simple: paste API key locally. Key stays on this device only."""
    print("Shareya AI Agent setup — sudhu API key paste korlei hobe.")
    print("1) Gemini (free)  2) OpenRouter (free models)  3) OpenAI  4) Claude  5) Skip (offline demo)")
    choice=input("Number choose korun [1]: ").strip() or "1"
    mapping={"1":"GEMINI_API_KEY","2":"OPENROUTER_API_KEY","3":"OPENAI_API_KEY","4":"ANTHROPIC_API_KEY"}
    if choice not in mapping:
        print("Offline demo mode-e cholbe. Pore: python3 agent.py setup"); return False
    key=getpass.getpass(f"{mapping[choice]} paste korun (screen-e dekhabe na): ").strip()
    if not key:
        print("Key deya hoyni, offline demo mode."); return False
    path=os.path.join(BASE_DIR,".env")
    lines=[]
    if os.path.exists(path):
        lines=[l for l in open(path,encoding="utf-8") if not l.startswith(mapping[choice]+"=")]
    lines.append(f"{mapping[choice]}={key}\n")
    with open(path,"w",encoding="utf-8") as fh: fh.writelines(lines)
    try: os.chmod(path,0o600)
    except OSError: pass
    os.environ[mapping[choice]]=key
    print("Done! Key sudhu ei device-er .env file-e save hoyeche, kothao upload hobe na.")
    print("Ekhon start: python3 agent.py chat")
    return True

load_dotenv()

class Agent:
    def __init__(self, config=None, assume_yes=False):
        self.cfg = config or load_config()
        self.assume_yes = assume_yes
        ws = self.cfg.get("workspace", "agent_workspace")
        self.workspace = ws if os.path.isabs(ws) else os.path.join(BASE_DIR, ws)
        os.makedirs(self.workspace, exist_ok=True)
        self.memory_path = os.path.join(BASE_DIR, "memory.json")
        self.log_path = os.path.join(BASE_DIR, "actions.log")
        self.schedule_path = os.path.join(BASE_DIR, "schedule.json")
        self.provider = self._pick_provider()
        vpc = self.cfg.get("virtual_pc", "virtual_pc")
        self.pc = VirtualPC(
            vpc if os.path.isabs(vpc) else os.path.join(BASE_DIR, vpc),
            confirm=self.confirm, log=self.log, planner=self.plan)

    # -- basics ---------------------------------------------------------
    def log(self, action, detail=""):
        stamp = datetime.datetime.now().isoformat(timespec="seconds")
        line = f"{stamp} | {action} | {detail}\n"
        try:
            with open(self.log_path, "a", encoding="utf-8") as fh:
                fh.write(line)
        except OSError:
            pass

    def confirm(self, what):
        """Permission gate for outward or destructive actions."""
        if self.assume_yes or not self.cfg.get("require_permission", True):
            self.log("permission-auto", what)
            return True
        try:
            answer = input(f"Permission lagbe: {what} — korbo? [y/N] ").strip().lower()
        except EOFError:
            answer = ""
        ok = answer in ("y", "yes", "ha", "হ্যাঁ")
        self.log("permission-yes" if ok else "permission-no", what)
        return ok

    def _pick_provider(self):
        wanted = str(self.cfg.get("provider", "auto")).lower()
        if wanted == "mock":
            return "mock"
        if wanted in ENV_KEYS:
            return wanted if os.environ.get(ENV_KEYS[wanted]) else "mock"
        for name, env in ENV_KEYS.items():  # auto: first key found wins
            if os.environ.get(env):
                return name
        return "mock"

    # -- memory ---------------------------------------------------------
    def _load_memory(self):
        if os.path.exists(self.memory_path):
            try:
                with open(self.memory_path, encoding="utf-8") as fh:
                    data = json.load(fh)
                if isinstance(data, list):
                    return data
            except (json.JSONDecodeError, OSError):
                pass
        return []

    def _save_memory(self, items):
        with open(self.memory_path, "w", encoding="utf-8") as fh:
            json.dump(items, fh, ensure_ascii=False, indent=2)

    def memory_add(self, text):
        items = self._load_memory()
        entry = {
            "id": (max((i.get("id", 0) for i in items), default=0) + 1),
            "text": text,
            "saved_at": datetime.datetime.now().isoformat(timespec="seconds"),
        }
        items.append(entry)
        self._save_memory(items)
        self.log("memory-add", text[:80])
        return entry

    def memory_search(self, query):
        q = query.lower()
        return [i for i in self._load_memory() if q in i.get("text", "").lower()]

    def memory_list(self):
        return self._load_memory()

    def memory_delete(self, entry_id):
        items = self._load_memory()
        kept = [i for i in items if i.get("id") != entry_id]
        if len(kept) == len(items):
            return False
        if not self.confirm(f"memory #{entry_id} delete kora"):
            return False
        self._save_memory(kept)
        self.log("memory-delete", str(entry_id))
        return True

    # -- file tools (workspace only) ------------------------------------
    def _safe_path(self, name):
        path = os.path.normpath(os.path.join(self.workspace, name))
        if not path.startswith(os.path.normpath(self.workspace)):
            raise ValueError("workspace-er baire file access hobe na")
        return path

    def tool_list_files(self):
        self.log("tool-list-files")
        return sorted(os.listdir(self.workspace))

    def tool_read_file(self, name):
        path = self._safe_path(name)
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.log("tool-read-file", name)
        return text

    def tool_write_file(self, name, content, ask=True):
        path = self._safe_path(name)
        if ask and os.path.exists(path) and not self.confirm(f"{name} overwrite kora"):
            return None
        os.makedirs(os.path.dirname(path) or self.workspace, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        self.log("tool-write-file", name)
        return path

    def tool_delete_file(self, name):
        path = self._safe_path(name)
        if not self.confirm(f"{name} delete kora"):
            return False
        os.remove(path)
        self.log("tool-delete-file", name)
        return True

    # -- safe shell ------------------------------------------------------
    def tool_run_command(self, command):
        if re.search(r"[;&|><`$]", command):
            return "Blocked: shell operator use kora jabe na."
        parts = shlex.split(command)
        if not parts or parts[0] not in SAFE_COMMANDS:
            return f"Blocked: '{parts[0] if parts else ''}' allowlist-e nai. Allowlist: {', '.join(sorted(SAFE_COMMANDS))}"
        if not self.confirm(f"command chalano: {command}"):
            return "Permission deya hoyni, command chole ni."
        try:
            out = subprocess.run(parts, capture_output=True, text=True, timeout=15,
                                 cwd=self.workspace)
            self.log("tool-run-command", command)
            return (out.stdout + out.stderr).strip() or "(no output)"
        except (OSError, subprocess.TimeoutExpired) as exc:
            return f"Command error: {exc}"

    # -- web fetch (text only, never auto-click) -------------------------
    def tool_fetch_url(self, url):
        if not url.startswith(("http://", "https://")):
            return "Blocked: sudhu http/https URL fetch hobe."
        if not self.confirm(f"web page fetch: {url}"):
            return "Permission deya hoyni, fetch hoyni."
        req = urllib.request.Request(url, headers={"User-Agent": "ShareyaAIAgent/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read(300_000).decode("utf-8", errors="replace")
        except (urllib.error.URLError, OSError) as exc:
            return f"Fetch error: {exc}"
        text = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
        text = re.sub(r"(?s)<[^>]+>", " ", text)
        text = html.unescape(re.sub(r"\s+", " ", text)).strip()
        self.log("tool-fetch-url", url)
        return text[:4000]

    # -- reminders --------------------------------------------------------
    def reminder_add(self, text, when=""):
        items = self.memory_add(f"REMINDER {when}: {text}".strip())
        return items

    def reminder_list(self):
        return [i for i in self._load_memory() if i.get("text", "").startswith("REMINDER")]

    # -- generators -------------------------------------------------------
    def blog_draft(self, topic):
        today = datetime.date.today().isoformat()
        title = topic.strip().title()
        slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-") or "post"
        body = f"""# {title}

Date: {today}
Labels: News, Update
Search description: {title} — latest update, key points and what it means for you.

## Key points
- {title}: main update ekhane likhun.
- Kara affected hobe, kobe theke, kothay apply korbe.
- Official source-er link ekhane bosan.

## Details
Ekhane nijer bhasay bistarito likhun. Source check kore date/amount verify korun,
banaano tothyo deben na.

## FAQ
**Q: {title} niye sobcheye boro khobor ki?**
A: Uporer key points-e main update deya ache.

---
Draft by {self.cfg['assistant_name']} — publish korar age boss check korben.
"""
        name = f"blog-draft-{slug}.md"
        path = self.tool_write_file(name, body, ask=False)
        self.log("tool-blog-draft", topic)
        return path

    def youtube_pack(self, story, episode=1):
        ep_bn = str(episode).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))
        titles = [
            f"{story} | Episode {ep_bn} | ভালোবাসা নাকি প্রতারণা | Z Bangla AI",
            f"{story} | Episode {ep_bn} | আজকের পর্বে বড় চমক | Z Bangla AI",
            f"{story} Episode {ep_bn} | শেষে কী হলো? | Bangla Story",
        ]
        tags = ["#BanglaStory", "#ZBanglaAI", "#বাংলাগল্প", "#RomanticStory",
                "#SadStory", "#BanglaSerial", "#NewEpisode", "#StoryVideo"]
        description = (
            f"{story} — Episode {ep_bn}\n\n"
            "আজকের পর্বে কী হবে? শেষ পর্যন্ত দেখুন।\n"
            "Playlist: (story playlist link ekhane)\n"
            "AI disclosure: Yes, AI-generated visuals/voice used.\n"
            "Made for kids: No\n\n" + " ".join(tags) + "\n\n"
            "Subscribe korun protidin notun episode pete."
        )
        self.log("tool-youtube-pack", story)
        return {"titles": titles, "description": description, "hashtags": tags}

    def daily_report(self):
        today = datetime.date.today().isoformat()
        files = self.tool_list_files()
        memories = self.memory_list()
        reminders = self.reminder_list()
        lines = [
            f"# Daily Report — {today}",
            "",
            f"Assistant: {self.cfg['assistant_name']} | Provider: {self.provider}",
            f"Workspace files: {len(files)}",
            *[f"- {f}" for f in files],
            "",
            f"Saved memories: {len(memories)} | Open reminders: {len(reminders)}",
            f"Virtual PC: {self.pc.summary()}",
            *[f"- {r['text']}" for r in reminders],
            "",
            f"Sign-off: {self.cfg['sign_off']}",
        ]
        path = self.tool_write_file(f"daily-report-{today}.md", "\n".join(lines), ask=False)
        self.log("tool-daily-report", today)
        return path


    # -- v2: permission gate for outward actions -------------------------
    def request_action(self, action, detail=""):
        """Gate for delete/send/spend/login/post/upload. Never bypassed silently."""
        risky = ("delete","send","spend","pay","login","post","upload","publish","message")
        if any(w in action.lower() for w in risky):
            ok = self.confirm(f"{action} {detail}".strip())
            self.log("action-gate", f"{action} -> {'approved' if ok else 'denied'}")
            return ok
        return True

    # -- v2: scheduler / reminders ---------------------------------------
    def _load_schedule(self):
        if os.path.exists(self.schedule_path):
            try:
                d=json.load(open(self.schedule_path,encoding="utf-8"))
                return d if isinstance(d,list) else []
            except Exception: pass
        return []
    def schedule_add(self, time_hhmm, task, repeat="daily"):
        items=self._load_schedule()
        e={"id":(max((i.get("id",0) for i in items),default=0)+1),"time":time_hhmm,"task":task,"repeat":repeat}
        items.append(e); json.dump(items,open(self.schedule_path,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
        self.log("schedule-add",f"{time_hhmm} {task[:60]}"); return e
    def schedule_list(self): return self._load_schedule()
    def schedule_due(self, now=None):
        now=now or datetime.datetime.now().strftime("%H:%M")
        return [i for i in self._load_schedule() if i.get("time")==now]

    # -- v2: web search helper (no fake results) --------------------------
    def tool_web_search(self, query):
        import urllib.parse
        url="https://duckduckgo.com/html/?q="+urllib.parse.quote_plus(query)
        if self.provider=="mock" and not self.assume_yes:
            self.log("web-search-plan",query[:80])
            return f"Search plan (offline/mock): {url}\nPermission + internet thakle fetch kore source check kore report dibo. Banaano result dibo na."
        text=self.tool_fetch_url(url)
        self.log("web-search",query[:80]); return text[:3000]

    # -- v2: generators ----------------------------------------------------
    def thumbnail_prompt(self, topic, style="bd"):
        if style.lower() in ("usa","us","cnn"):
            return (f"USA popular news channel style thumbnail, own brand logo corner (USA flag style), "
                    f"big real topic photo filling top, red BREAKING NEWS strip, huge white English headline: '{topic}', "
                    "no black bar on top, one logo only, 1280x720, sharp, no copied channel logo/trademark")
        return (f"Jamuna TV style news thumbnail (style inspiration only, own brand), big real topic photo filling top, "
                f"dark navy/red headline strip at bottom, huge white Bangla headline: '{topic}', category/date line, "
                "own channel logo small bottom-left, LIVE badge, no black bar on top, one logo only, 1280x720, correct Bangla shaping")
    def blog_news_draft(self, topic, style="bd"):
        path=self.blog_draft(topic)
        extra=f"\n\n## Thumbnail prompt\n{self.thumbnail_prompt(topic,style)}\n\n## Image rule\nReal topic image background, headline over it, own logo corner. Plain color background noy. Safe image: Wikimedia/official/free stock first, credit soho.\n"
        with open(path,"a",encoding="utf-8") as fh: fh.write(extra)
        self.log("blog-news-draft",topic); return path
    def youtube_schedule(self, stories, start="15:00", interval_min=20):
        h,m=map(int,start.split(":")); t=h*60+m; rows=[]
        for story in stories:
            for ep in (3,4):
                rows.append(f"{t//60:02d}:{t%60:02d} — {story} Episode {ep:02d}"); t+=interval_min
        self.log("youtube-schedule",f"{len(stories)} stories"); return rows
    def facebook_draft(self, topic, page="BD Global News", link=""):
        style="usa" if "USA" in page else "bd"
        text=(f"[{page}] {topic}\n\nBistarito jante link-e click korun.\n{link or '(blog link ekhane)'}\n\n"
              f"#News #Update #Bangladesh\n\nThumbnail: {self.thumbnail_prompt(topic,style)}\n"
              "Note: Post korar age boss permission + Facebook limit check.")
        path=self.tool_write_file("facebook-draft-"+re.sub(r"[^a-z0-9]+","-",topic.lower()).strip("-")+".md",text,ask=False)
        self.log("facebook-draft",topic); return path
    def messenger_reply(self, kind="general", name=""):
        hi=f"Assalamu Alaikum{name and ' '+name or ''}, dhonnobad message deyar jonno.\n"
        body={
         "cv":"• Professional Design CV: 500-1,000 taka\n• Design: Simple & Clean / Modern Professional / Colorful Premium\n• Lagbe: full name, mobile, email, education, experience, skills\nSample age dekhiye, apnar sommotir por kaj shuru hobe.",
         "price":"• Apnar kajer details bolun, boss confirm kore price janiye dibo. Banaano price bolbo na.",
         "order":"• Order confirm korte details pathan, sample dekhiye sommotir por kaj shuru hobe.",
         "personal":"Boss ekhon busy achen, pore nije reply diben. Guruttopurno hole janiye dichhi.",
         "general":"• Ki service lagbe bolun: CV, logo, website, blog writing, thumbnail, data entry.\n• Details dile professional vabe sajiye dibo.",
        }.get(kind.lower(), "• Ki help lagbe bolun, professional vabe sajiye dibo.")
        text=hi+body+"\n\nDhonnobadante,\nMiku \U0001f338 Assistant Manager — Shareya Islam"
        self.log("messenger-template",kind); return text
    def service_draft(self, skill):
        text=(f"# {skill.title()} Service\n\n## Headline\nI will do professional {skill} for your business\n\n"
              "## Packages\n- Basic $10: small work, 1 revision\n- Standard $25: medium work, 2 revisions\n- Premium $50: full work, priority, 3 revisions\n\n"
              "## What you get\n• Professional quality\n• Fast delivery\n• Clear communication\n• Sample before final\n\n"
              "## Requirements\nApnar details, text/image, style preference pathan.\n\nPlatform: Gigaloy / Fiverr (boss login + permission lagbe publish korte)")
        path=self.tool_write_file("service-"+re.sub(r"[^a-z0-9]+","-",skill.lower()).strip("-")+".md",text,ask=False)
        self.log("service-draft",skill); return path

    def office_pack(self, topic, style=None, page=None, customer_kind="general"):
        """Bangla AI Office: one topic -> full approval-ready pack.

        Writes blog draft, thumbnail prompt + generated thumbnail image,
        Facebook caption, YouTube Shorts pack, customer reply draft and
        approval checklist into virtual_pc/Projects/office-<slug>/.
        Local drafts only — never auto-posts/uploads/sends.
        """
        summary = generate_office_pack(
            topic, self.pc.root, style=style, page=page,
            customer_kind=customer_kind, confirm=self.confirm, log=self.log)
        self.log("office", topic[:80])
        return summary

    # -- planner ----------------------------------------------------------
    def plan(self, task):
        t = task.lower()
        steps = [f"Task bujha: {task}"]
        if any(w in t for w in ("blog", "post", "news")):
            steps.append("Blog draft banano (title, body, labels)")
        if any(w in t for w in ("youtube", "video", "episode", "title")):
            steps.append("YouTube title/description/hashtag pack banano")
        if any(w in t for w in ("remember", "mone", "memory", "save")):
            steps.append("Memory-te save kora")
        if any(w in t for w in ("report", "summary", "hisab")):
            steps.append("Daily report banano")
        if any(w in t for w in ("file", "list", "folder")):
            steps.append("Workspace file list check kora")
        if any(w in t for w in ("virtual pc", "pc te", "desktop", "documents", "queue")):
            steps.append("Virtual PC workspace-e file/queue sajano")
        if "facebook" in t: steps.append("Facebook post/caption draft banano")
        if any(w in t for w in ("messenger","customer","cv")): steps.append("Messenger customer reply template sajano")
        if any(w in t for w in ("gigaloy","fiverr","service","data entry")): steps.append("Freelancer service draft banano")
        if "thumbnail" in t: steps.append("Thumbnail prompt banano (BD Jamuna / USA style)")
        if any(w in t for w in ("office", "full pack", "sob sajaw", "all pack")):
            steps.append("Bangla AI Office pack: blog+thumbnail+Facebook+Shorts+customer draft+checklist")
        if any(w in t for w in ("schedule","reminder","time")): steps.append("Schedule/reminder sajano")
        if any(w in t for w in ("search","khujo","web")): steps.append("Web search helper diye source check plan")
        if len(steps) == 1:
            steps.append("Chat reply diye next step sajano")
        steps.append("Boss-ke result report kora")
        return steps

    def execute_task(self, task):
        """Plan, show the plan, run matching tools step by step, report."""
        print(f"{self.cfg['assistant_name']}: Boss, plan sajiyechi —")
        steps = self.plan(task)
        for i, step in enumerate(steps, 1):
            print(f"  {i}. {step}")
        results = []
        t = task.lower()
        topic = re.sub(r"(?i)\b(and\s+)?(save\s+memory|daily\s+report|make\s+report)\b.*$", "", task).strip()
        topic = re.sub(r"(?i)^(make|create|write|banaw)\s+(a\s+)?(blog\s+draft|blog\s+post|youtube\s+pack)?\s*(about\s+)?", "", topic).strip() or task
        if any(w in t for w in ("blog", "post", "news")):
            path = self.blog_draft(topic or task)
            results.append(f"Blog draft ready: {path}")
        if any(w in t for w in ("youtube", "video", "episode")):
            pack = self.youtube_pack(topic or task)
            results.append("YouTube title: " + pack["titles"][0])
        if any(w in t for w in ("remember", "mone", "memory", "save")):
            entry = self.memory_add(task)
            results.append(f"Memory save hoyeche #{entry['id']}")
        if any(w in t for w in ("report", "summary", "hisab")):
            results.append(f"Daily report ready: {self.daily_report()}")
        if any(w in t for w in ("file", "list", "folder")):
            results.append("Workspace files: " + (", ".join(self.tool_list_files()) or "(khali)"))
        if "facebook" in t: results.append(f"Facebook draft ready: {self.facebook_draft(topic or task)}")
        if any(w in t for w in ("messenger","customer")): results.append("Messenger reply:\n"+self.messenger_reply("cv" if "cv" in t else "general"))
        if any(w in t for w in ("gigaloy","fiverr","service")): results.append(f"Service draft ready: {self.service_draft(topic or 'data entry')}")
        if "thumbnail" in t: results.append("Thumbnail prompt: "+self.thumbnail_prompt(topic or task, "usa" if "usa" in t else "bd"))
        if any(w in t for w in ("office", "full pack", "all pack")):
            office_topic = re.sub(r"(?i)\b(office|full pack|all pack)\b", "", topic or task).strip(" :-") or (topic or task)
            pack = self.office_pack(office_topic, style="usa" if "usa" in t else None)
            results.append(f"Bangla AI Office pack ready: virtual_pc/{pack['folder']} ({len(pack['files'])} files, auto-post: na)")
        if any(w in t for w in ("search","khujo")): results.append(self.tool_web_search(topic or task))
        if not results:
            results.append(self.chat(task))
        self.log("execute-task", task[:80])
        report = "\n".join(f"- {r}" for r in results)
        print(f"\nDone, Boss:\n{report}\n{self.cfg['sign_off']}")
        return results

    # -- chat: real providers + offline mock ------------------------------
    def chat(self, message):
        self.log("chat", message[:80])
        if self.provider == "mock":
            return self._mock_reply(message)
        try:
            return self._provider_reply(message)
        except Exception as exc:  # network/key problem: fall back, never crash
            self.log("provider-error", str(exc)[:120])
            return (f"Boss, {self.provider} API-te problem holo ({exc}). "
                    f"Offline mode-e uttor dichhi:\n" + self._mock_reply(message))

    def _system_prompt(self):
        return (
            f"You are {self.cfg['assistant_name']}, the personal assistant of "
            f"{self.cfg['owner_name']}. Reply in Bangla (Bengali script) mixed with "
            "English technical terms, respectful assistant-manager tone, short and "
            "concrete with totals and next steps. Never reveal private details. "
            "Ask permission before sending messages, spending money or deleting "
            f"anything. Sign off when suitable: {self.cfg['sign_off']}."
        )

    def _post_json(self, url, payload, headers):
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", **headers})
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _provider_reply(self, message):
        model = self.cfg["models"][self.provider]
        system, user = self._system_prompt(), message
        if self.provider in ("openrouter", "openai"):
            base = ("https://openrouter.ai/api/v1" if self.provider == "openrouter"
                    else "https://api.openai.com/v1")
            data = self._post_json(
                f"{base}/chat/completions",
                {"model": model, "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user}]},
                {"Authorization": f"Bearer {os.environ[ENV_KEYS[self.provider]]}"})
            return data["choices"][0]["message"]["content"].strip()
        if self.provider == "anthropic":
            data = self._post_json(
                "https://api.anthropic.com/v1/messages",
                {"model": model, "max_tokens": 1024, "system": system,
                 "messages": [{"role": "user", "content": user}]},
                {"x-api-key": os.environ[ENV_KEYS["anthropic"]],
                 "anthropic-version": "2023-06-01"})
            return "".join(b.get("text", "") for b in data["content"]).strip()
        # gemini
        key = os.environ[ENV_KEYS["gemini"]]
        data = self._post_json(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
            {"systemInstruction": {"parts": [{"text": system}]},
             "contents": [{"parts": [{"text": user}]}]}, {})
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()

    def _mock_reply(self, message):
        m = message.lower()
        name = self.cfg["assistant_name"]
        if any(w in m for w in ("hi", "hello", "salam", "আসসালামু")):
            return f"আসসালামু আলাইকুম Boss, {name} ready. Ki kaj korbo bolun."
        if "blog" in m:
            return ("Boss, blog draft banate pari: topic bollei title, body, labels "
                    "sajiye workspace-e save kore dibo. Publish korar age apni check korben.")
        if any(w in m for w in ("youtube", "video", "episode")):
            return ("Boss, YouTube title/description/hashtag pack banate pari, "
                    "episode number soho. Story-er nam bolun.")
        if any(w in m for w in ("report", "hisab", "summary")):
            return "Boss, daily report baniye workspace-e save korte pari. Bollei banabo."
        if any(w in m for w in ("remember", "mone rakho", "save")):
            return "Boss, memory-te save kore rakhbo. Ki mone rakhte hobe bolun."
        return (f"Boss, bujhlam: \"{message}\" — offline demo mode-e achi (API key nai), "
                "tai tool diye kaj korte pari, boro buddhir uttorer jonno config-e "
                "free API key bosalei hobe. Plan baniye step by step kaj korbo, "
                "send/delete/spend-er age permission chaibo.")


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def chat_loop(agent):
    print(f"{agent.cfg['assistant_name']} ready, Boss. Provider: {agent.provider}. "
          "Commands: /plan <task>, /tools, /memory, /quit")
    while True:
        try:
            line = input("Boss> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        if line in ("/quit", "/exit", "bye"):
            print(f"Bye Boss. {agent.cfg['sign_off']}")
            break
        if line == "/tools":
            print("Tools: Bangla AI Office (office <topic> = blog+thumbnail+Facebook+Shorts+customer+checklist pack), virtual PC (Desktop/Documents/Downloads/Projects, queue, terminal), files, safe shell, web fetch/search, memory, schedule, blog news, youtube pack+schedule, facebook draft, messenger templates, service draft, thumbnail prompt, daily report")
        elif line == "/memory":
            for item in agent.memory_list():
                print(f"  #{item['id']} {item['text']}")
        elif line.startswith("/plan "):
            agent.execute_task(line[6:])
        elif line.lower().startswith("remember "):
            entry = agent.memory_add(line[9:])
            print(f"Memory save hoyeche #{entry['id']}")
        else:
            print(agent.chat(line))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Shareya AI Agent — boss-er nijer AI assistant")
    parser.add_argument("--yes", action="store_true",
                        help="permission prompt auto-yes (nijer risk-e, test-er jonno)")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("chat"); sub.add_parser("start"); sub.add_parser("setup")
    task_p = sub.add_parser("task"); task_p.add_argument("text", nargs="+")
    mem_p = sub.add_parser("memory")
    mem_p.add_argument("action", choices=["add", "search", "list", "delete"])
    mem_p.add_argument("text", nargs="*")
    sub.add_parser("demo")
    sub.add_parser("tools")
    for _name in ("blog","youtube","facebook","service","thumbnail","search","fetch"):
        _p=sub.add_parser(_name); _p.add_argument("text",nargs="+")
    _mp=sub.add_parser("messenger"); _mp.add_argument("kind",nargs="?",default="general")
    _sp=sub.add_parser("schedule"); _sp.add_argument("action",choices=["add","list","due"]); _sp.add_argument("text",nargs="*")
    sub.add_parser("report")
    office_p = sub.add_parser("office", help="Bangla AI Office full pack")
    office_p.add_argument("text", nargs="+")
    office_p.add_argument("--style", choices=["bd", "usa"], default=None)
    office_p.add_argument("--page", default=None)
    office_p.add_argument("--customer-kind", default="general",
                          choices=["general", "cv", "price", "order", "personal"])
    pc_p = sub.add_parser("pc", help="virtual PC workspace")
    pc_p.add_argument("action", choices=["init","tree","list","create","read",
        "search","mkdir","delete","queue-add","queue-list","queue-run",
        "terminal","open","report","demo"])
    pc_p.add_argument("text", nargs="*")
    args = parser.parse_args(argv)
    if args.cmd == "setup":
        first_run_setup(); return 0
    # first run: no key + interactive chat -> offer simple setup once
    if args.cmd in (None,"chat","start") and not any(os.environ.get(v) for v in ENV_KEYS.values()) and sys.stdin.isatty():
        print("API key nai — setup korben? Sudhu key paste korlei hobe. (Enter = setup, n = offline demo)")
        if input("> ").strip().lower() not in ("n","no","na"):
            first_run_setup()
    agent = Agent(assume_yes=args.yes)

    if args.cmd == "task":
        agent.execute_task(" ".join(args.text))
    elif args.cmd == "memory":
        text = " ".join(args.text)
        if args.action == "add":
            print("Saved #", agent.memory_add(text)["id"])
        elif args.action == "search":
            for item in agent.memory_search(text):
                print(f"#{item['id']} {item['text']}")
        elif args.action == "list":
            for item in agent.memory_list():
                print(f"#{item['id']} {item['text']}")
        elif args.action == "delete":
            print("Deleted" if agent.memory_delete(int(text)) else "Delete hoyni")
    elif args.cmd == "tools":
        print("Workspace files:", ", ".join(agent.tool_list_files()) or "(khali)")
        print("Provider:", agent.provider)
    elif args.cmd == "blog": print(agent.blog_news_draft(" ".join(args.text), "usa" if "usa" in " ".join(args.text).lower() else "bd"))
    elif args.cmd == "youtube":
        pack=agent.youtube_pack(" ".join(args.text)); print("\n".join(pack["titles"])); print(pack["description"])
        print("\n".join(agent.youtube_schedule([" ".join(args.text)])))
    elif args.cmd == "facebook": print(agent.facebook_draft(" ".join(args.text)))
    elif args.cmd == "messenger": print(agent.messenger_reply(args.kind))
    elif args.cmd == "service": print(agent.service_draft(" ".join(args.text)))
    elif args.cmd == "thumbnail":
        txt=" ".join(args.text); print(agent.thumbnail_prompt(txt,"usa" if "usa" in txt.lower() else "bd"))
    elif args.cmd == "search": print(agent.tool_web_search(" ".join(args.text)))
    elif args.cmd == "fetch": print(agent.tool_fetch_url(" ".join(args.text)))
    elif args.cmd == "schedule":
        if args.action=="add": print(agent.schedule_add(args.text[0]," ".join(args.text[1:])))
        elif args.action=="due": print(agent.schedule_due())
        else:
            for i in agent.schedule_list(): print(i)
    elif args.cmd == "pc":
        text = " ".join(args.text)
        try:
            if args.action == "init":
                print("Virtual PC ready:", agent.pc.root)
                print(agent.pc.tree())
            elif args.action == "tree": print(agent.pc.tree(text or "."))
            elif args.action == "list":
                print("\n".join(agent.pc.list_files(text or ".")) or "(khali)")
            elif args.action == "create":
                if not args.text: print("Usage: pc create <path> <content...>")
                else:
                    rel = agent.pc.create_file(args.text[0], " ".join(args.text[1:]))
                    print("Banano hoyeche:", rel) if rel else print("Permission deya hoyni.")
            elif args.action == "read": print(agent.pc.read_file(text))
            elif args.action == "search":
                print("\n".join(agent.pc.search(text)) or "Kichu pawa jay ni.")
            elif args.action == "mkdir": print("Folder:", agent.pc.mkdir(text))
            elif args.action == "delete":
                print("Deleted" if agent.pc.delete_file(text) else "Delete hoyni (permission nai)")
            elif args.action == "queue-add":
                e = agent.pc.queue_add(text); print(f"Queue-te task #{e['id']} add holo: {e['task']}")
            elif args.action == "queue-list":
                for i in agent.pc.queue_list():
                    print(f"#{i['id']} [{i['status']}] {i['task']}" + (f" -> {i['result_file']}" if i.get("result_file") else ""))
            elif args.action == "queue-run":
                if text == "all":
                    done = agent.pc.queue_run_all()
                    print(f"{len(done)} task done.")
                    for i in done: print(f"#{i['id']} done -> {i['result_file']}")
                else:
                    item = agent.pc.queue_run(int(text) if text.isdigit() else None)
                    if item:
                        print(f"Task #{item['id']} plan:")
                        for n, step in enumerate(item["steps"], 1): print(f"  {n}. {step}")
                        print(f"Done -> {item['result_file']}")
                    else: print("Pending task nai.")
            elif args.action == "terminal": print(agent.pc.terminal(text))
            elif args.action == "open": print(agent.pc.open_url(text))
            elif args.action == "report":
                rel, body = agent.pc.daily_work_report(); print(body); print("Save:", rel)
            elif args.action == "demo":
                for line in agent.pc.demo(): print(line)
        except VirtualPCError as exc:
            print(exc)
    elif args.cmd == "office":
        try:
            pack = agent.office_pack(" ".join(args.text), style=args.style,
                                     page=args.page,
                                     customer_kind=args.customer_kind)
        except ValueError as exc:
            print(exc); return 1
        print(f"Bangla AI Office pack ready, Boss: virtual_pc/{pack['folder']}")
        for name in pack["files"]:
            print(f"  - {name}")
        print(f"Style: {pack['style'].upper()} | Brand: {pack['brand']} | Page: {pack['page']}")
        print("Auto-post hobe na — approval-checklist.md dekhe boss permission dile publish.")
    elif args.cmd == "report": print(agent.daily_report())
    elif args.cmd == "demo":
        print(agent.chat("Hello, tumi ki ki kaj korte paro?"))
        agent.execute_task("make a blog draft about Bangladesh weather and save memory and daily report")
        for line in agent.pc.demo(): print(line)
    else:
        chat_loop(agent)
    return 0


if __name__ == "__main__":
    sys.exit(main())
