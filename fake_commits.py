"""
LARPMAX — Fake GitHub Commits Generator

Fills your contribution graph with realistic-looking commits:
statistically realistic timing (Dirichlet-Multinomial scheduling),
believable commit messages, actual code file changes, and optional
Google Calendar OOO awareness so you never commit during vacation.
"""

import os
import random
import subprocess
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

try:
    from faker import Faker as _Faker
    _fake = _Faker()
    HAS_FAKER = True
except ImportError:
    HAS_FAKER = False

# ---------------------------------------------------------------------------
# Commit message vocabulary
# ---------------------------------------------------------------------------

COMMIT_TEMPLATES = [
    # Features
    "feat: add {noun} {verb}ing support",
    "feat({scope}): implement {noun} {verb}er",
    "feat: wire up {noun} to {scope} pipeline",
    "feat: expose {noun} via REST endpoint",
    "feat({scope}): add pagination to {noun} list",
    "feat: support batch {verb}ing for {noun}s",
    "feat({scope}): introduce {noun} retry mechanism",
    "feat: add {noun} filtering by {scope}",
    "feat({scope}): stream {noun} events via websocket",
    "feat: lazy-evaluate {noun} on first {verb}",
    "feat({scope}): add {noun} TTL to config",
    # Fixes
    "fix: {noun} not {verb}ing correctly on edge case",
    "fix({scope}): null check missing in {noun} handler",
    "fix: race condition in {noun} {verb}er",
    "fix({scope}): off-by-one in {noun} index",
    "fix: {noun} leaking memory after {verb}",
    "fix: handle empty {noun} in {scope} module",
    "fix({scope}): timeout not applied to {noun} fetch",
    "fix: {noun} {verb}er ignoring error return value",
    "fix({scope}): stale {noun} returned after update",
    "fix: double-{verb} guard missing in {noun} handler",
    # Refactors
    "refactor({scope}): extract {noun} into separate service",
    "refactor: simplify {noun} {verb}ing logic",
    "refactor({scope}): rename {noun} for clarity",
    "refactor: consolidate {noun} error handling",
    "refactor({scope}): move {noun} validation to middleware",
    "refactor: replace {noun} polling with event-driven approach",
    "refactor({scope}): decouple {noun} from {scope} layer",
    # Tests
    "test: add unit tests for {noun} {verb}er",
    "test({scope}): cover edge cases in {noun} validation",
    "test: mock {noun} in {scope} integration tests",
    "test({scope}): benchmark {noun} {verb} under load",
    "test: assert {noun} idempotency in retry scenarios",
    "test({scope}): add golden-file tests for {noun} serializer",
    # Chores
    "chore: bump {scope} dependency to latest",
    "chore({scope}): update {noun} config",
    "chore: remove unused {noun} imports",
    "chore({scope}): regenerate {noun} types from schema",
    "chore: prune stale {noun} entries from registry",
    "chore({scope}): sync {noun} env vars across environments",
    # Docs / style / perf / ci
    "docs({scope}): add JSDoc to {noun} {verb}er",
    "docs: document {noun} retry behaviour",
    "style: format {scope} with prettier",
    "perf({scope}): cache {noun} lookup results",
    "perf: lazy-load {noun} on first access",
    "perf({scope}): batch {noun} writes to reduce round-trips",
    "ci: add {noun} check to pipeline",
    "ci({scope}): cache {noun} between workflow runs",
    "ci: gate merge on {noun} {verb} lint",
]

NOUNS = [
    "user", "session", "token", "payload", "request", "response",
    "cache", "queue", "event", "message", "order", "invoice",
    "report", "config", "schema", "migration", "webhook", "job",
    "notification", "subscription", "permission", "role", "audit",
    "metric", "snapshot", "batch", "cursor", "stream", "buffer",
    "connection", "tenant", "workspace", "feature", "experiment",
    "policy", "credential", "pipeline", "artifact", "manifest",
]

VERBS = [
    "process", "validate", "parse", "serialize", "transform",
    "filter", "aggregate", "dispatch", "encode", "decode",
    "resolve", "schedule", "retry", "flush", "persist",
    "hydrate", "normalize", "propagate", "throttle", "debounce",
    "reconcile", "checkpoint", "compact", "publish", "consume",
]

SCOPES = [
    "auth", "api", "db", "core", "ui", "worker", "cache",
    "billing", "admin", "search", "analytics", "notifications",
    "gateway", "infra", "logging", "metrics", "storage",
]

# ---------------------------------------------------------------------------
# Fake code snippet templates
# ---------------------------------------------------------------------------

FAKE_CODE_SNIPPETS = [
    ("utils/{noun}_helper.py", """\
def {verb}_{noun}(data):
    if not data:
        raise ValueError("No {noun} data provided")
    result = _inner_{verb}(data)
    return result


def _inner_{verb}(data):
    return data
"""),
    ("services/{noun}_service.js", """\
const {NOUN}Service = {{
  async {verb}({noun}) {{
    if (!{noun}) throw new Error('Invalid {noun}');
    const result = await db.{noun}s.findOne({{ where: {{ id: {noun}.id }} }});
    return result;
  }},
  async list(opts = {{}}) {{
    const {{ limit = 20, offset = 0 }} = opts;
    return db.{noun}s.findAll({{ limit, offset }});
  }},
}};

module.exports = {NOUN}Service;
"""),
    ("models/{noun}.go", """\
package models

import "time"

type {Noun} struct {{
\tID        int64     `json:"id" db:"id"`
\tCreatedAt time.Time `json:"created_at" db:"created_at"`
\tUpdatedAt time.Time `json:"updated_at" db:"updated_at"`
\tStatus    string    `json:"status" db:"status"`
}}

func (n *{Noun}) Validate() error {{
\tif n.Status == "" {{
\t\treturn ErrInvalid{Noun}Status
\t}}
\treturn nil
}}
"""),
    ("tests/test_{noun}.py", """\
import pytest
from services.{noun}_service import {verb}_{noun}


def test_{verb}_{noun}_happy_path():
    result = {verb}_{noun}({{"id": 1}})
    assert result is not None


def test_{verb}_{noun}_empty_raises():
    with pytest.raises(ValueError):
        {verb}_{noun}(None)
"""),
    ("lib/{scope}/{noun}.ts", """\
import {{ Injectable }} from '@nestjs/common';

@Injectable()
export class {Noun}{Verb}Service {{
  private readonly cache = new Map<string, {Noun}>();

  async {verb}(id: string): Promise<{Noun}> {{
    if (this.cache.has(id)) {{
      return this.cache.get(id)!;
    }}
    const result = await this.fetch{Noun}(id);
    this.cache.set(id, result);
    return result;
  }}

  private async fetch{Noun}(id: string): Promise<{Noun}> {{
    throw new Error('Not implemented');
  }}
}}
"""),
    ("internal/{scope}/{noun}_handler.go", """\
package {scope}

import (
\t"context"
\t"fmt"
)

type {Noun}Handler struct {{
\tsvc {Noun}Service
}}

func New{Noun}Handler(svc {Noun}Service) *{Noun}Handler {{
\treturn &{Noun}Handler{{svc: svc}}
}}

func (h *{Noun}Handler) Handle(ctx context.Context, req *{Noun}Request) (*{Noun}Response, error) {{
\tif req == nil {{
\t\treturn nil, fmt.Errorf("{noun}: nil request")
\t}}
\treturn h.svc.{Verb}(ctx, req)
}}
"""),
    ("src/hooks/use{Noun}.ts", """\
import {{ useState, useEffect }} from 'react';

export function use{Noun}(id: string) {{
  const [data, setData] = useState<{Noun} | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {{
    let cancelled = false;
    setLoading(true);
    fetch(`/api/{noun}s/${{id}}`)
      .then(r => r.json())
      .then(d => {{ if (!cancelled) setData(d); }})
      .catch(e => {{ if (!cancelled) setError(e); }})
      .finally(() => {{ if (!cancelled) setLoading(false); }});
    return () => {{ cancelled = true; }};
  }}, [id]);

  return {{ data, loading, error }};
}}
"""),
    ("migrations/{noun}_schema.sql", """\
-- {verb} {noun} support
ALTER TABLE {noun}s
  ADD COLUMN IF NOT EXISTS {verb}ed_at  TIMESTAMP WITH TIME ZONE,
  ADD COLUMN IF NOT EXISTS {verb}ed_by  VARCHAR(255);

CREATE INDEX IF NOT EXISTS idx_{noun}s_{verb}ed_at
  ON {noun}s ({verb}ed_at)
  WHERE {verb}ed_at IS NOT NULL;
"""),
    ("pkg/{scope}/{noun}_store.go", """\
package {scope}

import (
\t"context"
\t"database/sql"
)

type {Noun}Store struct {{
\tdb *sql.DB
}}

func (s *{Noun}Store) Get(ctx context.Context, id int64) (*{Noun}, error) {{
\trow := s.db.QueryRowContext(ctx, `SELECT id, status FROM {noun}s WHERE id = $1`, id)
\tvar m {Noun}
\tif err := row.Scan(&m.ID, &m.Status); err != nil {{
\t\treturn nil, err
\t}}
\treturn &m, nil
}}

func (s *{Noun}Store) {Verb}(ctx context.Context, m *{Noun}) error {{
\t_, err := s.db.ExecContext(ctx,
\t\t`UPDATE {noun}s SET status = $1 WHERE id = $2`,
\t\tm.Status, m.ID,
\t)
\treturn err
}}
"""),
]


def _render(template: str, noun: str, verb: str, scope: str) -> str:
    return (
        template
        .replace("{noun}", noun)
        .replace("{NOUN}", noun.upper())
        .replace("{Noun}", noun.capitalize())
        .replace("{verb}", verb)
        .replace("{VERB}", verb.upper())
        .replace("{Verb}", verb.capitalize())
        .replace("{scope}", scope)
    )


def generate_commit_message() -> str:
    noun = random.choice(NOUNS)
    verb = random.choice(VERBS)
    scope = random.choice(SCOPES)
    template = random.choice(COMMIT_TEMPLATES)
    return _render(template, noun, verb, scope)


def create_fake_file(repo_path: str, noun: str, verb: str) -> str:
    scope = random.choice(SCOPES)
    snippet_tmpl, content_tmpl = random.choice(FAKE_CODE_SNIPPETS)
    rel_path = _render(snippet_tmpl, noun, verb, scope)
    full_path = Path(repo_path) / rel_path
    full_path.parent.mkdir(parents=True, exist_ok=True)
    content = _render(content_tmpl, noun, verb, scope)
    if HAS_FAKER:
        # Append a unique faker-generated comment so every file diff is distinct
        content += f"\n# {_fake.bs()}\n"
    full_path.write_text(content)
    return rel_path


# ---------------------------------------------------------------------------
# ASCII contribution-graph preview
# ---------------------------------------------------------------------------

_SHADES = [" ", "░", "▒", "▓", "█"]


def _shade(n: int) -> str:
    if n == 0:   return _SHADES[0]
    if n <= 2:   return _SHADES[1]
    if n <= 5:   return _SHADES[2]
    if n <= 9:   return _SHADES[3]
    return _SHADES[4]


def print_preview(schedule: list, start: date, end: date) -> None:
    counts: dict = defaultdict(int)
    for dt in schedule:
        counts[dt.date()] += 1

    # Align to Monday of the week containing `start`
    week_start = start - timedelta(days=start.weekday())
    weeks = []
    ws = week_start
    while ws <= end:
        weeks.append(ws)
        ws += timedelta(weeks=1)

    # Month header
    header: list[str] = []
    prev_month = None
    for ws in weeks:
        month = ws.strftime("%b")
        if month != prev_month:
            header.append(f"{month:<4}")
            prev_month = month
        else:
            header.append("    ")

    day_labels = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]

    print()
    print("    " + "".join(header))
    for dow in range(7):
        row = day_labels[dow] + "  "
        for ws in weeks:
            d = ws + timedelta(days=dow)
            if d < start or d > end:
                row += "  "
            else:
                row += _shade(counts[d]) + " "
        print(row)

    active = sum(1 for n in counts.values() if n > 0)
    legend = "  ░ 1-2  ▒ 3-5  ▓ 6-9  █ 10+"
    print(f"\n  {len(schedule)} commits · {active} active days · "
          f"{start.isoformat()} → {end.isoformat()}")
    print(legend)
    print()


# ---------------------------------------------------------------------------
# Core git helpers
# ---------------------------------------------------------------------------

def _ensure_repo(repo_path: str) -> None:
    p = Path(repo_path)
    if not (p / ".git").exists():
        subprocess.run(["git", "init", str(p)], check=True)
        subprocess.run(
            ["git", "commit", "--allow-empty", "-m", "chore: initial commit"],
            cwd=str(p), check=True,
        )


def _do_commit(repo_path: str, dt: datetime, msg: str, noun: str, verb: str) -> None:
    rel_path = create_fake_file(repo_path, noun, verb)
    subprocess.run(["git", "add", rel_path], cwd=repo_path, check=True)
    date_str = dt.strftime("%Y-%m-%dT%H:%M:%S")
    env = os.environ.copy()
    env["GIT_AUTHOR_DATE"] = date_str
    env["GIT_COMMITTER_DATE"] = date_str
    subprocess.run(["git", "commit", "-m", msg], cwd=repo_path, env=env, check=True)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def push_fake_commits(
    repo_path: str,
    count: int = 20,
    backfill_days: int = 90,
    push: bool = False,
    use_calendar: bool = False,
    dry_run: bool = False,
    seed: int = None,
) -> None:
    """
    Generate realistic fake commits for a git repo.

    repo_path     — path to target repo (init'd if missing)
    count         — number of commits to generate
    backfill_days — spread commits over the past N days (0 = today only)
    push          — push to origin after committing
    use_calendar  — skip OOO dates from Google Calendar
    dry_run       — show preview only, don't write commits
    seed          — random seed for reproducible schedules
    """
    import patterns

    repo_path = str(Path(repo_path).expanduser().resolve())
    today = date.today()
    start = today - timedelta(days=max(backfill_days, 0))
    end = today

    blocked: set = set()
    if use_calendar:
        import calendar_sync
        print("[larpmax] Fetching OOO dates from Google Calendar…")
        try:
            blocked = calendar_sync.get_blocked_dates(start, end)
            if blocked:
                print(f"[larpmax] Skipping {len(blocked)} OOO day(s)")
        except Exception as exc:
            print(f"[larpmax] Calendar unavailable ({exc}), continuing without it.",
                  file=sys.stderr)

    schedule = patterns.generate_schedule(start, end, count, blocked=blocked, seed=seed)
    print_preview(schedule, start, end)

    if dry_run:
        print("[larpmax] Dry run — no commits written.")
        return

    if not schedule:
        print("[larpmax] Nothing to commit.")
        return

    _ensure_repo(repo_path)
    print(f"[larpmax] Writing {len(schedule)} commits to {repo_path}")

    for i, dt in enumerate(schedule, 1):
        noun = random.choice(NOUNS)
        verb = random.choice(VERBS)
        msg = generate_commit_message()
        _do_commit(repo_path, dt, msg, noun, verb)
        print(f"  [{i}/{len(schedule)}] {dt.strftime('%Y-%m-%d %H:%M')}  {msg}")

    if push:
        subprocess.run(["git", "push"], cwd=repo_path, check=True)
        print("[larpmax] Pushed to origin.")

    print("[larpmax] Done.")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="LARPMAX — fill your GitHub contribution graph with realistic commits",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("repo", help="Path to git repo (init'd if missing)")
    parser.add_argument("-n", "--count", type=int, default=20,
                        help="Number of commits to generate")
    parser.add_argument("-d", "--days", type=int, default=90,
                        help="Backfill over N past days")
    parser.add_argument("--push", action="store_true",
                        help="Push to origin when done")
    parser.add_argument("--calendar", action="store_true",
                        help="Skip OOO dates from Google Calendar")
    parser.add_argument("--dry-run", action="store_true",
                        help="Preview schedule without writing commits")
    parser.add_argument("--seed", type=int, default=None,
                        help="Random seed for reproducible output")
    args = parser.parse_args()

    push_fake_commits(
        args.repo,
        count=args.count,
        backfill_days=args.days,
        push=args.push,
        use_calendar=args.calendar,
        dry_run=args.dry_run,
        seed=args.seed,
    )
