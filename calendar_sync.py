"""
Google Calendar integration for DEVAMINE.

Reads OOO/vacation events so commits aren't scheduled on days you were away,
and creates fake meetings directly in your primary calendar.

Setup: download credentials.json (OAuth 2.0 Desktop App) from
Google Cloud Console → APIs & Services → Credentials, and place it
in the project root. First run opens a browser for auth.
"""

import pickle
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import List, Set

TOKEN_PATH = Path.home() / ".devamine_gcal_token.pickle"
CREDS_PATH = Path(__file__).parent / "credentials.json"
SCOPES = ["https://www.googleapis.com/auth/calendar"]

OOO_KEYWORDS = {
    "out of office", "ooo", "vacation", "holiday", "pto",
    "leave", "day off", "time off", "sick", "travel", "away",
    "annual leave", "parental leave", "sabbatical",
}


def _is_ooo(summary: str) -> bool:
    low = summary.lower()
    return any(kw in low for kw in OOO_KEYWORDS)


def _get_creds():
    from google.auth.transport.requests import Request
    from google_auth_oauthlib.flow import InstalledAppFlow

    creds = None
    if TOKEN_PATH.exists():
        with open(TOKEN_PATH, "rb") as f:
            creds = pickle.load(f)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDS_PATH.exists():
                raise FileNotFoundError(
                    f"credentials.json not found at {CREDS_PATH.resolve()}.\n"
                    "Download it from Google Cloud Console → APIs & Services → "
                    "Credentials (OAuth 2.0 Desktop App)."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDS_PATH), SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_PATH, "wb") as f:
            pickle.dump(creds, f)

    return creds


def get_blocked_dates(start: date, end: date) -> Set[date]:
    """
    Return dates within [start, end] blocked by OOO/vacation calendar events.
    Raises FileNotFoundError if credentials.json is missing.
    """
    from googleapiclient.discovery import build

    creds = _get_creds()
    svc = build("calendar", "v3", credentials=creds)

    time_min = datetime.combine(start, datetime.min.time()).isoformat() + "Z"
    time_max = datetime.combine(end + timedelta(days=1), datetime.min.time()).isoformat() + "Z"

    events = (
        svc.events()
        .list(
            calendarId="primary",
            timeMin=time_min,
            timeMax=time_max,
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
        .get("items", [])
    )

    blocked: Set[date] = set()
    for ev in events:
        if not _is_ooo(ev.get("summary", "")):
            continue
        s, e = ev["start"], ev["end"]
        if "date" in s:
            ev_start = date.fromisoformat(s["date"])
            ev_end = date.fromisoformat(e["date"])
        else:
            ev_start = datetime.fromisoformat(s["dateTime"]).date()
            ev_end = datetime.fromisoformat(e["dateTime"]).date()
        cur = ev_start
        while cur < ev_end:
            if start <= cur <= end:
                blocked.add(cur)
            cur += timedelta(days=1)

    return blocked


def create_event(
    title: str,
    start: datetime,
    end: datetime,
    description: str = "",
    attendees: List[str] = None,
    location: str = "",
) -> dict:
    """
    Create an event in the user's primary Google Calendar.
    Returns the created event resource dict (contains 'htmlLink').
    """
    from googleapiclient.discovery import build

    creds = _get_creds()
    svc = build("calendar", "v3", credentials=creds)

    tz = _local_tz()
    body = {
        "summary": title,
        "description": description,
        "location": location,
        "start": {"dateTime": start.isoformat(), "timeZone": tz},
        "end":   {"dateTime": end.isoformat(),   "timeZone": tz},
    }
    if attendees:
        body["attendees"] = [{"email": e.strip()} for e in attendees if e.strip()]

    return svc.events().insert(calendarId="primary", body=body).execute()


def _local_tz() -> str:
    import time as _time
    return _time.tzname[0] or "UTC"
