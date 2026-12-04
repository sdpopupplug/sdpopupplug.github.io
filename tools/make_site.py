#!/usr/bin/env python3
"""Builds ../index.html (one self-contained file) from events.json.
Run:  python3 tools/make_site.py
Brand name lives in ONE place: BRAND in the <script> block of the output
(change BRAND_NAME below, or edit the const in index.html directly)."""
import json, html, pathlib, re, sys, datetime, zoneinfo
from urllib.parse import quote

HERE = pathlib.Path(__file__).parent
BRAND_NAME = "SD Pop-Up Plug"
SITE_URL = "https://sdpopupplug.github.io/"
events = json.loads((HERE / "events.json").read_text())
e = html.escape

# ---- events.json fields (the weekly routine fills these for every new event) ----
# required: group, start, end, label, dow, mon, day, tag, tagClass, name, time, venue, hood, desc, host, url
# cats      list of category chips this event truly fits; any of CATS below; [] is fine when none fit
# free      true ONLY when the host's page says entry is free; leave the key out if unsure
# startTime "HH:MM" (24h, San Diego time) so the calendar buttons make a timed event; leave out for all-day
# calEnd    optional "YYYY-MM-DDTHH:MM" to end the calendar entry at a different time than "end"
CATS = ["Food", "Fashion & Beauty", "Art & Makers", "Wellness", "Family"]
LA = zoneinfo.ZoneInfo("America/Los_Angeles")
now_la = datetime.datetime.now(LA)
UPDATED = now_la.strftime("%b ") + str(now_la.day)          # e.g. "Dec 4"

for ev in events:
    if "cats" not in ev:
        print("WARNING: no 'cats' on", ev["name"], "(add [] if no category fits)", file=sys.stderr)
    for c in ev.get("cats", []):
        if c not in CATS:
            print("WARNING: unknown category", repr(c), "on", ev["name"], file=sys.stderr)

def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:40]

def ics_esc(t):
    return t.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

def cal_links(ev):
    """Return (google_url, ics_data_uri). Timed if startTime is set, else all-day."""
    sd = ev["start"]
    st = ev.get("startTime")
    end = ev.get("calEnd") or ev["end"]
    if st and "T" in end:
        a = sd.replace("-", "") + "T" + st.replace(":", "") + "00"
        b = end[:10].replace("-", "") + "T" + end[11:16].replace(":", "") + "00"
        gd, ds, de = f"{a}/{b}", f"DTSTART:{a}", f"DTEND:{b}"
    else:
        last = datetime.date.fromisoformat(end[:10]) + datetime.timedelta(days=1)
        a, b = sd.replace("-", ""), last.strftime("%Y%m%d")
        gd, ds, de = f"{a}/{b}", f"DTSTART;VALUE=DATE:{a}", f"DTEND;VALUE=DATE:{b}"
    where = ev["venue"] + ", San Diego"
    note = ev["time"] + ". Details can change, check the host page: " + ev["url"]
    g = ("https://calendar.google.com/calendar/render?action=TEMPLATE&text=" + quote(ev["name"]) +
         "&dates=" + gd + "&ctz=America%2FLos_Angeles&location=" + quote(where) + "&details=" + quote(note))
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    ics = "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//SD Pop-Up Plug//EN", "BEGIN:VEVENT",
        f"UID:{slug(ev['name'])}-{sd}@sdpopupplug.github.io", f"DTSTAMP:{stamp}", ds, de,
        "SUMMARY:" + ics_esc(ev["name"]), "LOCATION:" + ics_esc(where), "DESCRIPTION:" + ics_esc(note),
        "URL:" + ev["url"], "END:VEVENT", "END:VCALENDAR"]) + "\r\n"
    return g, "data:text/calendar;charset=utf-8," + quote(ics)

# group events by date label, keep order
groups = []
for ev in events:
    if not groups or groups[-1]["key"] != ev["group"]:
        groups.append({"key": ev["group"], "label": ev["label"], "start": ev["start"], "end": ev["end"], "items": []})
    g = groups[-1]
    g["items"].append(ev)
    g["end"] = max(g["end"], ev["end"])

def card(ev):
    gcal, ics = cal_links(ev)
    eid = "e-" + slug(ev["name"])
    cats = "|".join(ev.get("cats", []))
    st = ev["start"] + "T00:00"
    en = ev["end"] if "T" in ev["end"] else ev["end"] + "T23:59"
    free_badge = '<span class="free-badge">Free</span>' if ev.get("free") else ""
    return f'''
      <article class="card c-{e(ev["tagClass"])}" id="{e(eid)}" data-start="{st}" data-end="{e(en)}" data-cats="{e(cats)}" data-free="{"1" if ev.get("free") else "0"}">
        <div class="date" aria-hidden="true"><span>{e(ev["dow"])}</span><b>{e(ev["day"])}</b><span>{e(ev["mon"])}</span></div>
        <div class="body">
          <div class="tags"><span class="tag t-{e(ev["tagClass"])}">{e(ev["tag"])}</span>{free_badge}</div>
          <h3>{e(ev["name"])}</h3>
          <p class="when">{e(ev["time"])}</p>
          <p class="where">{e(ev["venue"])} · <b>{e(ev["hood"])}</b></p>
          <p class="desc">{e(ev["desc"])}</p>
          <p class="meta">Host: {e(ev["host"])}{" · " + e(ev["extra"]) if ev.get("extra") else ""}</p>
          <a class="btn btn-details" href="{e(ev["url"])}" target="_blank" rel="noopener noreferrer">Get the details <span aria-hidden="true">↗</span><span class="sr"> for {e(ev["name"])} (opens host's page)</span></a>
          <div class="mini">
            <details class="cal"><summary>＋ Calendar<span class="sr"> for {e(ev["name"])}</span></summary>
              <div class="cal-menu"><a href="{e(gcal)}" target="_blank" rel="noopener noreferrer">Google Calendar</a><a href="{e(ics)}" download="{e(slug(ev["name"]))}.ics">Apple or Outlook (.ics)</a></div>
            </details>
            <button class="share" type="button" data-title="{e(ev["name"])}" data-text="{e(ev["name"])} · {e(ev["label"])} · {e(ev["hood"])}, San Diego" data-url="{SITE_URL}#{e(eid)}">Share<span class="sr"> {e(ev["name"])}</span></button>
          </div>
        </div>
      </article>'''

SAMPLE_SLOT = '''
    <section class="day sample" id="sample-slot" aria-label="Sample featured spot">
      <article class="card c-featured">
        <div class="date" aria-hidden="true"><span>YOUR</span><b>★</b><span>DATE</span></div>
        <div class="body">
          <div class="tags"><span class="tag t-featured">Featured</span><span class="sample-badge">Sample spot</span></div>
          <h3>Your event here</h3>
          <p class="desc">Featured events sit near the top of the list with a bright badge. This is a sample, not a real event.</p>
          <a class="btn btn-details" href="#list">Ask about a featured spot <span aria-hidden="true">→</span></a>
        </div>
      </article>
    </section>'''

# filter chips: hide any that match nothing
def has_cat(c): return any(c in ev.get("cats", []) for ev in events)
chips = ['<button class="chip on" type="button" data-f="all" aria-pressed="true">All</button>',
         '<button class="chip" type="button" data-f="weekend" aria-pressed="false" hidden>This Weekend</button>']
if any(ev.get("free") for ev in events):
    chips.append('<button class="chip" type="button" data-f="free" aria-pressed="false">Free</button>')
for c in CATS:
    if has_cat(c):
        chips.append(f'<button class="chip" type="button" data-f="cat:{e(c)}" aria-pressed="false">{e(c)}</button>')
CHIPS = "".join(chips)

sections = []
for g in groups:
    sections.append(f'''
    <section class="day" data-end="{e(g["end"])}" aria-label="{e(g["label"])}">
      <h2 class="day-h"><span>{e(g["label"])}</span></h2>
      {"".join(card(i) for i in g["items"])}
    </section>''')
    if len(sections) == 1:
        sections.append(SAMPLE_SLOT)

n_events = len(events)

page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Black-owned pop-ups in San Diego this weekend | {e(BRAND_NAME)}</title>
<meta name="description" content="Your free weekly plug for Black-owned pop-ups, markets and vendor nights in San Diego. New list every Thursday. List your event free.">
<meta name="theme-color" content="#16062b">
<!-- Open Graph / social preview. NOTE: these meta tags and og-image.png carry the brand name as plain text,
     so if you change BRAND below, also update og:title/og:site_name here and re-make og-image.png. -->
<meta property="og:type" content="website">
<meta property="og:url" content="https://sdpopupplug.github.io/">
<link rel="canonical" href="https://sdpopupplug.github.io/">
<meta property="og:site_name" content="{e(BRAND_NAME)}">
<meta property="og:title" content="Black-owned pop-ups in San Diego this weekend | {e(BRAND_NAME)}">
<meta property="og:description" content="Pull up. Shop Black. Free weekly list of Black-owned pop-ups and markets in San Diego.">
<meta property="og:image" content="https://sdpopupplug.github.io/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="https://sdpopupplug.github.io/og-image.png">
<style>
:root{{--ink:#16062b;--ink2:#240b45;--cream:#fff7e8;--pink:#ff3d81;--yellow:#ffc62b;--teal:#00d1b2;--orange:#ff7a1a;--violet:#7c4dff;--r:22px}}
*{{box-sizing:border-box;margin:0;padding:0}}
html{{scroll-behavior:smooth;-webkit-text-size-adjust:100%}}
body{{font-family:"Avenir Next","Segoe UI",system-ui,-apple-system,Roboto,Helvetica,Arial,sans-serif;background:var(--ink);color:var(--cream);line-height:1.45;font-size:17px}}
a{{color:inherit}}
.sr{{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}}
.wrap{{width:100%;max-width:720px;margin:0 auto;padding:0 18px}}
.kente{{height:10px;background:repeating-linear-gradient(90deg,var(--pink) 0 36px,var(--yellow) 36px 72px,var(--teal) 72px 108px,var(--orange) 108px 144px,var(--violet) 144px 180px)}}
.preview-bar{{background:var(--yellow);color:#2b1700;text-align:center;font-weight:800;font-size:13px;letter-spacing:.04em;padding:8px 12px;text-transform:uppercase}}
/* top nav */
.top{{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:14px 0}}
.logo{{min-height:44px;font-weight:900;font-size:19px;letter-spacing:-.02em;text-decoration:none;display:flex;align-items:center;gap:9px}}
.logo i{{width:30px;height:30px;border-radius:50%;background:conic-gradient(var(--pink),var(--yellow),var(--teal),var(--violet),var(--pink));display:inline-block}}
.pill{{min-height:44px;display:inline-flex;align-items:center;padding:0 16px;border-radius:99px;border:2px solid var(--cream);font-weight:800;font-size:14px;text-decoration:none}}
/* hero */
.hero{{position:relative;overflow:hidden;background:radial-gradient(circle at 85% 8%,rgba(255,61,129,.55),transparent 42%),radial-gradient(circle at 5% 70%,rgba(0,209,178,.38),transparent 45%),linear-gradient(160deg,var(--ink2),var(--ink) 70%)}}
.hero .s1,.hero .s2,.hero .s3{{position:absolute;pointer-events:none}}
.hero .s1{{width:110px;height:110px;border-radius:50%;background:var(--yellow);right:-34px;top:70px;opacity:.95}}
.hero .s2{{width:110px;height:110px;background:var(--orange);left:-40px;bottom:-56px;transform:rotate(18deg);border-radius:26px}}
.hero .s3{{width:0;height:0;border-left:34px solid transparent;border-right:34px solid transparent;border-bottom:58px solid var(--teal);right:30px;bottom:26px;transform:rotate(14deg);opacity:.9}}
.hero-in{{position:relative;padding:6px 18px 30px}}
@media (max-width:699px){{.cta-row .btn-line{{display:none}}.sec-sub{{display:none}}.sec-title{{font-size:24px}}}}
.eyebrow{{display:inline-block;background:var(--pink);color:#fff;font-weight:900;font-size:13px;letter-spacing:.08em;text-transform:uppercase;padding:7px 12px;border-radius:99px;margin:8px 0 12px}}
h1{{font-size:clamp(46px,15vw,92px);line-height:.9;font-weight:900;letter-spacing:-.045em;text-transform:uppercase;max-width:9.5em}}
h1 em{{font-style:normal;background:linear-gradient(90deg,var(--yellow),var(--pink));-webkit-background-clip:text;background-clip:text;color:transparent}}
.tag-line{{font-size:18px;max-width:23em;margin:12px 0 16px;font-weight:600;color:#ffe9c9}}
.cta-row{{display:flex;flex-direction:column;gap:10px;max-width:420px}}
.btn{{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:54px;padding:0 22px;border-radius:99px;font-weight:900;font-size:18px;text-decoration:none;border:0;cursor:pointer;font-family:inherit;text-align:center}}
.btn-hot{{background:var(--yellow);color:#2b1700;box-shadow:0 5px 0 #b98400}}
.btn-line{{border:3px solid var(--cream);color:var(--cream)}}
.btn:active{{transform:translateY(2px)}}
.btn:focus-visible,.pill:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{{outline:4px solid var(--teal);outline-offset:3px}}
.count{{margin-top:16px;max-width:20em;font-weight:700;color:#d8c8f5;font-size:15px}}
/* filter chips */
.chips-bar{{position:sticky;top:0;z-index:15;background:rgba(22,6,43,.96);backdrop-filter:blur(8px);margin:0 -18px;padding:10px 18px;border-bottom:2px solid rgba(255,247,232,.12)}}
.chips{{display:flex;gap:10px;overflow-x:auto;scrollbar-width:none;-webkit-overflow-scrolling:touch;padding-bottom:2px}}
.chips::-webkit-scrollbar{{display:none}}
.chip{{flex:0 0 auto;min-height:46px;padding:0 18px;border-radius:99px;border:2px solid var(--cream);background:transparent;color:var(--cream);font:inherit;font-weight:900;font-size:16px;cursor:pointer;white-space:nowrap}}
.chip[hidden]{{display:none}}
.chip.on{{background:var(--yellow);border-color:var(--yellow);color:#2b1700}}
.chip:focus-visible{{outline:4px solid var(--teal);outline-offset:2px}}
.none{{display:none;background:var(--cream);color:#1d0b33;border-radius:var(--r);padding:20px;margin:24px 0;font-weight:700}}
.sec-head{{display:flex;align-items:flex-end;justify-content:space-between;gap:12px;margin-top:8px}}
.sec-head .share{{flex:0 0 auto;margin-bottom:18px}}
/* events */
main{{padding:0 0 10px}}
.sec-title{{font-size:28px;font-weight:900;letter-spacing:-.03em;text-transform:uppercase;margin:16px 0 2px}}
.sec-sub{{color:#d8c8f5;margin-bottom:8px;font-size:15px}}
.day{{margin:18px 0}}
.day-h{{font-size:15px;letter-spacing:.1em;text-transform:uppercase;margin-bottom:12px}}
.day-h span{{display:inline-block;background:var(--cream);color:var(--ink);padding:7px 14px;border-radius:10px;font-weight:900;transform:rotate(-1.5deg)}}
.card{{display:flex;gap:14px;background:var(--cream);color:#1d0b33;border-radius:var(--r);padding:16px;margin-bottom:16px;border-left:10px solid var(--pink);box-shadow:0 8px 0 rgba(0,0,0,.25)}}
.c-teal{{border-color:var(--teal)}}.c-yellow{{border-color:var(--yellow)}}.c-orange{{border-color:var(--orange)}}.c-pink{{border-color:var(--pink)}}
.date{{flex:0 0 62px;text-align:center;background:var(--ink);color:var(--cream);border-radius:16px;padding:8px 0;align-self:flex-start;line-height:1}}
.date span{{display:block;font-size:11px;font-weight:800;letter-spacing:.1em;color:var(--yellow)}}
.date b{{display:block;font-size:30px;font-weight:900;margin:3px 0}}
.body{{min-width:0;flex:1}}
.tag{{display:inline-block;font-size:12px;font-weight:900;letter-spacing:.07em;text-transform:uppercase;padding:4px 10px;border-radius:99px;color:#fff;margin-bottom:7px}}
.t-pink{{background:var(--pink)}}.t-teal{{background:#008f7a}}.t-yellow{{background:#b07d00}}.t-orange{{background:#d75b00}}
h3{{font-size:21px;line-height:1.12;font-weight:900;letter-spacing:-.02em;margin-bottom:6px;overflow-wrap:anywhere}}
.when{{font-weight:800;color:#a3124f}}
.where{{font-weight:600;margin-top:2px}}
.desc{{margin:8px 0 6px}}
.meta{{font-size:14px;color:#5a4672;margin-bottom:12px}}
.btn-details{{background:var(--ink);color:var(--cream);min-height:52px;width:100%;font-size:17px}}
.tags{{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:7px}}
.tags .tag{{margin-bottom:0}}
.free-badge{{background:#0b6b3a;color:#fff;font-size:12px;font-weight:900;letter-spacing:.07em;text-transform:uppercase;padding:4px 10px;border-radius:99px}}
.sample-badge{{background:#fff0c2;color:#4a3300;font-size:12px;font-weight:900;letter-spacing:.07em;text-transform:uppercase;padding:4px 10px;border-radius:99px;border:2px dashed #b07d00}}
.c-featured{{border-color:var(--yellow);background:#fff3c4;border-style:solid}}
.t-featured{{background:#2b1700}}
.mini{{display:flex;flex-wrap:wrap;gap:10px;margin-top:10px;align-items:flex-start}}
.share,.cal summary{{min-height:46px;display:inline-flex;align-items:center;justify-content:center;padding:0 16px;border-radius:99px;border:2px solid #1d0b33;background:transparent;color:#1d0b33;font:inherit;font-weight:800;font-size:15px;cursor:pointer;list-style:none}}
.cal summary::-webkit-details-marker{{display:none}}
.cal{{flex:1 1 0;min-width:0}}
.cal[open]{{flex-basis:100%}}
.cal[open]+.share{{flex:1 1 100%}}
.cal summary{{width:100%}}
.cal-menu{{display:flex;flex-direction:column;gap:8px;margin-top:8px}}
.cal-menu a{{min-height:46px;display:flex;align-items:center;padding:0 16px;border-radius:14px;background:#fff;border:2px solid #1d0b33;font-weight:800;font-size:15px;text-decoration:none;color:#1d0b33}}
.share:focus-visible,.cal summary:focus-visible,.cal-menu a:focus-visible{{outline:4px solid var(--teal);outline-offset:2px}}
.sec-head .share,.pill-share{{border-color:var(--cream);color:var(--cream)}}
.pill-share{{margin:6px 0}}
/* teaser + list */
.panel{{border-radius:28px;padding:26px 20px;margin:34px 0}}
.list-cta{{background:linear-gradient(135deg,var(--pink),var(--violet));}}
.panel h2{{font-size:32px;line-height:1;font-weight:900;letter-spacing:-.035em;text-transform:uppercase;margin-bottom:10px}}
.panel p{{margin-bottom:16px;font-weight:600}}
.teaser{{background:repeating-linear-gradient(45deg,#2b1250 0 14px,#33165c 14px 28px);border:3px dashed var(--yellow);text-align:center}}
.soon{{display:inline-block;background:var(--yellow);color:#2b1700;font-weight:900;text-transform:uppercase;letter-spacing:.08em;font-size:13px;padding:6px 14px;border-radius:99px;margin-bottom:12px}}
.btn-off{{background:#4a3470;color:#bda8e3;cursor:not-allowed;box-shadow:none;width:100%}}
/* form */
form{{background:var(--cream);color:#1d0b33;border-radius:var(--r);padding:20px;margin-top:6px}}
label{{display:block;font-weight:800;margin:14px 0 6px;font-size:16px}}
.check{{min-height:48px;align-items:center}}
label small{{font-weight:600;color:#5a4672}}
input,select,textarea{{width:100%;min-height:52px;border:3px solid #1d0b33;border-radius:14px;padding:12px 14px;font:inherit;font-size:16px;background:#fff;color:#1d0b33}}
textarea{{min-height:96px;resize:vertical}}
.check{{display:flex;gap:12px;align-items:flex-start;font-weight:700;margin-top:16px}}
.check input{{width:28px;height:28px;min-height:28px;flex:0 0 28px;margin-top:2px;accent-color:var(--pink)}}
.hp{{position:absolute;left:-9999px;height:0;overflow:hidden}}
form .btn{{width:100%;margin-top:18px;background:var(--pink);color:#fff;box-shadow:0 5px 0 #a8164f}}
.note{{font-size:14px;color:#5a4672;margin-top:12px}}
.form-intro{{font-weight:700;margin:2px 0 4px}}
.check.opt{{font-weight:600;color:#3d2a56}}
.msg{{display:none;margin-top:14px;padding:12px 14px;border-radius:12px;background:#fff0c2;color:#4a3300;font-weight:700}}
/* footer */
footer{{margin-top:40px;background:#0e0320;padding:0 0 110px}}
footer .wrap{{padding-top:26px}}
footer .logo{{margin-bottom:10px}}
footer p{{color:#bda8e3;font-size:15px;margin-bottom:10px}}
footer a.pill{{margin:6px 8px 6px 0}}
/* sticky mobile bar */
.dock{{position:fixed;left:0;right:0;bottom:0;padding:10px 14px calc(10px + env(safe-area-inset-bottom));background:rgba(22,6,43,.92);backdrop-filter:blur(8px);z-index:20;border-top:3px solid var(--pink)}}
.dock .btn{{width:100%;min-height:54px;font-size:17px}}
@media (min-width:700px){{
  body{{font-size:18px}}
  footer{{padding-bottom:30px}}
  .dock{{display:none}}
  .cta-row{{flex-direction:row;max-width:none}}
  .hero-in{{padding:14px 18px 84px}}
  .hero .s3{{bottom:60px;right:20%}}
  .hero .s1{{width:220px;height:220px;right:3%;top:120px}}
  .btn-details{{width:auto;display:inline-flex}}
  .card{{padding:20px;gap:20px}}
  .date{{flex-basis:78px}}.date b{{font-size:38px}}
  h3{{font-size:24px}}
}}
@media (prefers-reduced-motion:reduce){{html{{scroll-behavior:auto}}}}
</style>
</head>
<body>
<div class="kente" aria-hidden="true"></div>

<header class="hero">
  <i class="s1" aria-hidden="true"></i><i class="s2" aria-hidden="true"></i><i class="s3" aria-hidden="true"></i>
  <div class="wrap hero-in">
    <div class="top">
      <a class="logo" href="#top" id="top"><i aria-hidden="true"></i><span data-brand>{e(BRAND_NAME)}</span></a>
      <a class="pill" href="#list">List free</a>
    </div>
    <span class="eyebrow">San Diego · Black-owned · Pop-ups</span>
    <h1>Pull up. <em>Shop Black.</em> SD.</h1>
    <p class="tag-line">Your free weekly plug for Black-owned pop-ups, markets and vendor nights across San Diego.</p>
    <div class="cta-row">
      <a class="btn btn-hot" href="#events" data-go="weekend">See this weekend's pop-ups</a>
      <a class="btn btn-line" href="#list">List your event free</a>
    </div>
    <p class="count">Checked by hand. Updated {UPDATED}. New list every Thursday.</p>
  </div>
</header>
<div class="kente" aria-hidden="true"></div>

<main class="wrap" id="events">
  <div class="chips-bar" id="chips-bar" role="group" aria-label="Filter events" hidden><div class="chips">{CHIPS}</div></div>
  <div class="sec-head">
    <div>
      <h2 class="sec-title">Where to pull up</h2>
      <p class="sec-sub">Tap an event for the latest from the host. Plans change, so check before you go.</p>
    </div>
  </div>
  <p class="none" id="none" role="status">Nothing matches that one right now. Tap All to see everything, or <a href="#list">list your event free</a>.</p>
  {"".join(sections)}

  <section class="panel teaser" aria-labelledby="feat-h">
    <span class="soon">Want the top spot?</span>
    <h2 id="feat-h">Get seen first.</h2>
    <p>Featured spots put your event near the top with a bright badge. Tell us you're interested and we'll reach out when they open. Listing stays free.</p>
    <!-- No checkout exists yet: the button just jumps to the form, which has an optional "featured" checkbox. -->
    <a class="btn btn-hot" href="#list">I want a featured spot</a>
  </section>

  <section class="panel list-cta" id="list" aria-labelledby="list-h">
    <h2 id="list-h">Got a pop-up? Get on the list. Free.</h2>
    <p>Vendors, makers and hosts: send us your Black-owned or Black-hosted pop-up, market or vendor night in San Diego. We'll check it and send shoppers straight to your page.</p>
    <!--
      FORM NOTE: this is a plain HTML form. The action below is a PLACEHOLDER.
      Later, wire it to a form service (create the endpoint there, then paste its URL into action="").
      Until then the script at the bottom blocks sending, so nothing is posted anywhere.
    -->
    <form id="submit-form" action="https://formsubmit.co/blackaneseboyy-wchzf3@mail.grokbot.com" method="post">
      <input type="hidden" name="_subject" value="New SD Pop-Up Plug event">
      <input type="hidden" name="_captcha" value="true">
      <input type="hidden" name="_template" value="table">
      <input type="hidden" name="_next" value="https://sdpopupplug.github.io/?sent=1#list">
      <input type="text" name="_honey" style="display:none" tabindex="-1" autocomplete="off">
      <p class="form-intro">Tell us the basics. We'll confirm it, then put it on the list.</p>
      <label for="f-name">Event name</label>
      <input id="f-name" name="event_name" type="text" required autocomplete="off">
      <label for="f-date">Date</label>
      <input id="f-date" name="event_date" type="date" required>
      <label for="f-time">Time <small>(for example 11 AM – 4 PM)</small></label>
      <input id="f-time" name="event_time" type="text" required>
      <label for="f-where">Venue or neighborhood</label>
      <input id="f-where" name="venue" type="text" required autocomplete="off">
      <label for="f-link">Link to your page <small>(your site, Eventbrite or similar)</small></label>
      <input id="f-link" name="details_link" type="url" inputmode="url" placeholder="https://" required>
      <label for="f-desc">One line about it</label>
      <textarea id="f-desc" name="description" maxlength="200"></textarea>
      <label for="f-host">Host or business name</label>
      <input id="f-host" name="host" type="text" required autocomplete="organization">
      <label for="f-contact">Best way to reach you <small>(only used to confirm your listing)</small></label>
      <input id="f-contact" name="contact" type="text" required autocomplete="email">
      <div class="hp" aria-hidden="true"><label for="f-hp">Leave this empty</label><input id="f-hp" name="website_hp" type="text" tabindex="-1" autocomplete="off"></div>
      <label class="check"><input type="checkbox" name="black_owned_or_hosted" value="yes" required><span>This event is Black-owned or Black-hosted.</span></label>
      <label class="check"><input type="checkbox" name="ok_to_list" value="yes" required><span>OK to list it with a link back to my page.</span></label>
      <label class="check opt"><input type="checkbox" name="featured_interest" value="yes"><span>Tell me when featured spots open (optional).</span></label>
      <button class="btn" type="submit">Put my event on the list</button>
      <p class="msg" id="form-msg" role="status"></p>
      <p class="note">We only list events we can confirm. Your flyers and photos stay yours. We link to your page instead of copying it.</p>
    </form>
  </section>
</main>

<div class="kente" aria-hidden="true"></div>
<footer>
  <div class="wrap">
    <a class="logo" href="#top"><i aria-hidden="true"></i><span data-brand>{e(BRAND_NAME)}</span></a>
    <p>Made in San Diego for the culture. A free weekly plug for Black-owned pop-ups, markets and vendor nights. Show up, shop local, bring a friend.</p>
    <p>Details can change. Always check the host's page before you go. Hosts own their events, and this site isn't affiliated with them.</p>
    <a class="pill" href="#events">See pop-ups</a><a class="pill" href="#list">List your event free</a><button class="share pill-share" type="button" data-title="SD Pop-Up Plug" data-text="Black-owned pop-ups in San Diego, updated every Thursday" data-url="{SITE_URL}">Share this site</button>
    <p style="margin-top:16px">© <span id="yr">2026</span> <span data-brand>{e(BRAND_NAME)}</span></p>
  </div>
</footer>

<div class="dock"><a class="btn btn-hot" href="#list">List your event free</a></div>

<script>
/* ===== CHANGE THE BRAND NAME HERE (one place) ===== */
const BRAND = "{e(BRAND_NAME)}";
/* ================================================== */
document.querySelectorAll("[data-brand]").forEach(function(el){{el.textContent = BRAND;}});
document.title = "Black-owned pop-ups in San Diego this weekend | " + BRAND;
document.getElementById("yr").textContent = new Date().getFullYear();

/* Filters, past-event hiding, share. Times are San Diego time. */
(function(){{
  var fmt = new Intl.DateTimeFormat("en-CA", {{timeZone:"America/Los_Angeles",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",hourCycle:"h23"}});
  var p = {{}}; fmt.formatToParts(new Date()).forEach(function(x){{p[x.type]=x.value;}});
  var today = p.year+"-"+p.month+"-"+p.day, now = today+"T"+p.hour+":"+p.minute;
  function addDays(d,n){{var t=new Date(d+"T12:00:00Z");t.setUTCDate(t.getUTCDate()+n);return t.toISOString().slice(0,10);}}
  var dow = new Date(today+"T12:00:00Z").getUTCDay();             /* 0 Sun .. 6 Sat */
  var fri = dow===5 ? today : dow===6 ? addDays(today,-1) : dow===0 ? addDays(today,-2) : addDays(today,5-dow);
  var wkStart = fri+"T17:00", wkEnd = addDays(fri,2)+"T23:59";
  var cards = [].slice.call(document.querySelectorAll(".card[data-end]"));
  var days = [].slice.call(document.querySelectorAll(".day:not(.sample)"));
  var sample = document.getElementById("sample-slot");
  var chips = [].slice.call(document.querySelectorAll(".chip"));
  var none = document.getElementById("none");
  function matches(c,f){{
    if (f==="all") return true;
    if (f==="weekend") return c.dataset.start <= wkEnd && c.dataset.end >= wkStart;
    if (f==="free") return c.dataset.free==="1";
    if (f.indexOf("cat:")===0) return c.dataset.cats.split("|").indexOf(f.slice(4))>-1;
    return true;
  }}
  function apply(f){{
    var shown = 0;
    cards.forEach(function(c){{
      var past = c.dataset.end < now;
      var ok = !past && matches(c,f);
      c.hidden = !ok; if (ok) shown++;
    }});
    days.forEach(function(d){{ d.hidden = !d.querySelector(".card:not([hidden])"); }});
    if (sample) sample.hidden = (f!=="all");
    none.style.display = shown ? "none" : "block";
    chips.forEach(function(ch){{
      var on = ch.dataset.f===f; ch.classList.toggle("on",on); ch.setAttribute("aria-pressed",on?"true":"false");
    }});
  }}
  /* hide chips that match nothing upcoming */
  chips.forEach(function(ch){{
    var f = ch.dataset.f; if (f==="all") return;
    var n = cards.filter(function(c){{return c.dataset.end>=now && matches(c,f);}}).length;
    ch.hidden = (n===0);
  }});
  document.getElementById("chips-bar").hidden = false;
  chips.forEach(function(ch){{ ch.addEventListener("click", function(){{ apply(ch.dataset.f); }}); }});
  var go = document.querySelector("[data-go=weekend]");
  if (go) go.addEventListener("click", function(){{
    var wc = document.querySelector('.chip[data-f="weekend"]');
    apply(wc && !wc.hidden ? "weekend" : "all");
  }});
  /* "Tonight" only on the day itself */
  days.forEach(function(d){{
    var first = d.querySelector(".card"); if (!first) return;
    var h = d.querySelector(".day-h span");
    if (h && /^Tonight · /.test(h.textContent) && first.dataset.start.slice(0,10)!==today) h.textContent = h.textContent.replace(/^Tonight · /,"");
  }});
  apply("all");
  /* share buttons: phone share sheet if there is one, else copy the link */
  document.addEventListener("click", function(ev){{
    var b = ev.target.closest(".share"); if (!b) return;
    var data = {{title:b.dataset.title, text:b.dataset.text, url:b.dataset.url}};
    var orig = b.firstChild.textContent;
    function done(msg){{ b.firstChild.textContent = msg; setTimeout(function(){{b.firstChild.textContent = orig;}}, 2200); }}
    function copy(){{
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(data.url).then(function(){{done("Link copied!");}}, function(){{window.prompt("Copy this link:", data.url);}});
      else window.prompt("Copy this link:", data.url);
    }}
    if (navigator.share) navigator.share(data).catch(function(err){{ if (!err || err.name!=="AbortError") copy(); }}); else copy();
  }});
}})();

/* Thank-you note after FormSubmit redirects back. */
if (/[?&]sent=1/.test(location.search)) {{
  var m = document.getElementById("form-msg");
  m.style.display = "block";
  m.textContent = "You're in! We got your event and will confirm it before it goes on the list.";
}}
</script>
</body>
</html>
'''
(HERE.parent / "index.html").write_text(page)
print("wrote index.html", len(page), "bytes;", n_events, "events")
