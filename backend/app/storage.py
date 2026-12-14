from __future__ import annotations
import json, sqlite3, uuid, os
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "briefmind.db"
DB_PATH = Path(os.getenv("BRIEFMIND_DB_PATH", str(DEFAULT_DB_PATH))).expanduser()

def now(): return datetime.now(timezone.utc).isoformat()

@contextmanager
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con=sqlite3.connect(DB_PATH, timeout=15.0)
    con.row_factory=sqlite3.Row
    con.execute("PRAGMA busy_timeout=15000")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()

def init_db():
    with connect() as con:
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA synchronous=NORMAL")
        con.execute("""CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY, owner_token TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
            original_request TEXT NOT NULL, analysis_json TEXT NOT NULL,
            brief_json TEXT NOT NULL, title TEXT NOT NULL DEFAULT 'Untitled project'
        )""")
        con.execute("CREATE INDEX IF NOT EXISTS idx_sessions_owner_updated ON sessions(owner_token, updated_at DESC)")
        con.commit()

def create_session(original_request: str, analysis: dict[str, Any], owner_token: str, title: str | None=None) -> str:
    sid=str(uuid.uuid4())
    timestamp=now()
    with connect() as con:
        con.execute("INSERT INTO sessions(id,owner_token,created_at,updated_at,original_request,analysis_json,brief_json,title) VALUES(?,?,?,?,?,?,?,?)",
                    (sid,owner_token,timestamp,timestamp,original_request,json.dumps(analysis,ensure_ascii=False),json.dumps(analysis.get("brief",{}),ensure_ascii=False),title or "Untitled project"))
        con.commit()
    return sid

def get_session(sid: str, owner_token: str):
    with connect() as con:
        row=con.execute("SELECT * FROM sessions WHERE id=? AND owner_token=?",(sid,owner_token)).fetchone()
    if not row: return None
    return {"id":row["id"],"created_at":row["created_at"],"updated_at":row["updated_at"],"original_request":row["original_request"],"analysis":json.loads(row["analysis_json"]),"brief":json.loads(row["brief_json"]),"title":row["title"]}

def update_session(sid: str, owner_token: str, analysis: dict[str, Any] | None=None, brief: dict[str, Any] | None=None, title: str | None=None):
    with connect() as con:
        row=con.execute("SELECT analysis_json,brief_json,title FROM sessions WHERE id=? AND owner_token=?",(sid,owner_token)).fetchone()
        if not row: return False
        a=json.dumps(analysis,ensure_ascii=False) if analysis is not None else row["analysis_json"]
        b=json.dumps(brief,ensure_ascii=False) if brief is not None else row["brief_json"]
        t=title if title is not None else row["title"]
        con.execute("UPDATE sessions SET updated_at=?,analysis_json=?,brief_json=?,title=? WHERE id=? AND owner_token=?",(now(),a,b,t,sid,owner_token))
        con.commit()
    return True

def list_sessions(owner_token: str, limit=20):
    with connect() as con:
        rows=con.execute("SELECT id,created_at,updated_at,original_request,title,analysis_json FROM sessions WHERE owner_token=? ORDER BY updated_at DESC LIMIT ?",(owner_token,limit)).fetchall()
    result=[]
    for r in rows:
        a=json.loads(r["analysis_json"])
        result.append({"id":r["id"],"created_at":r["created_at"],"updated_at":r["updated_at"],"title":r["title"],"summary":a.get("summary",""),"preview":r["original_request"][:120]})
    return result

def delete_session(sid: str, owner_token: str):
    with connect() as con:
        cur=con.execute("DELETE FROM sessions WHERE id=? AND owner_token=?",(sid,owner_token))
        con.commit()
        return cur.rowcount>0
