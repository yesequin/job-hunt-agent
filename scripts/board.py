#!/usr/bin/env python3
"""board.py: deterministic editor for the job board stored in tracker.html.

The tracker page keeps all of its data in one block:
    <script id="save-data" type="application/json"> ... </script>
This script reads and writes ONLY the JSON inside that block. Every other byte
of the file is left exactly as it was. Python standard library only.

Usage (run from the repository root):
    python3 scripts/board.py [--file PATH] [--as-of YYYY-MM-DD] <command> ...

    add-project --id SLUG --company C --role R [--url --match --ghost --colombia
                --contract --pay --english --alert-date --posted --why --watch --notes]
    add-project --json FILE            (a list of project objects; "-" = stdin)
    set-status PROJECT STATUS [--reason TEXT] [--date D] [--interview D] [--cover-letter]
    add-ticket PROJECT --title T --type TYPE --due D [--skill /cv]
    add-contact-ticket PROJECT --name N --role R --channel CH [--address A] [--due D]
    start TICKET | done TICKET [--date D] | skip TICKET [--reason TEXT]
    expire-new                         (New for more than 7 days -> Discarded)
    list [--overdue | --today | --week] [--project PROJECT]
    show PROJECT
    validate
    set-info [--player NAME] [--looking-for TEXT] [--hunt-ends D]   (page header)
    migrate --from OLD_TRACKER.html    (one-time: points tracker v1 -> board v2)

Defaults: --file is my-data/tracker.html; dates are YYYY-MM-DD in local time.
Every write validates the data first and refuses to save if anything is wrong.
The previous version of the file is kept as <file>.bak.
"""
import argparse
import datetime as dt
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FILE = ROOT / "my-data" / "tracker.html"
BLOCK = re.compile(r'(<script id="save-data" type="application/json">)(.*?)(</script>)', re.S)

ACTIVE = ["New", "Preparing", "Applied", "Interviewing", "Offer", "Hired"]
CLOSED = ["Rejected", "No response", "Discarded"]
STATUSES = ACTIVE + CLOSED
NEEDS_REASON = {"Rejected", "Discarded"}
TICKET_STATUSES = ["To do", "In progress", "Done", "Skipped"]
OPEN = {"To do", "In progress"}
TYPES = ["review", "resume", "resume-check", "cover-letter", "form", "submit", "contacts",
         "message", "follow-up", "interview-prep", "thank-you", "outcome", "other"]
ACTIVITY_KINDS = ["done", "skip", "status", "project", "ticket"]
NEW_EXPIRY_DAYS = 7
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PROJECT_FIELDS = ["company", "role", "url", "match", "ghost", "colombia", "contract", "pay",
                  "english", "alertDate", "posted", "why", "watch", "notes"]


class BoardError(Exception):
    pass


# ---------------------------------------------------------------- dates

def parse_date(s, what="date"):
    if not isinstance(s, str) or not DATE.match(s):
        raise BoardError(f"{what} must be YYYY-MM-DD, got {s!r}")
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        raise BoardError(f"{what} is not a real date: {s!r}")


def add_days(s, n):
    return (parse_date(s) + dt.timedelta(days=n)).isoformat()


# ---------------------------------------------------------------- file I/O

def read_file(path):
    path = Path(path)
    if not path.exists():
        raise BoardError(f"file not found: {path}")
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    matches = list(BLOCK.finditer(text))
    if len(matches) != 1:
        raise BoardError(f"expected exactly one save-data block in {path}, found {len(matches)}")
    m = matches[0]
    try:
        data = json.loads(m.group(2))
    except json.JSONDecodeError as e:
        raise BoardError(f"save-data JSON does not parse: {e}")
    return text, m, data


def dump(data):
    s = json.dumps(data, ensure_ascii=False)
    # Keep the JSON from closing or confusing the <script> tag.
    return s.replace("</", "<\\/").replace("<!--", "<\\u0021--")


def write_file(path, text, m, data):
    problems = validate(data)
    if problems:
        raise BoardError("refusing to save, the data is invalid:\n  - " + "\n  - ".join(problems))
    new = text[:m.start(2)] + dump(data) + text[m.end(2):]
    if json.loads(BLOCK.search(new).group(2)) != data:
        raise BoardError("round-trip check failed; nothing saved")
    shutil.copy2(path, str(path) + ".bak")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(new)


# ---------------------------------------------------------------- validation

def validate(d):
    p = []
    if not isinstance(d, dict):
        return ["top level is not an object"]
    if d.get("version") != 2:
        p.append('"version" must be 2 (run migrate on an old tracker)')
    for k in ("projects", "tickets", "activity"):
        if not isinstance(d.get(k), list):
            p.append(f'"{k}" must be a list')
    if p:
        return p
    if not isinstance(d.get("nextTicket"), int) or d["nextTicket"] < 1:
        p.append('"nextTicket" must be a positive integer')
    if d.get("huntEnds"):
        try:
            parse_date(d["huntEnds"], "huntEnds")
        except BoardError as e:
            p.append(str(e))

    ids = set()
    for pr in d["projects"]:
        pid = pr.get("id")
        tag = f"project {pid!r}"
        if not isinstance(pid, str) or not SLUG.match(pid):
            p.append(f"{tag}: id must be a lowercase slug like acme-data-analyst-20261130")
        if pid in ids:
            p.append(f"{tag}: duplicate id")
        ids.add(pid)
        for k in ("company", "role"):
            if not isinstance(pr.get(k), str) or not pr.get(k).strip():
                p.append(f"{tag}: {k} is required")
        st = pr.get("status")
        if st not in STATUSES:
            p.append(f"{tag}: unknown status {st!r}")
        if st in NEEDS_REASON and not pr.get("closedReason"):
            p.append(f"{tag}: status {st} needs a closedReason")
        hist = pr.get("history")
        if not isinstance(hist, list) or not hist:
            p.append(f"{tag}: history must be a non-empty list")
        else:
            for h in hist:
                if h.get("status") not in STATUSES:
                    p.append(f"{tag}: history has unknown status {h.get('status')!r}")
                try:
                    parse_date(h.get("date"), f"{tag} history date")
                except BoardError as e:
                    p.append(str(e))
            if hist[-1].get("status") != st:
                p.append(f"{tag}: last history entry does not match status")
        for k in ("applied", "alertDate", "posted"):
            if pr.get(k):
                try:
                    parse_date(pr[k], f"{tag} {k}")
                except BoardError as e:
                    p.append(str(e))
        if pr.get("match") not in (None, "") and not isinstance(pr.get("match"), (int, float)):
            p.append(f"{tag}: match must be a number")

    tids = set()
    for t in d["tickets"]:
        tid = t.get("id")
        tag = f"ticket {tid!r}"
        if not isinstance(tid, str) or not re.match(r"^T-\d+$", tid):
            p.append(f"{tag}: id must look like T-12")
        else:
            if isinstance(d.get("nextTicket"), int) and int(tid[2:]) >= d["nextTicket"]:
                p.append(f"{tag}: id is not below nextTicket")
        if tid in tids:
            p.append(f"{tag}: duplicate id")
        tids.add(tid)
        if t.get("project") not in ids:
            p.append(f"{tag}: project {t.get('project')!r} does not exist")
        if not isinstance(t.get("title"), str) or not t["title"].strip():
            p.append(f"{tag}: title is required")
        if t.get("type") not in TYPES:
            p.append(f"{tag}: unknown type {t.get('type')!r}")
        if t.get("status") not in TICKET_STATUSES:
            p.append(f"{tag}: unknown status {t.get('status')!r}")
        if t.get("stage") is not None and t.get("stage") not in STATUSES:
            p.append(f"{tag}: unknown stage {t.get('stage')!r}")
        for k in ("due", "created"):
            try:
                parse_date(t.get(k), f"{tag} {k}")
            except BoardError as e:
                p.append(str(e))
        if t.get("status") == "Done":
            try:
                parse_date(t.get("done"), f"{tag} done date")
            except BoardError as e:
                p.append(str(e))
        c = t.get("contact")
        if c is not None and (not isinstance(c, dict) or not c.get("name")):
            p.append(f"{tag}: contact must be an object with a name")

    for i, a in enumerate(d["activity"]):
        tag = f"activity #{i + 1}"
        if a.get("kind") not in ACTIVITY_KINDS:
            p.append(f"{tag}: unknown kind {a.get('kind')!r}")
        try:
            parse_date(a.get("date"), f"{tag} date")
        except BoardError as e:
            p.append(str(e))
        if a.get("project") is not None and a.get("project") not in ids:
            p.append(f"{tag}: project {a.get('project')!r} does not exist")
        if a.get("ticket") is not None and a.get("ticket") not in tids:
            p.append(f"{tag}: ticket {a.get('ticket')!r} does not exist")
    return p


# ---------------------------------------------------------------- helpers

def find_project(d, pid):
    for pr in d["projects"]:
        if pr["id"] == pid:
            return pr
    raise BoardError(f"no project {pid!r}. Run 'list' or 'show' to see project ids")


def find_ticket(d, tid):
    tid = tid.upper() if tid.lower().startswith("t-") else f"T-{tid}"
    for t in d["tickets"]:
        if t["id"] == tid:
            return t
    raise BoardError(f"no ticket {tid!r}")


def log(d, date, kind, text, project=None, ticket=None):
    d["activity"].append({"date": date, "kind": kind, "project": project, "ticket": ticket, "text": text})


def new_ticket(d, project, title, ttype, due, created, skill=None, stage=None, status="To do", contact=None):
    if ttype not in TYPES:
        raise BoardError(f"unknown ticket type {ttype!r}. Use one of: {', '.join(TYPES)}")
    parse_date(due, "due")
    t = {"id": f"T-{d['nextTicket']}", "project": project, "title": title, "type": ttype,
         "status": status, "due": due, "created": created, "done": None, "skill": skill,
         "stage": stage}
    if contact:
        t["contact"] = contact
    d["nextTicket"] += 1
    d["tickets"].append(t)
    return t


def label(pr):
    return f"{pr['company']} — {pr['role']}"


def stage_created(d, pid, stage):
    return any(t["project"] == pid and t.get("stage") == stage for t in d["tickets"])


def default_tickets(d, pr, status, date, interview=None, cover_letter=False):
    """Create the automatic tickets for a stage, once per project."""
    pid = pr["id"]
    if status not in ("New", "Preparing", "Applied", "Interviewing") or stage_created(d, pid, status):
        return []
    made = []
    def mk(title, ttype, due, skill=None, st="To do"):
        made.append(new_ticket(d, pid, title, ttype, due, date, skill, status, st))
    if status == "New":
        mk("Review job card and confirm it is open to Colombia", "review", date)
    elif status == "Preparing":
        sub = add_days(date, 2)
        mk("Tailor resume", "resume", sub, "/cv")
        mk("Review resume in Word or LibreOffice", "resume-check", sub)
        mk("Cover letter", "cover-letter", sub, "/cover-letter", "To do" if cover_letter else "Skipped")
        mk("Prepare application form", "form", sub, "/apply")
        mk("Submit application", "submit", sub)
    elif status == "Applied":
        mk("Find contacts", "contacts", add_days(date, 1), "/reach-human")
        mk("Follow-up #1", "follow-up", add_days(date, 7))
        mk("Follow-up #2", "follow-up", add_days(date, 14))
    elif status == "Interviewing":
        day = interview or date
        mk("Prepare for interview", "interview-prep", day)
        mk("Send thank-you note within 24 h of the interview", "thank-you", add_days(day, 1))
        mk("Log interview outcome", "outcome", add_days(day, 1))
    return made


def change_status(d, pr, status, date, reason=None, interview=None, cover_letter=False, quiet=False):
    if status not in STATUSES:
        raise BoardError(f"unknown status {status!r}. Use one of: {', '.join(STATUSES)}")
    if status in NEEDS_REASON and not reason:
        raise BoardError(f"status {status} needs --reason")
    if pr["status"] == status:
        return None
    old = pr["status"]
    out = []
    if status in CLOSED:
        for t in d["tickets"]:
            if t["project"] == pr["id"] and t["status"] in OPEN:
                t["status"] = "Skipped"
                t["note"] = f"Project closed: {status}"
                out.append(f"skipped {t['id']} {t['title']}")
        pr["closedReason"] = reason or pr.get("closedReason") or None
    else:
        pr["closedReason"] = None
        new_i = ACTIVE.index(status)
        for t in d["tickets"]:
            st = t.get("stage")
            if t["project"] != pr["id"] or t["status"] not in OPEN or st not in ACTIVE:
                continue
            if ACTIVE.index(st) < new_i:
                if (t["type"] == "submit" and new_i >= ACTIVE.index("Applied")) or t["type"] == "review":
                    t["status"], t["done"] = "Done", date
                    log(d, date, "done", t["title"], pr["id"], t["id"])
                    out.append(f"done {t['id']} {t['title']}")
                else:
                    t["status"] = "Skipped"
                    t["note"] = f"Moved to {status}"
                    out.append(f"skipped {t['id']} {t['title']}")
        if status == "Applied" and not pr.get("applied"):
            pr["applied"] = date
    pr["status"] = status
    pr["history"].append({"status": status, "date": date})
    log(d, date, "status", f"{old} → {status}" + (f" ({reason})" if reason else ""), pr["id"])
    for t in default_tickets(d, pr, status, date, interview, cover_letter):
        out.append(f"created {t['id']} {t['title']} (due {t['due']}, {t['status']})")
    return out


def make_project(d, src, today):
    pid = src.get("id")
    if not isinstance(pid, str) or not SLUG.match(pid):
        raise BoardError(f"project id must be a lowercase slug like acme-data-analyst-20261130, got {pid!r}")
    for k in ("company", "role"):
        if not src.get(k):
            raise BoardError(f"project {pid}: --{k} is required")
    for pr in d["projects"]:
        if pr["id"] == pid or (src.get("url") and pr.get("url") == src.get("url")):
            return None, pr
    match = src.get("match")
    if match not in (None, ""):
        try:
            match = float(match)
            match = int(match) if match.is_integer() else match
        except (TypeError, ValueError):
            raise BoardError(f"project {pid}: match must be a number")
    pr = {"id": pid}
    for k in PROJECT_FIELDS:
        v = src.get(k)
        pr[k] = match if k == "match" else (v if v is not None else "")
    pr["alertDate"] = pr["alertDate"] or None
    pr["posted"] = pr["posted"] or None
    for k in ("alertDate", "posted"):
        if pr[k]:
            parse_date(pr[k], k)
    pr.update({"status": "New", "history": [{"status": "New", "date": today}],
               "applied": None, "closedReason": None})
    d["projects"].append(pr)
    log(d, today, "project", f"Added {label(pr)}", pid)
    default_tickets(d, pr, "New", today)
    return pr, None


# ---------------------------------------------------------------- commands

def cmd_add_project(d, a, today):
    if a.json:
        raw = sys.stdin.read() if a.json == "-" else Path(a.json).read_text(encoding="utf-8")
        items = json.loads(raw)
        items = items if isinstance(items, list) else [items]
    else:
        items = [{"id": a.id, "company": a.company, "role": a.role, "url": a.url, "match": a.match,
                  "ghost": a.ghost, "colombia": a.colombia, "contract": a.contract, "pay": a.pay,
                  "english": a.english, "alertDate": a.alert_date, "posted": a.posted,
                  "why": a.why, "watch": a.watch, "notes": a.notes}]
    changed = False
    for src in items:
        pr, existing = make_project(d, src, today)
        if pr:
            changed = True
            print(f"added {pr['id']} ({label(pr)})")
        else:
            print(f"exists {existing['id']} ({label(existing)}), skipped")
    return changed


def cmd_set_status(d, a, today):
    pr = find_project(d, a.project)
    date = a.date or today
    parse_date(date, "--date")
    if a.interview:
        parse_date(a.interview, "--interview")
    out = change_status(d, pr, a.status, date, a.reason, a.interview, a.cover_letter)
    if out is None:
        print(f"{pr['id']} is already {a.status}; nothing changed")
        return False
    print(f"{pr['id']}: {pr['history'][-2]['status']} → {a.status}")
    for line in out:
        print("  " + line)
    return True


def cmd_add_ticket(d, a, today):
    pr = find_project(d, a.project)
    t = new_ticket(d, pr["id"], a.title, a.type, a.due, today, a.skill)
    log(d, today, "ticket", f"New ticket: {t['title']}", pr["id"], t["id"])
    print(f"created {t['id']} {t['title']} (due {t['due']}) on {pr['id']}")
    return True


def cmd_add_contact_ticket(d, a, today):
    pr = find_project(d, a.project)
    contact = {"name": a.name, "role": a.role, "channel": a.channel, "address": a.address or ""}
    for t in d["tickets"]:
        c = t.get("contact") or {}
        if t["project"] == pr["id"] and c.get("name") == a.name and c.get("channel") == a.channel:
            print(f"exists {t['id']} {t['title']}, skipped")
            return False
    t = new_ticket(d, pr["id"], f"Send message to {a.name} ({a.role})", "message", a.due or today,
                   today, "/reach-human", contact=contact)
    log(d, today, "ticket", f"New ticket: {t['title']}", pr["id"], t["id"])
    print(f"created {t['id']} {t['title']} via {a.channel} (due {t['due']}) on {pr['id']}")
    return True


def cmd_ticket_state(d, a, today, new):
    t = find_ticket(d, a.ticket)
    pr = find_project(d, t["project"])
    if pr["status"] in CLOSED and new != "Skipped":
        raise BoardError(f"project {pr['id']} is {pr['status']}; reopen it with set-status first")
    if t["status"] == new:
        print(f"{t['id']} is already {new}; nothing changed")
        return False
    date = getattr(a, "date", None) or today
    parse_date(date, "--date")
    t["status"] = new
    if new == "Done":
        t["done"] = date
        log(d, date, "done", t["title"], pr["id"], t["id"])
    elif new == "Skipped":
        if getattr(a, "reason", None):
            t["note"] = a.reason
        log(d, date, "skip", t["title"] + (f" ({a.reason})" if getattr(a, "reason", None) else ""), pr["id"], t["id"])
    print(f"{t['id']} {t['title']} → {new}  [{label(pr)}]")
    return True


def cmd_expire_new(d, a, today):
    changed = False
    for pr in d["projects"]:
        if pr["status"] != "New":
            continue
        since = pr["history"][-1]["date"]
        if (parse_date(today) - parse_date(since)).days > NEW_EXPIRY_DAYS:
            change_status(d, pr, "Discarded", today, "Not reviewed in time")
            print(f"discarded {pr['id']} (New since {since})")
            changed = True
    if not changed:
        print("nothing to expire")
    return changed


def open_tickets(d):
    closed = {pr["id"] for pr in d["projects"] if pr["status"] in CLOSED}
    return sorted((t for t in d["tickets"] if t["status"] in OPEN and t["project"] not in closed),
                  key=lambda t: (t["due"], int(t["id"][2:])))


def cmd_list(d, a, today):
    rows = open_tickets(d)
    if a.project:
        find_project(d, a.project)
        rows = [t for t in rows if t["project"] == a.project]
    week_end = add_days(today, 7)
    if a.overdue:
        rows = [t for t in rows if t["due"] < today]
    elif a.today:
        rows = [t for t in rows if t["due"] == today]
    elif a.week:
        rows = [t for t in rows if today <= t["due"] <= week_end]
    if not rows:
        print("no open tickets" + (" in this view" if (a.overdue or a.today or a.week or a.project) else ""))
        return False
    projects = {pr["id"]: pr for pr in d["projects"]}
    for t in rows:
        when = "OVERDUE" if t["due"] < today else ("TODAY" if t["due"] == today else "")
        skill = f" [{t['skill']}]" if t.get("skill") else ""
        state = " (in progress)" if t["status"] == "In progress" else ""
        print(f"{t['id']:<6} {t['due']}  {when:<8} {t['title']}{state}{skill} · {label(projects[t['project']])} ({t['project']})")
    return False


def cmd_show(d, a, today):
    pr = find_project(d, a.project)
    print(f"{label(pr)}  [{pr['status']}]  id: {pr['id']}")
    for k in PROJECT_FIELDS + ["applied", "closedReason"]:
        if pr.get(k) not in (None, ""):
            print(f"  {k}: {pr[k]}")
    print("  history: " + " → ".join(f"{h['status']} ({h['date']})" for h in pr["history"]))
    print("  tickets:")
    for t in [t for t in d["tickets"] if t["project"] == pr["id"]]:
        extra = f" done {t['done']}" if t.get("done") else ""
        c = t.get("contact")
        contact = f" · contact: {c['name']} via {c.get('channel', '')} {c.get('address', '')}".rstrip() if c else ""
        print(f"    {t['id']:<6} {t['status']:<11} due {t['due']}{extra}  {t['title']}{contact}")
    return False


def cmd_set_info(d, a, today):
    if a.hunt_ends:
        parse_date(a.hunt_ends, "--hunt-ends")
    changed = False
    for key, val in (("player", a.player), ("lookingFor", a.looking_for), ("huntEnds", a.hunt_ends)):
        if val is not None and d.get(key) != val:
            d[key] = val
            changed = True
            print(f"{key} = {val}")
    if not changed:
        print("nothing changed")
    return changed


def cmd_validate(d, a, today):
    problems = validate(d)
    if problems:
        print("INVALID:\n  - " + "\n  - ".join(problems))
        raise SystemExit(1)
    print(f"OK ({len(d['projects'])} projects, {len(d['tickets'])} tickets, {len(d['activity'])} activity rows)")
    return False


# ---------------------------------------------------------------- migration from v1

def slugify(s):
    s = re.sub(r"\([^)]*\)", "", s or "").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def cmd_migrate(d, a, today):
    _, _, old = read_file(a.src)
    if old.get("version") == 2:
        raise BoardError(f"{a.src} is already a v2 board")
    if d.get("projects") or d.get("tickets"):
        raise BoardError("target board is not empty; migrate into a fresh copy of templates/tracker.html")
    new = {"version": 2, "player": old.get("player", ""), "lookingFor": old.get("lookingFor", ""),
           "huntEnds": old.get("huntEnds", ""), "nextTicket": 1, "projects": [], "tickets": [], "activity": []}
    tj = old.get("todayJobs") or {}
    jobs = tj.get("jobs") or []
    alert_date = tj.get("date")
    key = lambda s: (s or "").lower().strip()

    def job_fields(j):
        return {"url": j.get("url", ""), "match": j.get("match"), "ghost": j.get("ghost", ""),
                "colombia": j.get("colombia", ""), "contract": j.get("contract", ""),
                "pay": j.get("pay", ""), "english": j.get("english", ""), "posted": j.get("posted"),
                "why": j.get("why", ""), "watch": j.get("watch", ""), "alertDate": alert_date}

    used_jobs = set()
    status_map = {"applied": "Applied", "replied": "Applied", "interview": "Interviewing",
                  "offer": "Offer", "rejected": "Rejected"}
    submit_ids = {}
    for app in old.get("applications", []):
        date = app.get("applied") or today
        j = next((j for j in jobs if (app.get("url") and j.get("url") == app.get("url"))
                  or (key(j.get("company")) == key(app.get("company")) and key(j.get("role")) == key(app.get("role")))), None)
        src = job_fields(j) if j else {"url": app.get("url", ""), "contract": app.get("contract", ""), "pay": app.get("pay", "")}
        if j:
            used_jobs.add(id(j))
        src.update({"id": app.get("slug") or f"{slugify(app['company'])}-{slugify(app['role'])}-{date.replace('-', '')}",
                    "company": app["company"], "role": app["role"]})
        pr, _ = make_project(new, src, date)
        change_status(new, pr, "Preparing", date)
        for t in new["tickets"]:
            if t["project"] == pr["id"] and t.get("stage") == "Preparing" and t["status"] == "To do":
                t["status"], t["done"] = "Done", date
        new["activity"] = [x for x in new["activity"] if x["project"] != pr["id"]]
        change_status(new, pr, "Applied", date)
        new["activity"] = [x for x in new["activity"] if x["project"] != pr["id"]]
        submit_ids[pr["id"]] = next(t["id"] for t in new["tickets"] if t["project"] == pr["id"] and t["type"] == "submit")
        if app.get("followedUp"):
            fu = next(t for t in new["tickets"] if t["project"] == pr["id"] and t["title"] == "Follow-up #1")
            fu["status"], fu["done"] = "Done", fu["due"]
        target = status_map.get(app.get("status"), "Applied")
        if target != "Applied":
            change_status(new, pr, target, date, "Recorded before the board existed" if target == "Rejected" else None)
            new["activity"] = [x for x in new["activity"] if x["project"] != pr["id"]]
        print(f"application → {pr['id']} [{pr['status']}]")

    for j in jobs:
        if id(j) in used_jobs:
            continue
        src = job_fields(j)
        src.update({"id": f"{slugify(j['company'])}-{slugify(j['role'])}-{(alert_date or today).replace('-', '')}",
                    "company": j["company"], "role": j["role"]})
        pr, existing = make_project(new, src, alert_date or today)
        print(f"today's job → {(pr or existing)['id']} [New]" + ("" if pr else " (duplicate, skipped)"))

    new["activity"] = [x for x in new["activity"] if x["kind"] != "project"]
    names = {"apply": "Submit application", "reach": "Sent outreach message", "follow": "Sent follow-up",
             "interview": "Booked interview", "bold": "Bold move"}
    for e in old.get("log", []):
        proj = tick = None
        note = e.get("note", "")
        if e.get("type") == "apply":
            for pr in new["projects"]:
                if key(pr["role"]) in key(note) and key(pr["company"]).split(" (")[0] in key(note) and pr["id"] in submit_ids:
                    proj, tick = pr["id"], submit_ids[pr["id"]]
                    break
        text = names.get(e.get("type"), note or "Activity")
        if note and not proj:
            text = f"{text}: {note}"
        log(new, e["date"], "done", text, proj, tick)
    new["activity"].sort(key=lambda x: x["date"])
    d.clear()
    d.update(new)
    print(f"migrated: {len(d['projects'])} projects, {len(d['tickets'])} tickets, {len(d['activity'])} activity rows")
    return True


# ---------------------------------------------------------------- CLI

def build_parser():
    ap = argparse.ArgumentParser(description="Edit the job board inside tracker.html.")
    ap.add_argument("--file", default=str(DEFAULT_FILE), help="tracker HTML file (default: my-data/tracker.html)")
    ap.add_argument("--as-of", help="treat this date as today, YYYY-MM-DD (tests, back-dating)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("add-project")
    p.add_argument("--json", help="file with a project object or a list of them ('-' = stdin)")
    for k in ("id", "company", "role", "url", "match", "ghost", "colombia", "contract", "pay",
              "english", "alert-date", "posted", "why", "watch", "notes"):
        p.add_argument("--" + k)

    p = sub.add_parser("set-status")
    p.add_argument("project")
    p.add_argument("status")
    p.add_argument("--reason")
    p.add_argument("--date", help="date of the change (default today)")
    p.add_argument("--interview", help="interview date, for Interviewing (default --date)")
    p.add_argument("--cover-letter", action="store_true", help="the posting asks for a cover letter")

    p = sub.add_parser("add-ticket")
    p.add_argument("project")
    p.add_argument("--title", required=True)
    p.add_argument("--type", required=True, choices=TYPES)
    p.add_argument("--due", required=True)
    p.add_argument("--skill")

    p = sub.add_parser("add-contact-ticket")
    p.add_argument("project")
    p.add_argument("--name", required=True)
    p.add_argument("--role", required=True)
    p.add_argument("--channel", required=True, help="Email / LinkedIn / WhatsApp / ...")
    p.add_argument("--address", help="email address or profile link")
    p.add_argument("--due")

    for name in ("start", "done", "skip"):
        p = sub.add_parser(name)
        p.add_argument("ticket")
        if name == "done":
            p.add_argument("--date")
        if name == "skip":
            p.add_argument("--reason")

    sub.add_parser("expire-new")

    p = sub.add_parser("list")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--overdue", action="store_true")
    g.add_argument("--today", action="store_true")
    g.add_argument("--week", action="store_true")
    p.add_argument("--project")

    p = sub.add_parser("show")
    p.add_argument("project")

    sub.add_parser("validate")

    p = sub.add_parser("set-info")
    p.add_argument("--player")
    p.add_argument("--looking-for")
    p.add_argument("--hunt-ends")

    p = sub.add_parser("migrate")
    p.add_argument("--from", dest="src", required=True, help="old v1 tracker file")
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    try:
        today = parse_date(a.as_of, "--as-of").isoformat() if a.as_of else dt.date.today().isoformat()
        text, m, d = read_file(a.file)
        handlers = {
            "add-project": cmd_add_project, "set-status": cmd_set_status, "add-ticket": cmd_add_ticket,
            "add-contact-ticket": cmd_add_contact_ticket, "expire-new": cmd_expire_new,
            "list": cmd_list, "show": cmd_show, "validate": cmd_validate, "migrate": cmd_migrate, "set-info": cmd_set_info,
            "start": lambda d, a, t: cmd_ticket_state(d, a, t, "In progress"),
            "done": lambda d, a, t: cmd_ticket_state(d, a, t, "Done"),
            "skip": lambda d, a, t: cmd_ticket_state(d, a, t, "Skipped"),
        }
        if a.cmd not in ("validate", "migrate") and d.get("version") != 2:
            raise BoardError("this tracker uses the old points format; run 'migrate' first")
        if a.cmd not in ("validate", "migrate", "list", "show") and validate(d):
            raise BoardError("the tracker data is already invalid; run 'validate' and fix it first")
        if handlers[a.cmd](d, a, today):
            write_file(a.file, text, m, d)
    except BoardError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
