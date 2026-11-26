"""
services/report_store.py
==========================
sqlite3-backed persistence for:
  - scan/clean history (Reports page)
  - scheduled cleaning jobs (Scheduler page)

Also provides export_html_report(), the HTML exporter used by the global
"Export Report" toolbar action and Settings > Report Format default.
"""

from __future__ import annotations
import sqlite3
import os
import datetime as dt
from contextlib import contextmanager

import app_config

SCHEMA = """
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    kind TEXT NOT NULL,           -- 'scan' or 'clean'
    page TEXT NOT NULL,
    items_count INTEGER NOT NULL,
    space_bytes INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS scheduled_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    frequency TEXT NOT NULL,      -- Daily / Weekly / Monthly
    time_of_day TEXT NOT NULL,
    categories TEXT NOT NULL,     -- comma-separated
    enabled INTEGER NOT NULL DEFAULT 1
);
"""


@contextmanager
def _connect():
    conn = sqlite3.connect(app_config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with _connect() as conn:
        conn.executescript(SCHEMA)


def add_history_entry(kind: str, page: str, items_count: int, space_bytes: int):
    with _connect() as conn:
        conn.execute(
            "INSERT INTO history (timestamp, kind, page, items_count, space_bytes) VALUES (?, ?, ?, ?, ?)",
            (dt.datetime.now().isoformat(timespec="seconds"), kind, page, items_count, space_bytes),
        )


def get_history(limit: int = 100) -> list[sqlite3.Row]:
    with _connect() as conn:
        cur = conn.execute("SELECT * FROM history ORDER BY id DESC LIMIT ?", (limit,))
        return cur.fetchall()


def add_scheduled_job(name: str, frequency: str, time_of_day: str, categories: list[str], enabled: bool = True):
    with _connect() as conn:
        conn.execute(
            "INSERT INTO scheduled_jobs (name, frequency, time_of_day, categories, enabled) VALUES (?, ?, ?, ?, ?)",
            (name, frequency, time_of_day, ",".join(categories), int(enabled)),
        )


def get_scheduled_jobs() -> list[sqlite3.Row]:
    with _connect() as conn:
        cur = conn.execute("SELECT * FROM scheduled_jobs ORDER BY id DESC")
        return cur.fetchall()


def delete_scheduled_job(job_id: int):
    with _connect() as conn:
        conn.execute("DELETE FROM scheduled_jobs WHERE id = ?", (job_id,))


# --------------------------------------------------------------------------
# HTML report export
# --------------------------------------------------------------------------
def export_html_report(title: str, rows: list[dict], total_files: int, total_size_text: str) -> str:
    """Writes an HTML report to REPORTS_FOLDER and returns the file path."""
    os.makedirs(app_config.REPORTS_FOLDER, exist_ok=True)
    filename = f"{title.replace(' ', '_')}_{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
    path = os.path.join(app_config.REPORTS_FOLDER, filename)

    row_html = "\n".join(
        f"<tr><td>{r.get('name','')}</td><td>{r.get('files','—')}</td>"
        f"<td>{r.get('size','—')}</td><td>{r.get('risk','LOW')}</td></tr>"
        for r in rows
    )

    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>{title} — {app_config.TOOL_NAME}</title>
<style>
 body {{ background:#0a0d14; color:#e7f6fb; font-family: Segoe UI, Arial, sans-serif; padding: 32px; }}
 h1 {{ color:#22d3ee; letter-spacing:1px; }}
 table {{ border-collapse: collapse; width:100%; margin-top:16px; }}
 th, td {{ border-bottom:1px solid #173042; padding:8px 10px; text-align:left; font-size:13px; }}
 th {{ color:#7b93a3; text-transform:uppercase; font-size:11px; }}
 .summary {{ color:#7b93a3; margin-top:6px; }}
 .footer {{ color:#4d6373; margin-top:32px; font-size:11px; }}
</style></head>
<body>
<h1>{title}</h1>
<div class="summary">Generated {dt.datetime.now().strftime('%d %b %Y %H:%M')} — {app_config.TOOL_NAME} {app_config.VERSION_DISPLAY}</div>
<table>
<tr><th>Item</th><th>Files</th><th>Size</th><th>Risk</th></tr>
{row_html}
</table>
<div class="summary">Total: {total_files:,} files — {total_size_text} recoverable</div>
<div class="footer">{app_config.COPYRIGHT}</div>
</body></html>"""

    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html)
    return path
