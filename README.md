![banner](shareya-ai-agent-banner.jpg)

<p align="center"><img src="shareya-ai-agent-logo-02-black-gold.png" width="180"></p>

# Shareya AI Agent v2 — Miku, Assistant Manager

![Python](https://img.shields.io/badge/Python-3.9%2B-blue) ![License](https://img.shields.io/badge/License-MIT-green) ![Dependencies](https://img.shields.io/badge/Dependencies-stdlib%20%2B%20Pillow%20(thumbnail)-brightgreen)

**Boss-er nijer AI assistant system — all work systems in one place.**
It plans a task, shows the plan, works step by step with tools, remembers
things, keeps a schedule, and reports back in Bangla + English, respectful
assistant-manager style.

> **Framing:** this is the owner's OWN original assistant app, working under
> the owner's instructions with the owner's own API key. It is **not** a copy
> of Muse or any cloud assistant, and it is **not self-willed/autonomous
> without permission**. It asks before deleting, sending, spending, logging
> in, posting or uploading, never shares private details, never auto-clicks
> unknown links, and logs every action to `actions.log`.

## What can it do? (v2)

| System | Details |
|---|---|
| Chat / task | Bangla + English, assistant-manager tone, configurable name/sign-off |
| Providers | OpenRouter, Gemini, OpenAI, Claude via env keys (`urllib`, no pip) |
| Offline mock | No key? Mock mode still chats and runs every tool — free to test |
| Planner | Breaks a task into steps, shows plan, executes, reports totals |
| Memory | Persistent `memory.json`, add/search/list/delete (delete = permission) |
| Scheduler | `schedule.json` daily times, reminders, due check |
| File tools | List/read/write/delete inside safe `agent_workspace/` only |
| Safe shell | Allowlist only (`echo`, `date`, `ls`), operators blocked, permission first |
| Web | Fetch page as text + search helper (source check, no invented results) |
| Blog news | Draft title/body/labels/FAQ + thumbnail prompt + safe-image rule |
| YouTube | Serial titles (Bangla episode numbers), description, hashtags, AI disclosure, upload schedule planner |
| Facebook | Post/caption draft with blog link + thumbnail prompt |
| Messenger | Customer reply templates (CV/price/order/personal/general), Miku sign-off |
| Freelancer | Gigaloy/Fiverr service draft: packages, requirements, cover note |
| Thumbnail | BD Jamuna-TV style / USA popular-channel style prompt, own logo only |
| Daily report | Workspace + memory + reminders + schedule summary markdown |
| Virtual PC | Sandboxed `virtual_pc/` (Desktop/Documents/Downloads/Projects): file create/read/list/search, task queue with planner steps, built-in allowlist terminal, browser-open with permission, daily work report |
| **Bangla AI Office** | **One command `office "<topic>"` -> full pack in `virtual_pc/Projects/office-<slug>/`: blog draft, thumbnail prompt + generated 1280x720 thumbnail image, Facebook caption, YouTube Shorts script/title/description, customer reply draft, approval checklist. Permission-first, never auto-posts** |
| Safety gate | Permission before delete/send/spend/login/post/upload; action log |


## All systems explained (proti system bistarito)

### 1. Chat system
Boss Bangla (Bengali script / Roman Bangla) ba English-e kotha bolte paren.
Assistant-er nam, owner-er nam ar sign-off `config.json`-e bodlano jay
(default: **Miku**, sign-off *Miku 🌸 Assistant Manager — Shareya Islam*).
Tone: respectful, sweet, professional assistant-manager style, short ar
concrete — total, link, ki live, ki blocked, next step. API key thakle
model diye uttor dey; key na thakle offline mock mode-e basic uttor +
sob tool chole, tai free-te test kora jay.

```bash
python3 agent.py chat
python3 agent.py task "blog draft banaw Bangladesh weather niye"
```

Chat-er vitore command: `/plan <task>`, `/tools`, `/memory`,
`remember <text>`, `/quit`.

### 2. Planner system
Boro kaj dile agent age **plan sajay, boss-ke plan dekhay**, tarpor step
by step kaj kore, sheshe report dey. Plan-e thakte pare: blog draft,
YouTube pack, Facebook draft, Messenger template, service draft,
thumbnail prompt, schedule, memory save, daily report, virtual PC queue.
Jeta local tool diye kora jay seta nije kore; jeta baire pathate/post/
upload/login korte hobe seta permission chara kore na.

### 3. Memory system
`memory.json`-e boss-er bola important kotha save thake: target, schedule,
preference, customer note. Pore search kore mone korte pare.

```bash
python3 agent.py memory add "Blog target 88 post per blog per day"
python3 agent.py memory search blog
python3 agent.py memory list
python3 agent.py memory delete 1     # delete-e permission chaibe
```

### 4. Virtual PC system (nijer chhoto PC workspace)
Agent-er nijer ekta sandboxed folder ache, jeta or chhoto PC-r moto:

```
virtual_pc/
  Desktop/      Documents/    Downloads/    Projects/
  .system/      (task queue state, module nije manage kore)
```

- **File:** create / read / list / search / mkdir / delete (delete ar
  overwrite-e permission). Search file-er nam ar chhoto text file-er
  vitorer lekha dutotei khuje.
- **Sandbox:** `../`, absolute path, ba symlink diye virtual PC-r baire
  jawa blocked. Sob kaj ei folder-er vitorei thake.
- **Task queue:** kaj queue-te rekhe pore ekta ekta ba sob ekshathe run
  kora jay. Run korle planner step sajay, step gulo execute kore
  `Projects/task-001-result.md` type result file banay, status
  pending -> done hoy. Baire post/upload/send/login lagle seta
  permission-needed step hisebe lekha thake, nije nije hoy na.
- **Terminal:** built-in allowlist terminal — `help`, `pwd`, `ls`, `dir`,
  `cat`, `head`, `wc`, `echo`, `date`, `whoami`, `tree`. Eta real shell
  call kore na, shell operator (`;`, `|`, `>`, `$`) blocked, tai
  `rm -rf` type command cholbei na.
- **Browser-open helper:** URL browser-e khulte pare, kintu **age boss-er
  permission chaibe**, sudhu `http/https` URL. Login automation,
  auto-click, account control — kichui kore na.
- **Daily work report:** kon folder-e koto file, queue-te koto task
  pending/done, sob sajiye `Documents/daily-work-report-<date>.md` banay.

```bash
python3 agent.py pc init
python3 agent.py pc tree
python3 agent.py pc create Documents/note.txt "Assalamu Alaikum Boss"
python3 agent.py pc read Documents/note.txt
python3 agent.py pc search blog
python3 agent.py pc queue-add "Blog draft banaw Bangladesh weather niye"
python3 agent.py pc queue-list
python3 agent.py pc queue-run
python3 agent.py pc queue-run all
python3 agent.py pc terminal "ls Documents"
python3 agent.py pc open https://example.com
python3 agent.py pc report
python3 agent.py pc demo
```

### 5. Scheduler / reminder system
`schedule.json`-e daily time onujayi kaj sajano thake, jemon Kids video
09:00-18:00, Z Bangla story 15:00-20:00, USA blog 18:00 theke. Agent
due time check kore report/remind korte pare; nije login kore post/upload
kore na.

```bash
python3 agent.py schedule add 15:00 "Z Bangla story upload"
python3 agent.py schedule add 18:00 "USA blog post start"
python3 agent.py schedule list
python3 agent.py schedule due
```

### 6. Blog news system
Topic dile search-friendly blog draft banay: title, key points, details,
FAQ, labels, search description, thumbnail prompt ar safe-image rule.
Bangladesh blog-er jonno Jamuna-TV style (style inspiration only, nijer
logo), USA blog-er jonno USA popular-channel style. Shuvo sokal, Juma
Mubarak, rashifol, world clock, gold/dollar price type daily topic-o
draft kora jay. **Publish boss nije check kore korben** — banaano
date/amount/score deya hobe na, source verify korte hobe.

```bash
python3 agent.py blog "Bangladesh gold price today"
python3 agent.py blog "USA Social Security payment date"
```

### 7. YouTube system
Story/serial-er jonno title (Bangla episode number soho), description,
hashtag, AI disclosure, Made-for-kids note ar upload schedule plan banay.
Ek story-r 2 episode kore sajiye time table banano jay. Upload boss-er
login + permission + channel limit menei hobe; fake view/subscriber/
like bot ekdom nai.

```bash
python3 agent.py youtube "Shesh Train Er Opekkha"
```

### 8. Facebook system
Page post-er caption draft banay: headline, blog link-er jayga, hashtag,
thumbnail prompt. Post korar age boss permission ar Facebook daily limit
check korte hobe. Thumbnail-e real topic image, boro headline, nijer
logo corner — plain color background noy.

```bash
python3 agent.py facebook "Juma Mubarak Bangladesh"
```

### 9. Messenger customer system
Customer reply template sajay professional style-e: Bangla + English mix,
bullet point, olpo emoji, sign-off *Miku 🌸 Assistant Manager — Shareya
Islam*. CV offer: Professional Design CV 500-1,000 taka, design choice,
lagbe full name/mobile/email/education/experience/skills, sample age
dekhiye sommotir por kaj. Price thik kora na thakle banaano price bolbe
na, boss confirm korben. Personal message-e polite reply: boss busy
achen, pore nije reply diben. Sender-er link click kora hobe na, private
details deya hobe na.

```bash
python3 agent.py messenger cv
python3 agent.py messenger price
python3 agent.py messenger order
python3 agent.py messenger personal
```

### 10. Gigaloy / Fiverr freelancer system
Service draft banay: headline, Basic/Standard/Premium package, price,
ki ki paben, requirements, cover-image note. Website, logo, blog writing,
translation, CV, thumbnail, video editing, data entry — sob service-er
draft sajano jay. Publish korte boss-er account login + permission lagbe;
fake microtask / fake engagement kora hobe na.

```bash
python3 agent.py service "data entry in Excel"
python3 agent.py service "YouTube thumbnail design"
```

### 11. Thumbnail system
Thumbnail bananor professional prompt/design brief dey:
- **BD news:** Jamuna-TV style inspiration, boro real topic photo upore
  full, niche navy/red strip-e boro sada Bangla headline, category/date
  line, nijer logo chhoto corner-e, LIVE badge, upore black bar noy,
  ekta matro logo, Bangla lekha thik shaping-e.
- **USA news:** USA popular-channel style, red BREAKING NEWS strip, boro
  sada English headline, USA flag style nijer logo corner-e.
- Kono channel-er logo/name/trademark copy noy, sudhu style inspiration.
- `office` command Pillow diye asol 1280x720 thumbnail image-o baniye dey.

```bash
python3 agent.py thumbnail "Bangladesh bank new rules"
python3 agent.py thumbnail "USA Social Security payment date"
python3 agent.py office "Bangladesh gold price today"   # Bangla AI Office full pack
python3 agent.py office "US Social Security payment date" --style usa --customer-kind cv
```

### 12. File / shell / web system
- **File tools:** `agent_workspace/`-er vitore list/read/write/delete.
  Baire file access blocked.
- **Safe shell:** allowlist command sudhu, operator blocked, age
  permission. Virtual PC terminal aro strict (built-in, real shell noy).
- **Web fetch:** permission niye page-er text ane, source check kore
  report dey. **Web search helper:** search URL sajay/fetch kore; banaano
  result dey na. Unknown link auto-click kore na.

```bash
python3 agent.py search "Bangladesh weather today"
python3 agent.py fetch https://example.com
python3 agent.py tools
```

### 13. Permission / safety system
Permission-first design: **delete, send, spend/pay, login, post, upload,
publish, message, browser-open, overwrite** — sob kajer age boss-er
permission chaibe. `--yes` sudhu testing-er jonno, nijer risk-e. Proti
action `actions.log`-e lekha thake, tai pore hisab dekha jay. API key ar
private details kokhono share/upload hoy na. No fake engagement, no spam,
no copyright evasion, no platform-limit/verification bypass.

### 14. API key setup system — sudhu key add korlei hobe
Prothom bar start korlei jiggesh korbe, number choose kore key paste
korlei done. Key sudhu nijer device-er `.env` file-e thake (gitignored,
screen-e dekhay na), GitHub-e jabe na. Provider: Gemini (free),
OpenRouter (free model ache), OpenAI, Claude. Key na thakle offline mock
mode-e sob tool test kora jay free-te.

```bash
python3 agent.py start    # first time setup + chat
python3 agent.py setup    # pore key bodlano
```

Windows: `start.bat` double-click. Linux/Termux: `./start.sh`.
Bangla guide: [SETUP-BANGLA.md](SETUP-BANGLA.md).

### 15. Daily report system
Din sheshe hisab: workspace file, memory, reminder, schedule, virtual PC
folder/queue status — sob sajiye markdown report banay, jate boss ek
no jore bujhte paren aj ki ki holo, ki baki.

```bash
python3 agent.py report
python3 agent.py pc report
python3 agent.py demo
```

### 16. Bangla AI Office system (ek command-e full pack)

Boss sudhu topic bolben, agent virtual PC-te sob sajiye ready rakhbe,
boss sudhu approve korben. Ek command-e `virtual_pc/Projects/office-<slug>/`
folder-e 8 file toiri hoy:

| File | Ki thake |
|---|---|
| `blog-post.md` | Blog draft: title, key points, details, FAQ, labels, safe-image rule |
| `thumbnail-prompt.txt` | BD Jamuna-TV style / USA popular-channel style prompt, own logo only |
| `thumbnail.jpg` | Pillow diye generated 1280x720 thumbnail: scene upore (black bar nai), own brand logo text, LIVE badge, niche navy/red ba BREAKING headline strip, Bangla/English font thik |
| `facebook-caption.md` | Page caption, hashtags, blog-link slot, big-image note |
| `youtube-shorts.md` | 9:16 Shorts script (hook/main/ending), title options, description, hashtags, AI disclosure |
| `customer-reply.md` | Messenger customer reply draft, Miku sign-off soho |
| `approval-checklist.md` | Publish-er age boss approval checklist |
| `office-summary.json` | Machine-readable summary (`auto_post: false`) |

```bash
python3 agent.py office "Bangladesh gold price today"
python3 agent.py office "US Social Security payment date" --style usa
python3 agent.py office "আজকের সোনার দাম বাংলাদেশে" --customer-kind cv
python3 agent.py task "office Bangladesh weather update"
```

Style auto-detect hoy (USA topic hole USA style), `--style bd|usa` diye
force kora jay. Pack age theke thakle overwrite permission chaibe.
**Permission-first:** office sudhu local draft banay — nije nije post,
upload, send, login ba spend kore na. Publish korte boss permission +
login + platform limit check lagbe. Thumbnail image-er jonno Pillow lage
(`pip install Pillow`); Pillow na thakle baki pack + prompt ready thakbe.

## Architecture

```
Boss (chat / one-shot task / CLI command)
        |
        v
  Planner ---- shows steps ----> Boss sees plan
        |
        v
  Agent core (agent.py, pure stdlib)
   |-- Providers: OpenRouter | Gemini | OpenAI | Claude | Mock (offline)
   |-- Tools: Bangla AI Office (office.py) | virtual PC | files | safe shell
   |          web fetch/search | memory | schedule | blog news | youtube
   |          facebook | messenger | service | thumbnail | daily report
   |-- Permission gate: delete/send/spend/login/post/upload
   |-- Memory: memory.json   Schedule: schedule.json   Log: actions.log
        |
        v
  Report back (Bangla + English, totals + next step)
```

## Setup — sudhu API key add korlei hobe

```bash
python3 agent.py start   # first time: key paste korun, done
```

Windows: `start.bat` double-click. Bangla guide: [SETUP-BANGLA.md](SETUP-BANGLA.md). Key sudhu nijer device-er `.env`-e thake, upload hoy na.

1. Python 3.9+. Core-e `pip install` lage na; sudhu office thumbnail image-er jonno `pip install Pillow` (optional).
2. Copy `config.example.json` to `config.json`, edit name/model if wanted.
3. Put your API key in an environment variable (never in code):

| Provider | Env variable |
|---|---|
| OpenRouter | `OPENROUTER_API_KEY` |
| Gemini | `GEMINI_API_KEY` |
| OpenAI | `OPENAI_API_KEY` |
| Claude | `ANTHROPIC_API_KEY` |

```bash
export GEMINI_API_KEY=your_key_here     # Linux / Termux
$env:GEMINI_API_KEY="your_key_here"     # Windows PowerShell
```

No key = offline mock mode. Every tool still works for testing, free.

## Commands

```bash
python3 agent.py chat
python3 agent.py task "make a blog draft about Bangladesh weather and facebook draft and daily report"
python3 agent.py demo
python3 agent.py blog "Bangladesh gold price today"
python3 agent.py youtube "Shesh Train Er Opekkha"
python3 agent.py facebook "Juma Mubarak Bangladesh"
python3 agent.py messenger cv
python3 agent.py service "data entry in Excel"
python3 agent.py thumbnail "USA Social Security payment date"
python3 agent.py office "Bangladesh gold price today"   # Bangla AI Office full pack
python3 agent.py office "US Social Security payment date" --style usa --customer-kind cv
python3 agent.py search "Bangladesh weather today"
python3 agent.py schedule add 15:00 "Z Bangla story upload"
python3 agent.py schedule list
python3 agent.py memory add "Blog target 88 post per blog"
python3 agent.py memory search blog
python3 agent.py report
python3 agent.py tools

# Virtual PC workspace (sandboxed virtual_pc/ folder)
python3 agent.py pc init
python3 agent.py pc tree
python3 agent.py pc create Documents/note.txt "Assalamu Alaikum Boss"
python3 agent.py pc read Documents/note.txt
python3 agent.py pc search note
python3 agent.py pc queue-add "Blog draft banaw Bangladesh weather niye"
python3 agent.py pc queue-list
python3 agent.py pc queue-run        # next pending task, planner steps soho
python3 agent.py pc queue-run all
python3 agent.py pc terminal "ls Documents"
python3 agent.py pc terminal "cat Documents/note.txt"
python3 agent.py pc open https://example.com   # permission chaibe age
python3 agent.py pc report           # daily work report
python3 agent.py pc demo             # offline mock demo
```

Chat commands: `/plan <task>`, `/tools`, `/memory`, `remember <text>`, `/quit`.
`--yes` auto-approves permission prompts (testing only, your own risk).

## Daily work system example

| Time (Asia/Dhaka) | Work |
|---|---|
| Morning | BD blog news drafts, Kids long video queue |
| 09:00-18:00 | Kids video upload window (boss login/permission) |
| 15:00-20:00 | Z Bangla story episodes |
| 18:00-08:00 | USA blog priority (USA morning) |
| Anytime | Messenger customer reply templates, daily report |

Use `schedule add` to save your own times; the agent reminds/reports, it does
not log in or post by itself.

## Safety rules (built in)

- Delete / send / spend / login / post / upload — permission first, always.
- Files only inside `agent_workspace/`; shell allowlist only.
- Virtual PC is a sandbox: `../`, absolute paths and symlink escapes are
  refused; its terminal is a built-in allowlist (`ls`, `cat`, `head`, `wc`,
  `echo`, `date`, `pwd`, `whoami`, `tree`) that never calls a real shell.
- Browser-open only opens the URL after permission; no login automation,
  no auto-clicking, no account control.
- Web fetch is text only; unknown links are never auto-clicked.
- No fake views/subscribers/likes, no spam, no copyright evasion, no bypass
  of platform limits or verification.
- Private details and API keys are never shared or hard-coded.
- Every action is written to `actions.log`.

## Honest limits

This is a local assistant app running on your computer/phone with your API
key. It cannot by itself log into Blogger/YouTube/Facebook/Messenger/Gigaloy
and auto-post, upload or reply like a cloud operator — those need your
login, your permission, and separate integrations, and platform limits still
apply. The virtual PC is a local folder workspace, not a real cloud computer:
it cannot run arbitrary programs or control accounts by itself.
Intelligence depends on the model you choose; mock mode is only for
testing the flow. Voice, true AI video animation and phone-call answering
are not included.

## Roadmap

- Bangla voice input/output
- Android app version
- Blog/Facebook/YouTube posting helpers with boss permission + login
- Scheduled daily report delivery
- Bangla AI Office voice command (voice-e topic bollei pack)
- Earning dashboard (blog views + AdSense + Gigaloy order ek jaygay)

## Developer

- **Shareya Islam** — DEVELOPER, Bangladesh
- GitHub: [shareyaislam02-bot](https://github.com/shareyaislam02-bot)
- License: MIT
