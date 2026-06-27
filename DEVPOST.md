# DEVAMINE — Professional Developer Productivity Suite™

> *"Work smarter, not harder. Or don't work at all and just look like you do."*

---

## Inspiration

We've all been there. It's 2pm on a Tuesday, your contribution graph is a desert, your manager is walking over, and your screen is showing a YouTube Short about a dog learning to parallel park.

DEVAMINE was born from a simple question: **what if the tools we use to look productive were actually more impressive than being productive?**

We didn't find an answer. We built a dashboard instead.

---

## What It Does

DEVAMINE is a full-stack developer productivity theater platform with five core modules:

- **Commit Factory** — Generates statistically realistic GitHub commits with believable messages, fake diffs, and proper Dirichlet-Multinomial scheduling so your contribution graph never has a suspicious gap. Messages include classics like `fix: it works on my machine — shipped my machine` and `test: tests passing (deleted the failing ones)`.

- **Meeting Lab** — Schedules fake meetings directly into your real Google Calendar. Pre-loaded with 12 enterprise-grade templates including *"Retrospective on the Retrospective Format"* and *"Cross-Functional Strategic Alignment Synergy Session"*. Generates Zoom links. Sends invites to `everyone@company.com`.

- **Boss Mode** — Computer vision motion detection via your webcam. When someone walks behind you, it instantly switches your screen to Cursor. Powered by OpenCV background subtraction with configurable sensitivity and cooldown.

- **Cover Story** — Six developer personas (10x Dev, Principal Architect, DevRel, etc.) with matching Slack status presets and a fake terminal that types out convincing git commands in real time.

- **Doomscroll** — Opens YouTube Shorts. Tracks how many videos you've watched and brain cells lost. Has a "Reset Stats (lie to yourself)" button.

---

## How We Built It

- **Backend:** Python 3, stdlib `http.server` (no dependencies = no excuses), Google Calendar API via `google-api-python-client`
- **Computer vision:** OpenCV `BackgroundSubtractorMOG2` for motion detection, `osascript` for macOS app switching
- **Frontend:** Vanilla HTML/CSS/JS, zero frameworks, maximum vibes. GitHub dark theme. Animated contribution graph. Confetti on commit.
- **Commit engine:** NumPy Dirichlet-Multinomial model for realistic burst scheduling weighted by weekday and hour-of-day distributions
- **Calendar integration:** OAuth 2.0 Desktop App flow, cached token, full read/write Calendar scope

---

## Challenges We Ran Into

- macOS uses port 5000 for AirPlay and port 8080 for something else. We are now on port 7777.
- The Google OAuth token cached at `~/.larpmax_gcal_token.pickle` didn't have write scope. We deleted it and started a new one at `~/.devamine_gcal_token.pickle`.
- `python` is not a command on macOS. `python3` is. This affected 100% of our team.
- YouTube cannot be embedded in an iframe. We opened a new tab. Problem solved.

---

## Accomplishments We're Proud Of

- The commit graph looks genuinely indistinguishable from a real developer's
- Boss Mode has a sub-200ms response time from motion detection to app switch
- The meeting template *"Quick Sync (30 min max, I promise)"* defaults to 1-hour duration
- We got Google Calendar integration working and it does in fact add real meetings to your real calendar
- Zero actual features were shipped during the development of this tool

---

## What We Learned

- Dirichlet distributions with concentration < 1 produce overdispersed, bursty patterns that look exactly like how real developers commit
- OpenCV background subtraction is surprisingly good at detecting someone creeping up behind you
- `everyone@company.com` is almost always a valid email
- The gap between "looking productive" and "being productive" is exactly one hackathon weekend

---

## What's Next

- Mobile app so you can fake commits from your phone
- AI-generated PR descriptions that sound deeply technical
- Integration with Jira to auto-move tickets to "In Progress" and back to "To Do" on a schedule
- "Deep Work" mode that plays lo-fi music and blocks Slack (does not block YouTube)
- Actual productivity features (unlikely)

---

## Built With

`python` `opencv` `google-calendar-api` `html` `css` `javascript` `numpy` `osascript` `vibes`
