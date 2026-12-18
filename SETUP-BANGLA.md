# Setup — sudhu API key add korlei hobe

## Ek command-e start

```bash
python3 agent.py start
```

Windows: `start.bat` double-click. Linux/Termux: `./start.sh`

## First time

1. Start korle jiggesh korbe API key setup korben kina. Enter din.
2. Number choose korun: **1 = Gemini (free)**, 2 = OpenRouter, 3 = OpenAI, 4 = Claude, 5 = Skip.
3. API key paste korun. Screen-e key dekhabe na, voy nai.
4. Done. Ekhon chat shuru.

Key sudhu apnar device-er `.env` file-e save hoy. Kothao upload hoy na,
GitHub-e jabe na (`.env` gitignore kora ache). Key karo sathe share korben na.

## Free API key kothay paben

- **Gemini (free):** Google AI Studio theke API key banan.
- **OpenRouter (free model ache):** openrouter.ai theke key banan.
- OpenAI / Claude paid, chhoto credit lage.

## Key na thakle

Offline demo mode-e cholbe — blog draft, YouTube pack, Facebook draft,
Messenger template, schedule, report sob tool test kora jabe, taka lagbe na.
Boro buddhir chat-er jonno key lagbe.

## Pore key bodlate

```bash
python3 agent.py setup
```

## Commands

```bash
python3 agent.py chat
python3 agent.py task "blog draft banaw Bangladesh weather niye"
python3 agent.py blog "Bangladesh gold price today"
python3 agent.py youtube "Shesh Train Er Opekkha"
python3 agent.py messenger cv
python3 agent.py schedule add 15:00 "Z Bangla story upload"
python3 agent.py report

# Bangla AI Office: ek command-e full pack (blog+thumbnail+Facebook+Shorts+customer+checklist)
python3 agent.py office "Bangladesh gold price today"
python3 agent.py office "US Social Security payment date" --style usa
# Thumbnail image-er jonno ekbar: pip install Pillow (na thakle prompt ready thakbe)
# Pack thakbe virtual_pc/Projects/office-<slug>/ folder-e. Auto-post hobe na,
# approval-checklist dekhe boss permission dile publish.

# Virtual PC (nijer chhoto PC workspace)
python3 agent.py pc demo
python3 agent.py pc create Documents/note.txt "Assalamu Alaikum Boss"
python3 agent.py pc queue-add "Blog draft banaw weather niye"
python3 agent.py pc queue-run
python3 agent.py pc terminal "ls Documents"
python3 agent.py pc report
```

## Safety

Delete / send / spend / login / post / upload — age permission chaibe.
Nijer account-e login/post korte boss-er permission + login lagbe, agent
nije nije bypass kore kichu korbe na.

Virtual PC mane `virtual_pc/` folder-er vitore Desktop, Documents,
Downloads, Projects — sob file/queue/report ekhanei thakbe, baire jabe na.
Browser khulte chaile age permission chaibe.
