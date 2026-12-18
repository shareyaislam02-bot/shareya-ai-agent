#!/usr/bin/env python3
"""
Bangla AI Office module for Shareya AI Agent v2.

One command turns a topic into a complete, approval-ready work pack inside
the virtual PC:

    python3 agent.py office "Bangladesh gold price today"
    python3 agent.py office "US Social Security payment date" --style usa

Generated in ``virtual_pc/Projects/office-<slug>/``:

- ``blog-post.md``           blog draft (title, key points, details, FAQ)
- ``thumbnail-prompt.txt``   Jamuna-style (BD) / USA-channel-style prompt
- ``thumbnail.jpg``          generated 1280x720 thumbnail (Pillow)
- ``facebook-caption.md``    Page caption + hashtags + blog-link slot
- ``youtube-shorts.md``      Shorts script, titles, description, hashtags
- ``customer-reply.md``      Messenger customer reply draft (Miku style)
- ``approval-checklist.md``  boss approval checklist before anything posts
- ``office-summary.json``    machine-readable pack summary

Permission-first by design: this module only writes local drafts. It never
posts, uploads, sends, logs in, or spends anything. Publishing always needs
the boss's approval, login, and the platform's own limits. Thumbnail style
is inspiration only (TV-news layout), always with the boss's own brand text
— never a copied channel logo, name, or trademark.

Pillow is used for the thumbnail image; everything else is pure stdlib.
If Pillow is missing the pack is still generated and the summary records
that the image step was skipped.
"""

import datetime
import hashlib
import json
import os
import re
from pathlib import Path

BRANDS = {
    "bd": {
        "name": "BD GLOBAL NEWS",
        "page": "BD Global News",
        "strip_label": "সর্বশেষ আপডেট",
        "hashtags": ["#Bangladesh", "#BDNews", "#সর্বশেষখবর", "#NewsUpdate"],
    },
    "usa": {
        "name": "USA NEWS TODAY",
        "page": "USA News Today",
        "strip_label": "BREAKING NEWS",
        "hashtags": ["#USANews", "#BreakingNews", "#NewsUpdate", "#USA"],
    },
}

FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/noto/NotoSansBengali-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSerifBengali-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
)
FONT_REGULAR_CANDIDATES = (
    "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansBengali-Medium.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
)


def slugify(topic):
    slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")
    if not slug:  # Bangla-only topic: stable short hash slug
        slug = "topic-" + hashlib.sha1(topic.encode("utf-8")).hexdigest()[:8]
    return slug[:60].strip("-") or "topic"


def detect_style(topic, style=None):
    if style and style.lower() in BRANDS:
        return style.lower()
    t = topic.lower()
    usa_words = ("usa", "america", "social security", "dollar", "trump",
                 "washington", "new york", "cash app", "stimulus", "irs")
    return "usa" if any(w in t for w in usa_words) else "bd"


def thumbnail_prompt(topic, style):
    brand = BRANDS[style]["name"]
    if style == "usa":
        return (
            "USA popular news channel style thumbnail (style inspiration only, "
            f"own brand '{brand}' logo text in the corner, USA flag colours), "
            "big real topic photo filling the top with no black bar, red "
            f"BREAKING NEWS strip, huge white English headline: '{topic}', "
            "one logo only, LIVE badge, 1280x720, sharp, no copied channel "
            "logo/name/trademark, no watermark, no plain colour background")
    return (
        "Jamuna TV style news thumbnail (style inspiration only, own brand "
        f"'{brand}' logo text bottom-left), big real topic photo filling the "
        "top with no black bar, dark navy/red headline strip at the bottom, "
        f"huge white Bangla headline: '{topic}', category/date line above "
        "the headline, LIVE badge, one logo only, 1280x720, correct Bangla "
        "shaping, no copied channel logo/name/trademark, no watermark, "
        "no plain colour background")


LATIN_FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
)


def _font(size, bold=True, text=""):
    from PIL import ImageFont
    # Bengali fonts often lack Latin glyphs (tofu boxes); pick by script.
    has_bangla = any("\u0980" <= ch <= "\u09ff" for ch in text)
    if text and not has_bangla:
        candidates = LATIN_FONT_CANDIDATES
    else:
        candidates = FONT_CANDIDATES if bold else FONT_REGULAR_CANDIDATES
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _segments(text):
    """Split text into Bangla / non-Bangla runs for mixed-font drawing."""
    runs, current, current_bn = [], "", None
    for ch in text:
        is_bn = "\u0980" <= ch <= "\u09ff"
        if current_bn is None or is_bn == current_bn or ch == " ":
            current += ch
            if ch != " ":
                current_bn = is_bn
        else:
            runs.append(current)
            current, current_bn = ch, is_bn
    if current:
        runs.append(current)
    return runs


def _text_width(draw, text, size):
    return sum(draw.textlength(run, font=_font(size, text=run))
               for run in _segments(text))


def _draw_mixed(draw, xy, text, size, fill):
    x, y = xy
    for run in _segments(text):
        font = _font(size, text=run)
        draw.text((x, y), run, font=font, fill=fill)
        x += draw.textlength(run, font=font)
    return x


def _wrap(draw, text, size, max_width, max_lines=3):
    words, lines, current = text.split(), [], ""
    for word in words:
        trial = f"{current} {word}".strip()
        if _text_width(draw, trial, size) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
            if len(lines) == max_lines:
                break
    if current and len(lines) < max_lines:
        lines.append(current)
    return lines or [text]


def make_thumbnail(topic, style, out_path, brand_name=None):
    """Generate a 1280x720 TV-news-style thumbnail with PIL.

    Layout: symbolic gradient scene with light shapes filling the top (no
    black bar), own-brand logo text top-left, LIVE badge top-right, and a
    navy/red (BD) or red BREAKING (USA) headline strip at the bottom.
    Returns the output path, or None if Pillow is unavailable.
    """
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    brand = brand_name or BRANDS[style]["name"]
    width, height = 1280, 720
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img, "RGBA")
    # Vertical gradient scene (deep navy -> teal for BD, navy -> red tint USA)
    top = (8, 32, 74) if style == "bd" else (10, 26, 82)
    bottom = (0, 105, 92) if style == "bd" else (120, 18, 32)
    for y in range(height):
        ratio = y / height
        draw.line([(0, y), (width, y)],
                  fill=tuple(int(top[i] + (bottom[i] - top[i]) * ratio)
                             for i in range(3)))
    # Symbolic light shapes: skyline blocks + rising sun/globe circle.
    draw.ellipse([880, 40, 1240, 400], fill=(255, 196, 0, 70))
    draw.ellipse([950, 110, 1170, 330], outline=(255, 255, 255, 90), width=4)
    for i, h in enumerate((180, 260, 150, 320, 210, 280, 170, 240)):
        x = 40 + i * 155
        draw.rectangle([x, 470 - h, x + 110, 470], fill=(255, 255, 255, 28))
        for wy in range(470 - h + 24, 450, 42):
            draw.rectangle([x + 16, wy, x + 42, wy + 20],
                           fill=(255, 220, 120, 110))
    draw.rectangle([0, 462, width, 470], fill=(255, 255, 255, 60))
    # Own-brand logo text (top-left pill) — one logo only.
    logo_font = _font(40, text=brand)
    logo_w = int(draw.textlength(brand, font=logo_font)) + 56
    draw.rounded_rectangle([36, 34, 36 + logo_w, 108], radius=18,
                           fill=(200, 16, 46, 255))
    draw.text((64, 48), brand, font=logo_font, fill=(255, 255, 255))
    # LIVE badge (top-right).
    live_font = _font(36, text="LIVE")
    draw.rounded_rectangle([width - 196, 34, width - 36, 102], radius=14,
                           fill=(220, 0, 0, 255))
    draw.ellipse([width - 178, 56, width - 154, 80], fill=(255, 255, 255))
    draw.text((width - 142, 46), "LIVE", font=live_font, fill=(255, 255, 255))
    # Headline strip at the bottom.
    strip_top = 470
    draw.rectangle([0, strip_top, width, height], fill=(6, 18, 48, 255))
    draw.rectangle([0, strip_top, width, strip_top + 12],
                   fill=(220, 0, 0, 255))
    today = datetime.date.today().strftime("%d-%m-%Y")
    label = f"{BRANDS[style]['strip_label']}  |  {today}"
    _draw_mixed(draw, (48, strip_top + 26), label, 34, (255, 205, 60))
    headline = topic.strip()
    size = 74
    while size > 40:
        lines = _wrap(draw, headline, size, width - 96, max_lines=2)
        if len(lines) <= 2 and all(
                _text_width(draw, l, size) <= width - 96 for l in lines):
            break
        size -= 6
    y = strip_top + 82
    for line in lines:
        _draw_mixed(draw, (48, y), line, size, (255, 255, 255))
        y += int(size * 1.22)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "JPEG", quality=92)
    return str(out_path)


def _blog_post(topic, style, brand):
    today = datetime.date.today().isoformat()
    return f"""# {topic}

Date: {today}
Brand: {brand['name']}
Labels: News, Update, {topic}
Search description: {topic} — latest update, key points, date/time and what it means for you.

## Key points
- {topic}: main update ekhane prothome likhun (ke, ki, kobe, kothay).
- Kara affected hobe ar tader ki korte hobe, clear kore bolun.
- Official source-er link ar check korar time ekhane bosan.

## Details
Nijer bhasay bistarito likhun. Source cross-check kore date, amount, score
ba result verify korun — banaano tothyo, banaano payment date ba result
kokhono deben na. Purono post thakle internal link din.

## Image
thumbnail.jpg use korun (own brand logo text soho). Real topic image pele
safe-image rule: Wikipedia/Wikimedia (credit soho) > official press >
Pexels/Pixabay free stock > realistic AI symbolic image (chhoto AI caption).
Plain colour background, onno channel-er logo/photo copy noy.

## FAQ
**Q: {topic} niye sobcheye boro update ki?**
A: Uporer key points-e main update deya ache, source link soho.

**Q: Tothyo kobe check kora hoyeche?**
A: {today} — publish korar age abar fresh check kore nin.

---
Draft by Bangla AI Office — publish korar age boss approval lagbe.
"""


def _facebook_caption(topic, style, brand, page):
    tags = " ".join(brand["hashtags"])
    return f"""# Facebook caption draft — {page}

{topic}

Bistarito jante blog link-e click korun:
(blog post link ekhane bosan — publish howar por)

Apnar motamot comment-e janun. Post-ti share kore onnokeo janiye din.

{tags}

---
Image: thumbnail.jpg (big image soho post korun, link-only/text-only noy)
Note: Boss permission + Facebook daily limit check kore post korun.
Nije nije auto-post hobe na.
"""


def _youtube_shorts(topic, style, brand):
    tags = ["#Shorts", "#NewsUpdate"] + brand["hashtags"]
    return f"""# YouTube Shorts pack — {topic}

## Title options
1. {topic} | Shorts Update
2. {topic} — ja jana gelo
3. {topic} | {brand['name']}

## Script (30-45 seconds, 9:16)
- 0-3s Hook: "{topic} — boro update!"
- 3-15s Main point: ke, ki, kobe — boro text screen-e, voice-er sathe
  image/situation perfect match.
- 15-30s Details: kara affected, ki korte hobe.
- 30-45s Ending: "Bistarito blog link-e. Channel subscribe korun,
  protidin notun update pete."

Voice: character/narrator voice situation-er sathe match, background music
voice-er niche ducked. Caption: niche karaoke pill, Bangla shaping thik.

## Description
{topic} — latest update short-e.
Bistarito: (blog link ekhane)
AI disclosure: Yes, AI-generated visuals/voice used hole.
Made for kids: No

{' '.join(tags)}

---
Note: Upload boss permission + channel login + YouTube limit check kore.
"""


def _customer_reply(topic, kind="general"):
    bodies = {
        "cv": ("• Professional Design CV: ৫০০–১,০০০ টাকা\n"
               "• Design: Simple & Clean / Modern Professional / Colorful Premium\n"
               "• Lagbe: full name, mobile, email, education, experience, skills\n"
               "Sample age dekhiye, apnar sommotir por kaj shuru hobe."),
        "price": ("• Apnar kajer details bolun, boss confirm kore price "
                  "janiye dibo. Banaano price bolbo na."),
        "order": ("• Order confirm korte details pathan, sample dekhiye "
                  "sommotir por kaj shuru hobe."),
        "personal": "Boss ekhon busy achen, pore nije reply diben. Guruttopurno hole janiye dichhi.",
        "general": ("• Ki service lagbe bolun: CV, logo, website, blog writing, "
                    "thumbnail, data entry.\n"
                    "• Details dile professional vabe sajiye dibo."),
    }
    body = bodies.get((kind or "general").lower(), bodies["general"])
    return f"""# Customer reply draft ({kind})

Topic context: {topic}

Assalamu Alaikum, dhonnobad message deyar jonno.
{body}

Dhonnobadante,
Miku 🌸 Assistant Manager — Shareya Islam

---
Note: Pathanor age boss check korben. Sender-er link click korben na,
private details/payment number/PIN deben na.
"""


def _approval_checklist(topic, style, brand, page, files):
    rows = "\n".join(f"- [ ] {name}" for name in files)
    return f"""# Approval checklist — {topic}

Style: {style.upper()} ({brand['name']}) | Facebook Page: {page}

## Pack files
{rows}

## Boss approval (sob tick holei publish)
- [ ] Blog title/body source check kora hoyeche, banaano tothyo nai
- [ ] Thumbnail-e ekta-i own logo, headline/Bangla thik ache
- [ ] Facebook caption + blog link thik ache
- [ ] YouTube Shorts title/script/description thik ache
- [ ] Customer reply draft thik ache
- [ ] Platform limit check (Blogger/Facebook/YouTube) kora hoyeche
- [ ] Boss permission diyechen publish/post/upload korte

## Permission-first rule
Ei pack sudhu local draft. Agent nije nije post, upload, send, login ba
spend korbe na. Publish korte boss-er permission + login lagbe, platform
limit bypass hobe na, duplicate check kore live verify korte hobe.
"""


def generate_office_pack(topic, pc_root, style=None, page=None,
                         customer_kind="general", confirm=None, log=None):
    """Create the full Bangla AI Office pack. Returns summary dict."""
    topic = (topic or "").strip()
    if not topic:
        raise ValueError("Office topic khali hobe na.")
    style = detect_style(topic, style)
    brand = BRANDS[style]
    page = page or brand["page"]
    slug = slugify(topic)
    folder = Path(pc_root) / "Projects" / f"office-{slug}"
    if folder.exists() and any(folder.iterdir()):
        ok = confirm(f"office pack overwrite: Projects/office-{slug}") \
            if confirm else False
        if not ok:
            raise ValueError(
                f"Pack age thekei ache: Projects/office-{slug} "
                "(overwrite permission deya hoyni)")
    folder.mkdir(parents=True, exist_ok=True)
    prompt = thumbnail_prompt(topic, style)
    contents = {
        "blog-post.md": _blog_post(topic, style, brand),
        "thumbnail-prompt.txt": prompt + "\n",
        "facebook-caption.md": _facebook_caption(topic, style, brand, page),
        "youtube-shorts.md": _youtube_shorts(topic, style, brand),
        "customer-reply.md": _customer_reply(topic, customer_kind),
    }
    for name, text in contents.items():
        (folder / name).write_text(text, encoding="utf-8")
    thumb = make_thumbnail(topic, style, folder / "thumbnail.jpg")
    files = sorted(contents) + (["thumbnail.jpg"] if thumb else [])
    files += ["approval-checklist.md", "office-summary.json"]
    (folder / "approval-checklist.md").write_text(
        _approval_checklist(topic, style, brand, page, files),
        encoding="utf-8")
    summary = {
        "topic": topic,
        "slug": slug,
        "style": style,
        "brand": brand["name"],
        "page": page,
        "folder": f"Projects/office-{slug}",
        "files": files,
        "thumbnail": "thumbnail.jpg" if thumb else None,
        "thumbnail_note": ("generated with Pillow, 1280x720" if thumb else
                           "Pillow nai bole image skip; prompt ready ache, "
                           "pip install Pillow dile image hobe"),
        "auto_post": False,
        "permission_first": True,
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    (folder / "office-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    if log:
        log("office-pack", f"{style} {topic[:70]} -> {summary['folder']}")
    return summary
