"""daily_check.py : checks the public page, stations, saved files and outside sources, and emails what is broken.
Without --send it only prints what it WOULD email.

Adding a check later: write a function that returns a list of problem sentences, then add it to CHECKS.
Testing:  --as-of "2026-12-07 12:00"  looks back from that time (this PC's clock, station checks only)
          --silent-hours 0.01         makes the rule absurdly strict, to prove it can complain
          --age-factor 0.001          same idea for the saved files
          --sunday                    shows the weekly "all fine" note on any day
          --demo                      fakes a bad morning so you can read the email
          --send                      really emails it (needs GMAIL_ADDRESS and GMAIL_APP_PASSWORD). Prints no details,
                                      because run logs on a public repository can be read by others.
          --test-email                emails the made-up --demo morning, marked TEST

Rules: FIX items email at once. CAN WAIT items email only if they also failed on an earlier day
(remembered in daily_check_state.json). Healed station gaps are only summed up on Sunday.
Test switches never change that memory. Exit code 0 = no problem email, 1 = problem email.
"""
import contextlib, csv, imaplib, io, json, os, re, smtplib, ssl, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import make_msgid
from pathlib import Path

SITE = "https://derrikidennis.github.io/scattered-showers/"
DATA = "https://raw.githubusercontent.com/derrikidennis/scattered-showers/data/"
STATIONS = json.loads((Path(__file__).resolve().parent / "stations.json").read_text(encoding="utf-8"))["stations"]
PAGE_MAX_MIN = 30      # the robot builds every 5 minutes, so 30 means several runs in a row did not land


def get(url, tries=3):
    for n in range(tries):
        try:
            req = urllib.request.Request(url + "?t=" + str(int(time.time())), headers={"User-Agent": "scattered-showers-check"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.read().decode("utf-8-sig")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if n == tries - 1:
                raise
        except Exception:
            if n == tries - 1:
                raise
        time.sleep(5)


def hours(sec):
    return f"{sec / 3600:.1f} hours"


STATE = Path(__file__).resolve().parent / "daily_check_state.json"
ROUTER = "restart the router where the station lives."
RUNLOG = "open GitHub, Actions, and read the latest robot run."


def problem(key, fix, order, short, what, means, do):
    """order: 1 danger, 2 page and robot, 3 radar, 4 stations, 5 everything else."""
    return {"key": key, "fix": fix, "order": order, "short": short, "what": what, "means": means, "do": do}


def check_page(now, opt):
    if opt["as_of"]:
        return []
    text = get(SITE + "dataSource/meta.json")
    if text is None:
        return [problem("page", True, 2, "the page is broken", "The live page: its build-time file is missing.", "the site may be broken.", "open the page on your phone, then " + RUNLOG)]
    built = datetime.fromisoformat(json.loads(text)["built"].replace("Z", "+00:00")).timestamp()
    age = now - built
    print(f"  page built {age / 60:.0f} min ago")
    if age <= PAGE_MAX_MIN * 60:
        return []
    return [problem("page", True, 2, "the page is frozen", f"The live page is {hours(age)} old.", "visitors are seeing old weather.", RUNLOG)]


def readings(sid, now):
    """Reading times from the saved monthly files that cover the last 24 hours."""
    times = []
    months = {datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m") for t in (now - 2 * 86400, now)}
    for m in sorted(months):
        text = get(f"{DATA}assets/readings/{sid}_{m}.csv")
        if text:
            times += [int(float(r["epoch"])) for r in csv.DictReader(io.StringIO(text)) if r.get("epoch")]
    return sorted(t for t in set(times) if t <= now)


DROPS_PER_DAY = 5    # this many gaps over 10 minutes in a day is the router pattern


def check_stations(now, opt):
    limit = opt["silent_hours"] * 3600
    live = {} if opt["as_of"] else json.loads(get(DATA + "src/dataSource/live.json") or "{}").get("stations", {})
    out = []
    for s in STATIONS:
        sid, name = s["id"], s["label"]
        town = name.split("(")[-1].split(",")[0].rstrip(")")   # short name for the subject line
        t = readings(sid, now)
        newest = (live.get(sid) or {}).get("epoch")
        if newest and newest <= now + 600:
            t = sorted(set(t) | {int(newest)})
        if not t:
            out.append(problem("station:" + sid, True, 4, town + " has no data", f"{name}: no readings found at all.", "that station is blank on the page.", ROUTER))
            continue
        quiet = max(0, now - t[-1])
        day = [b - a for a, b in zip(t, t[1:]) if b > now - 86400 and b - a > 600]
        week = [b - a for a, b in zip(t, t[1:]) if b > now - 7 * 86400 and b - a > 600]
        if week:
            opt["week"].append(f"{name}: {len(week)} gap(s), longest {hours(max(week))}.")
        print(f"  {sid}: last reading {quiet / 60:.0f} min ago, drops in past day: {len(day)}")
        if quiet > limit:
            out.append(problem("station:" + sid, True, 4, town + " is silent", f"{name}: silent for {hours(quiet)}.",
                               "its numbers on the page are old.", "check the station's power, then " + ROUTER))
        elif len(day) >= DROPS_PER_DAY:
            out.append(problem("drops:" + sid, True, 4, town + " keeps dropping", f"{name}: dropped out {len(day)} times in the past day.",
                               "readings have holes. Probably the Wi-Fi.", ROUTER))
    return out


def stamp(v):
    """A saved time, either seconds or text like 2027-01-02T13:00:00+00:00. None when missing."""
    if not v:
        return None
    return float(v) if isinstance(v, (int, float)) else datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()


# Hours before a saved file counts as old. Normal refresh: alerts 5 min, hourly 30 min, forecast and snow about an hour.
FILE_MAX_H = {"alerts": 0.5, "forecast": 3, "hourly": 3, "snow": 3}
NWS_ISSUE_MAX_H = 24   # the weather service writes new forecasts several times a day


def robot_age(now):
    """Seconds since the robot last saved anything, or None if that cannot be read."""
    d = json.loads(get(DATA + "src/dataSource/live.json") or "{}")
    t = stamp(d.get("fetched"))
    return None if t is None else now - t


def check_files(now, opt):
    if opt["as_of"]:
        return []
    out = []
    for name, limit in FILE_MAX_H.items():
        limit *= opt["age_factor"]
        text = get(f"{DATA}src/dataSource/{name}.json")
        d = json.loads(text) if text else {}
        if name == "snow":
            rows = [("snow", d.get("checked"), None)]
        else:
            block = d.get("stations", {}) if name == "alerts" else d
            rows = []
            for s in STATIONS:
                b = block.get(s["id"]) or {}
                rows.append((s["label"], b.get("checked" if name == "alerts" else "fetched"), b.get("updated")))
        worst, old, never, issued_old = 0, [], [], []
        for who, got, issued in rows:
            t = stamp(got)
            if t is None:
                never.append(who)
                continue
            worst = max(worst, now - t)
            if now - t > limit * 3600:
                old.append(who)
            i = stamp(issued)
            if i and now - i > NWS_ISSUE_MAX_H * opt["age_factor"] * 3600:
                issued_old.append(who)
        print(f"  {name}: oldest good fetch {worst / 60:.0f} min ago")
        if old or never:
            who = ", ".join(old + never)
            how = f"last good fetch {hours(worst)} ago" if old else "never fetched"
            if name == "alerts":
                out.append(problem("file:alerts", True, 1, "alerts are stale", f"Alerts for {who}: {how}.", "the page may be missing a warning.", RUNLOG))
            else:
                out.append(problem("file:" + name, False, 5, name + " is old", f"Saved {name} for {who}: {how}.", "the page shows an older " + name + " reading.", RUNLOG))
        if issued_old:
            out.append(problem("issued:" + name, False, 5, "NWS forecast is old", f"The weather service's own {name} is over a day old for {', '.join(issued_old)}.",
                               "nothing broke on our side.", "nothing, unless it lasts."))
    return out


# ---------- outside sources ----------
class _NoForward(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None    # a browser refused the radar's forwarding address once (1.4.1), so a forward counts as a problem


def ask(url, need_cors=True, data=None, tries=3):
    """Fetch the way the page would. Returns the body, or raises RuntimeError with a plain reason."""
    opener = urllib.request.build_opener(_NoForward)
    head = {"User-Agent": "scattered-showers-check (" + SITE + ")", "Origin": SITE.split("/scattered")[0]}
    if data is not None:
        head["Content-Type"] = "application/json"
    why = "no answer"
    for n in range(tries):
        try:
            with opener.open(urllib.request.Request(url, data=data, headers=head), timeout=25) as r:
                if need_cors and not r.headers.get("Access-Control-Allow-Origin"):
                    raise RuntimeError("answers, but no longer lets a web page read it")
                return r.read()
        except RuntimeError:
            raise
        except urllib.error.HTTPError as e:
            if 300 <= e.code < 400:
                raise RuntimeError("has moved to a new address")
            why = f"answered with error {e.code}"
        except Exception as e:
            why = f"no answer ({type(e).__name__})"
        if n < tries - 1:
            time.sleep(8)
    raise RuntimeError(why)


def need(ok, why="answered, but not with what we expected"):
    if not ok:
        raise RuntimeError(why)


def js(url, **kw):
    return json.loads(ask(url, **kw).decode("utf-8-sig"))


def png(url, **kw):
    need(ask(url, **kw)[:4] == b"\x89PNG", "did not send a picture")


def utc(t, fmt):
    return datetime.fromtimestamp(t, timezone.utc).strftime(fmt)


# A fixed public test spot (downtown Fort Wayne, rounded), not anyone's house.
LAT, LON = 41.08, -85.14
NWS = "https://api.weather.gov/"
OM = "https://api.open-meteo.com/v1/"


def nws_airport(now):
    f = js(NWS + "stations/KFWA/observations?limit=6")["features"]
    need(f, "sent no airport reports")
    need(now - stamp(f[0]["properties"]["timestamp"]) < 3 * 3600, "airport reports are over 3 hours old")


def nws_alerts(now):
    need(isinstance(js(NWS + f"alerts/active?point={LAT},{LON}").get("features"), list))


def nws_points(now):
    need(js(NWS + f"points/{LAT},{LON}")["properties"].get("forecast"))


def om_weather(now):
    need(js(OM + f"forecast?latitude={LAT}&longitude={LON}&current=temperature_2m,cloud_cover")["current"].get("temperature_2m") is not None)


def om_elevation(now):
    need(js(OM + f"elevation?latitude={LAT}&longitude={LON}").get("elevation"))


def om_search(now):
    need(js("https://geocoding-api.open-meteo.com/v1/search?count=3&countryCode=US&name=Fort%20Wayne").get("results"), "city search found nothing")


def noaa_layer(layer):
    def run(now):
        x = ask(f"https://opengeo.ncep.noaa.gov/geoserver/conus/{layer}/ows?service=WMS&version=1.3.0&request=GetCapabilities").decode("utf-8", "replace")
        m = re.search(r'<Dimension name="time"[^>]*default="([^"]+)"', x)
        need(m, "no picture times listed")
        need(now - stamp(m.group(1)) < 1800, "newest picture is over 30 minutes old")
    return run


def noaa_rain_amount(now):
    geo = urllib.parse.quote(json.dumps({"x": LON, "y": LAT, "spatialReference": {"wkid": 4326}}))
    j = js("https://mapservices.weather.noaa.gov/raster/rest/services/obs/mrms_qpe/ImageServer/identify?geometryType=esriGeometryPoint&returnGeometry=false&returnCatalogItems=true&f=json&geometry=" + geo)
    need("error" not in j and ("properties" in j or "value" in j))


def iem_radar(now):
    png("https://iem.weather.im/c/tile.py/1.0.0/ridge::USCOMP-N0Q-" + utc((int(now) - 900) // 300 * 300, "%Y%m%d%H%M") + "/5/8/11.png")


def iem_model(now):
    last = None
    for back in (1, 2, 3):   # the newest model run posts late, so the page steps back too
        run = (int(now) // 3600 - back) * 3600
        mins = round((now - run) / 900) * 15
        try:
            return png("https://iem.weather.im/cache/tile.py/1.0.0/hrrr::REFP-F" + str(mins).zfill(4) + "-" + utc(run, "%Y%m%d%H") + "00/5/8/11.png")
        except RuntimeError as e:
            last = e
    raise last


def rainviewer(now):
    past = js("https://api.rainviewer.com/public/weather-maps.json")["radar"]["past"]
    need(past and now - past[-1]["time"] < 3600, "newest picture is over an hour old")


def zip_lookup(now):
    need(js("https://api.zippopotam.us/us/46802").get("places"))


def census(now):
    t = ask("https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?benchmark=Public_AR_Current&format=jsonp&callback=x&address=" + urllib.parse.quote("Fort Wayne, IN 46802"), need_cors=False)
    need(b"addressMatches" in t)


def nominatim(now):
    need(js("https://nominatim.openstreetmap.org/search?format=jsonv2&countrycodes=us&limit=1&q=Fort+Wayne"), "place search found nothing")


def acis(now):
    need(js("https://data.rcc-acis.org/StnMeta", data=json.dumps({"sids": "KFWA"}).encode(), need_cors=False).get("meta"))


def basemap(now):
    key = os.environ.get("CARTO_KEY", "").strip()
    note = Path(__file__).resolve().parent.parent / "assets" / "carto_key.md"
    if not key and note.exists():
        m = re.search(r"[A-Za-z0-9_\-]{20,}", note.read_text(encoding="utf-8"))
        key = m.group(0) if m else ""
    need(key, "no map key found, so not checked")
    png("https://basemaps.cartocdn.com/rastertiles/light_all/5/8/11.png?key=" + key, need_cors=False)


# One line per source. A new data source is not finished until it has a line here.
SOURCES = [
    ("Weather service: airport reports", nws_airport),
    ("Weather service: alerts", nws_alerts),
    ("Weather service: forecast lookup", nws_points),
    ("Open-Meteo: weather and snow", om_weather),
    ("Open-Meteo: elevation", om_elevation),
    ("Open-Meteo: city search", om_search),
    ("NOAA radar", noaa_layer("conus_cref_qcd")),
    ("NOAA rain/snow type", noaa_layer("conus_pcpn_typ")),
    ("NOAA rain amount", noaa_rain_amount),
    ("Backup radar (Iowa)", iem_radar),
    ("Sleet layer (Iowa model)", iem_model),
    ("Backup radar (RainViewer)", rainviewer),
    ("ZIP code lookup", zip_lookup),
    ("Street address lookup (Census)", census),
    ("Place search (OpenStreetMap)", nominatim),
    ("Weather records", acis),
    ("Background map", basemap),
]


# name: (FIX at once?, order, what it means, what to do). Anything not listed here is CAN WAIT.
URGENT = {
    "Weather service: alerts": (True, 1, "searched places may not show warnings.", "check weather.gov yourself. If it is up, open a session with Claude."),
    "NOAA radar": (True, 3, "visitors get the backup radar.", "check again tonight. If it is still down, open a session with Claude."),
}
MEANS = {
    "Weather service: airport reports": "searched places may lose live conditions.",
    "Weather service: forecast lookup": "forecasts may go old.",
    "Open-Meteo: weather and snow": "searched places and snow totals may be missing.",
    "Open-Meteo: elevation": "the banner may draw the wrong hills.",
    "Open-Meteo: city search": "typing a city name may find nothing.",
    "NOAA rain/snow type": "radar may not tell rain from snow.",
    "NOAA rain amount": "banner rain may not match the radar.",
    "Backup radar (Iowa)": "nothing yet, unless the main radar fails too.",
    "Sleet layer (Iowa model)": "sleet may not show violet.",
    "Backup radar (RainViewer)": "nothing yet, unless the other radars fail too.",
    "ZIP code lookup": "ZIP search may not work. City search is separate.",
    "Street address lookup (Census)": "street address search may not work.",
    "Place search (OpenStreetMap)": "some place name searches may not work.",
    "Weather records": "records stop updating. They change rarely.",
    "Background map": "the radar may have no map under it.",
}


def check_sources(now, opt):
    if opt["as_of"]:
        return []
    out = []
    for name, fn in SOURCES:
        try:
            fn(now)
            print(f"  ok    {name}")
        except Exception as e:
            why = str(e) if isinstance(e, RuntimeError) else f"answered in a shape we did not expect ({type(e).__name__})"
            print(f"  FAIL  {name}: {why}")
            fix, order, means, do = URGENT.get(name) or (False, 5, MEANS.get(name, "part of the page may not work."), "nothing today. If it stays, open a session with Claude.")
            out.append(problem("source:" + name, fix, order, name + " is down", f"{name}: {why}.", means, do))
    return out


REPO_MAX_MB = 500   # GitHub likes repositories under 1 GB, so this gives plenty of warning


def check_repo(now, opt):
    if opt["as_of"]:
        return []
    head = {"User-Agent": "scattered-showers-check"}
    if os.environ.get("GITHUB_TOKEN"):   # GitHub limits anonymous questions; its own runners pass a token
        head["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request("https://api.github.com/repos/derrikidennis/scattered-showers", headers=head)
    with urllib.request.urlopen(req, timeout=20) as r:
        mb = json.load(r)["size"] / 1024
    print(f"  repository is {mb:.0f} MB")
    if mb <= opt["repo_mb"]:
        return []
    return [problem("repo", False, 5, "the repository is big", f"The repository is {mb:.0f} MB, over the {opt['repo_mb']:.0f} MB line.", "nothing yet.", "plan a cleanup with Claude.")]


CHECKS = [("Live page", check_page), ("Home stations", check_stations), ("Saved files", check_files), ("Outside sources", check_sources), ("Repository size", check_repo)]


def one_cause(problems, now):
    """A stopped robot makes everything it saves look broken. Say it once."""
    age = robot_age(now)
    if age is None or age <= PAGE_MAX_MIN * 60:
        return problems
    swallowed = [p for p in problems if p["key"].split(":")[0] in ("page", "file", "station", "drops")]
    rest = [p for p in problems if p not in swallowed]
    listed = "".join("\n     - " + p["what"] for p in swallowed)
    rest.append(problem("robot", True, 1, "the robot has stopped", f"The robot has saved nothing for {hours(age)}.{listed}",
                        "the page, alerts and station numbers are all going old.", "open GitHub, Actions. If there are no new runs, check the Cloudflare pinger."))
    return rest


def remember(problems, today, save):
    """Returns the CAN WAIT items that also failed on an earlier day."""
    try:
        old = json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        old = {}
    new, repeat = {}, []
    for p in problems:
        if p["fix"]:
            continue
        seen = old.get(p["key"]) or {}
        # a break of more than two days between sightings starts the count again
        recent = seen.get("last") and (today - datetime.strptime(seen["last"], "%Y-%m-%d").date()).days <= 2
        first = seen["first"] if recent else str(today)
        new[p["key"]] = {"first": first, "last": str(today)}
        if first < str(today):
            repeat.append(p)
    if save:
        STATE.write_text(json.dumps(new, indent=1), encoding="utf-8")
    return repeat


def write_email(fix, wait, watching, week, sunday):
    """(subject, body), or None when nothing should be sent."""
    name = "Scattered Showers "
    fix = sorted(fix, key=lambda p: p["order"])
    if fix or wait:
        items = fix or wait
        tag = "FIX" if fix else "LATER"
        subject = name + tag + ": " + items[0]["short"] + (f" (+{len(items) - 1} more)" if len(items) > 1 else "")
        body = []
        if fix:
            body.append("FIX NOW\n")
            body += [f"{n}. {p['what']}\n   Means: {p['means']}\n   Do: {p['do']}\n" for n, p in enumerate(fix, 1)]
        if wait:
            body.append("CAN WAIT (second day or more)")
            body += [f"- {p['what']} {p['means'][0].upper() + p['means'][1:]}" for p in wait]
        return subject, "\n".join(body).rstrip()
    if not sunday:
        return None
    body = ["The daily check ran and found nothing that needs you.", "If a Sunday goes by without this, the check itself has stopped."]
    if week:
        body += ["", "Station gaps this week (all healed):"] + ["- " + w for w in week]
    if watching:
        body += ["", "Watching (failed today for the first time):"] + ["- " + p["what"] for p in watching]
    return name + "OK: all fine", "\n".join(body)


def to_inbox(address, password, msg_id):
    """Gmail files mail you send yourself outside the Inbox. Put it there, unread and marked important."""
    with imaplib.IMAP4_SSL("imap.gmail.com", timeout=30) as m:
        m.login(address, password)
        # the All Mail folder has a different name in some languages, so find it by its tag
        box = next((line.decode().rsplit(' "/" ', 1)[-1] for line in m.list()[1] if rb"\All" in line), '"[Gmail]/All Mail"')
        m.select(box)
        for _ in range(6):   # it can take a few seconds to show up
            found = m.uid("SEARCH", None, "HEADER", "Message-ID", msg_id)[1][0].split()
            if found:
                uid = found[-1]
                ok = m.uid("COPY", uid, "INBOX")[0] == "OK"
                m.uid("STORE", uid, "-FLAGS", "(\\Seen)")
                m.uid("STORE", uid, "+X-GM-LABELS", "(\\Important)")
                if ok:
                    return
            time.sleep(5)
    raise RuntimeError("could not find the message to move")


def send_mail(subject, body):
    """From you, to you. Nothing about the address or password is ever printed."""
    address = os.environ.get("GMAIL_ADDRESS", "").strip()
    password = "".join(os.environ.get("GMAIL_APP_PASSWORD", "").split())
    if not address or not password:
        raise RuntimeError("GMAIL_ADDRESS or GMAIL_APP_PASSWORD is not set")
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = address, address, subject
    msg["Message-ID"] = make_msgid(domain="scattered-showers.check")
    msg.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context(), timeout=30) as g:
        g.login(address, password)
        g.send_message(msg)
    try:
        to_inbox(address, password, msg["Message-ID"])
    except Exception as e:
        print(f"Sent, but could not move it to the Inbox ({type(e).__name__}). Look in All Mail.")


def try_send(subject, body):
    try:
        send_mail(subject, body)
    except Exception as e:
        print(f"Email NOT sent ({type(e).__name__}).")
        return 2
    print("Email sent.")
    return 0


def demo(send=False):
    p = [problem("file:alerts", True, 1, "alerts are stale", "Alerts for all three stations: last good fetch 5.0 hours ago.", "the page may be missing a warning.", RUNLOG),
         problem("source:NOAA radar", True, 3, "NOAA radar is down", "NOAA radar: no answer.", *URGENT["NOAA radar"][2:]),
         problem("drops:KINFORTW445", True, 4, "Fort Wayne keeps dropping", "Fort Wayne station: dropped out 7 times in the past day.", "readings have holes. Probably the Wi-Fi.", ROUTER)]
    w = [problem("source:ZIP code lookup", False, 5, "ZIP code lookup is down", "ZIP code lookup: no answer.", MEANS["ZIP code lookup"], "")]
    subject, body = write_email(p, w, [], [], False)
    note = "DEMO (made-up problems, nothing is wrong)"
    if send:
        return try_send(subject.replace("Showers ", "Showers TEST ", 1), note + "\n\n" + body)
    print(note + "\n\nSubject: " + subject + "\n\n" + body)
    return 0


def main(argv):
    if "--test-email" in argv:
        return demo(send=True)
    if "--demo" in argv:
        return demo()
    send = "--send" in argv
    opt = {"as_of": None, "silent_hours": 2.0, "age_factor": 1.0, "repo_mb": REPO_MAX_MB, "week": []}
    if "--as-of" in argv:
        opt["as_of"] = datetime.strptime(argv[argv.index("--as-of") + 1], "%Y-%m-%d %H:%M").timestamp()
    if "--silent-hours" in argv:
        opt["silent_hours"] = float(argv[argv.index("--silent-hours") + 1])
    if "--age-factor" in argv:
        opt["age_factor"] = float(argv[argv.index("--age-factor") + 1])
    testing = any(a in argv for a in ("--as-of", "--silent-hours", "--age-factor", "--sunday"))
    now = opt["as_of"] or time.time()
    today = datetime.fromtimestamp(now, timezone.utc).date()
    problems = []
    for title, fn in CHECKS:
        try:
            with contextlib.redirect_stdout(io.StringIO() if send else sys.stdout):
                print(f"Checking: {title}")
                problems += fn(now, opt)
        except Exception as e:
            problems.append(problem("check:" + title, False, 5, "a check failed", f"{title}: the check itself failed ({type(e).__name__}).",
                                    "that part went unchecked.", "open a session with Claude."))
    if not opt["as_of"]:
        try:
            problems = one_cause(problems, now)
        except Exception:
            pass
    fix = [p for p in problems if p["fix"]]
    wait = remember(problems, today, not testing)
    watching = [p for p in problems if not p["fix"] and p not in wait]
    mail = write_email(fix, wait, watching, opt["week"], today.weekday() == 6 or "--sunday" in argv)
    if send:
        if not mail:
            print("Nothing to send.")
            return 0
        return try_send(*mail)
    print()
    if not mail:
        print("All fine. No email." if not watching else f"No email. Watching {len(watching)} thing(s) until tomorrow.")
        return 0
    print("WOULD EMAIL:\nSubject: " + mail[0] + "\n\n" + mail[1])
    return 1 if fix or wait else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
