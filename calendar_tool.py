import os
from datetime import date, datetime, timedelta, time

import httpx
import icalendar
import recurring_ical_events


def get_events(day):
    start = datetime.combine(date.fromisoformat(day), time()).astimezone()
    r = httpx.get(os.environ["CALENDAR_ICS_URL"], follow_redirects=True, timeout=30)
    r.raise_for_status()
    cal = icalendar.Calendar.from_ical(r.content)
    events = recurring_ical_events.of(cal).between(start, start + timedelta(days=1))
    lines = []
    for e in events:
        when = e["DTSTART"].dt
        if isinstance(when, datetime):
            label = when.astimezone().strftime("%H:%M")  # your local time
        else:
            label = "all day"
        lines.append(f"{label}  {e.get('SUMMARY', '(no title)')}")
    return "\n".join(sorted(lines)) or "No events."

def get_free_time(day, first_hour=9, last_hour=17):
    d = date.fromisoformat(day)
    start = datetime.combine(d, time(first_hour)).astimezone()
    end = datetime.combine(d, time(last_hour)).astimezone()
    r = httpx.get(os.environ["CALENDAR_ICS_URL"], follow_redirects=True, timeout=30)
    r.raise_for_status()
    cal = icalendar.Calendar.from_ical(r.content)

    busy = []
    for e in recurring_ical_events.of(cal).between(start, end):
        begins = e["DTSTART"].dt
        if not isinstance(begins, datetime):  # skip all-day events
            continue
        if e.get("TRANSP") == "TRANSPARENT" or e.get("STATUS") == "CANCELLED":
            continue
        ends = e["DTEND"].dt
        busy.append((begins.astimezone(), ends.astimezone()))

    free, cursor = [], start
    for begins, ends in sorted(busy) + [(end, end)]:
        if begins > cursor:
            free.append(f"{cursor:%H:%M}-{min(begins, end):%H:%M}")
        cursor = max(cursor, ends)
        if cursor >= end:
            break
    return "\n".join(free) or "No free time."