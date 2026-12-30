import os
import sqlite3
import uuid
from datetime import datetime

DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'instance',
    'chats.db',
)


def _get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_chat_db():
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                owner_email TEXT NOT NULL,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                is_crisis INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_conv_owner ON conversations(owner_email, updated_at DESC)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_msg_conv ON messages(conversation_id, id ASC)"
        )


def _now_iso():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _auto_title(text, max_len=46):
    cleaned = " ".join((text or "").strip().split())
    if not cleaned:
        return "New chat"
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 1].rstrip() + "…"


def create_conversation(owner_email, title="New chat"):
    init_chat_db()
    conv_id = uuid.uuid4().hex
    now = _now_iso()
    owner = (owner_email or "anonymous").lower().strip()
    title_clean = _auto_title(title) if title and title != "New chat" else "New chat"
    with _get_conn() as conn:
        conn.execute(
            "INSERT INTO conversations (id, owner_email, title, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (conv_id, owner, title_clean, now, now),
        )
    return {
        "id": conv_id,
        "title": title_clean,
        "created_at": now,
        "updated_at": now,
    }


def list_conversations(owner_email, query=""):
    init_chat_db()
    owner = (owner_email or "anonymous").lower().strip()
    q = (query or "").strip().lower()
    with _get_conn() as conn:
        if q:
            like = f"%{q}%"
            rows = conn.execute(
                """
                SELECT id, title, created_at, updated_at
                FROM conversations
                WHERE owner_email = ? AND LOWER(title) LIKE ?
                ORDER BY updated_at DESC, rowid DESC
                """,
                (owner, like),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, title, created_at, updated_at
                FROM conversations
                WHERE owner_email = ?
                ORDER BY updated_at DESC, rowid DESC
                """,
                (owner,),
            ).fetchall()
    return [dict(r) for r in rows]


def get_conversation(owner_email, conv_id):
    init_chat_db()
    owner = (owner_email or "anonymous").lower().strip()
    with _get_conn() as conn:
        conv = conn.execute(
            "SELECT id, title, created_at, updated_at FROM conversations WHERE id = ? AND owner_email = ?",
            (conv_id, owner),
        ).fetchone()
        if not conv:
            return None
        msgs = conn.execute(
            """
            SELECT id, role, content, is_crisis, created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
            """,
            (conv_id,),
        ).fetchall()
    data = dict(conv)
    data["messages"] = [
        {
            "id": m["id"],
            "role": m["role"],
            "content": m["content"],
            "is_crisis": bool(m["is_crisis"]),
            "created_at": m["created_at"],
        }
        for m in msgs
    ]
    return data


def rename_conversation(owner_email, conv_id, new_title):
    init_chat_db()
    owner = (owner_email or "anonymous").lower().strip()
    title_clean = _auto_title(new_title, max_len=60)
    now = _now_iso()
    with _get_conn() as conn:
        cur = conn.execute(
            "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ? AND owner_email = ?",
            (title_clean, now, conv_id, owner),
        )
        if cur.rowcount == 0:
            return None
    return {"id": conv_id, "title": title_clean, "updated_at": now}


def delete_conversation(owner_email, conv_id):
    init_chat_db()
    owner = (owner_email or "anonymous").lower().strip()
    with _get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM conversations WHERE id = ? AND owner_email = ?",
            (conv_id, owner),
        )
        return cur.rowcount > 0


def append_message(owner_email, conv_id, role, content, is_crisis=False):
    init_chat_db()
    owner = (owner_email or "anonymous").lower().strip()
    now = _now_iso()
    with _get_conn() as conn:
        conv = conn.execute(
            "SELECT id, title FROM conversations WHERE id = ? AND owner_email = ?",
            (conv_id, owner),
        ).fetchone()
        if not conv:
            return None
        conn.execute(
            "INSERT INTO messages (conversation_id, role, content, is_crisis, created_at) VALUES (?, ?, ?, ?, ?)",
            (conv_id, role, content, 1 if is_crisis else 0, now),
        )
        new_title = conv["title"]
        if role == "user" and conv["title"] == "New chat":
            new_title = _auto_title(content)
        conn.execute(
            "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
            (new_title, now, conv_id),
        )
    return new_title


def get_history_for_llm(owner_email, conv_id, max_turns=10):
    conv = get_conversation(owner_email, conv_id)
    if not conv:
        return []
    turns = []
    pending_user = None
    for m in conv["messages"]:
        if m["role"] == "user":
            pending_user = m["content"]
        elif m["role"] == "bot" and pending_user is not None:
            turns.append({"user": pending_user, "bot": m["content"]})
            pending_user = None
    return turns[-max_turns:]


# Initialize schema on import
init_chat_db()
