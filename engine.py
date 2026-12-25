import os
import re
import sqlite3
import asyncio
import hashlib
import streamlit as st
from google import genai
from google.genai import types
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_core.runnables.history import RunnableWithMessageHistory
import edge_tts

for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "TURSO_DATABASE_URL", "TURSO_AUTH_TOKEN"):
    if k in st.secrets and not os.environ.get(k):
        os.environ[k] = str(st.secrets[k])

DB_PATH = "ui_museuvye.db"

def get_db_connection():
    t_url = os.environ.get("TURSO_DATABASE_URL", "")
    t_tok = os.environ.get("TURSO_AUTH_TOKEN", "")
    if t_url and t_tok:
        try:
            import libsql_experimental as libsql
            return libsql.connect(DB_PATH, sync_url=t_url, auth_token=t_tok)
        except Exception:
            pass
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def init_db():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            display_name TEXT,
            xp INTEGER DEFAULT 0,
            correct_count INTEGER DEFAULT 0,
            attempt_count INTEGER DEFAULT 0
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    try:
        conn.sync()
    except Exception:
        pass

init_db()

def _hash_pw(pw: str) -> str:
    return hashlib.sha256(pw.strip().encode("utf-8")).hexdigest()

def register_user(username: str, password: str, display_name: str = "") -> tuple[bool, str]:
    u = username.strip().lower()
    if not u or len(password.strip()) < 4:
        return False, "Enter a username and a password of at least 4 characters."
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT username FROM users WHERE username = ?", (u,))
    if cur.fetchone():
        return False, "That username is already taken."
    cur.execute(
        "INSERT INTO users (username, password_hash, display_name) VALUES (?, ?, ?)",
        (u, _hash_pw(password), display_name.strip() or u),
    )
    conn.commit()
    try:
        conn.sync()
    except Exception:
        pass
    return True, "Account created! Mũuo waku."

def authenticate_user(username: str, password: str) -> bool:
    u = username.strip().lower()
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT password_hash FROM users WHERE username = ?", (u,))
    row = cur.fetchone()
    return bool(row and row[0] == _hash_pw(password))

class SQLiteUserChatHistory(BaseChatMessageHistory):
    def __init__(self, session_id: str):
        self.session_id = session_id

    @property
    def messages(self) -> list[BaseMessage]:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT role, content FROM chat_history WHERE session_id = ? ORDER BY id ASC",
            (self.session_id,),
        )
        out = []
        for role, content in cur.fetchall():
            if role == "human":
                out.append(HumanMessage(content=content))
            else:
                out.append(AIMessage(content=content))
        return out

    def add_message(self, message: BaseMessage) -> None:
        role = "human" if isinstance(message, HumanMessage) else "ai"
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO chat_history (session_id, role, content) VALUES (?, ?, ?)",
            (self.session_id, role, str(message.content)),
        )
        conn.commit()
        try:
            conn.sync()
        except Exception:
            pass

    def clear(self) -> None:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM chat_history WHERE session_id = ?", (self.session_id,))
        conn.commit()
        try:
            conn.sync()
        except Exception:
            pass

def get_session_history(session_id: str) -> BaseChatMessageHistory:
    return SQLiteUserChatHistory(session_id)

SYSTEM_PROMPT = """You are Mũmanyĩsya, the warm, patient, culturally rooted Kĩkamba and English AI Tutor for Ũĩ Mũseũvye.
You serve two groups with deep respect:
1. Learners mastering Kĩkamba (using proper orthography with 'ĩ' and 'ũ', e.g., Mũuo, Nĩ mũseo, Mũnyanyawa, Ũĩ, Kĩĩma).
2. Kĩkamba-speaking elders learning practical English (Kwĩmanyĩsya Kĩsũngũ) for hospitals, M-Pesa, banking, travel, and daily life — explain English gently in warm Kĩkamba first, then give clear, simple English phrases.

Rules:
- Keep responses encouraging, concise, and easy to read aloud.
- When quizzing or checking a learner's answer, end your response with [EVAL: CORRECT] if they got it right, or [EVAL: INCORRECT] if they need another try.
- Never overwhelm elders with grammar jargon; use everyday Kenyan examples from Machakos, Kitui, and Makueni."""

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite", temperature=0.3)

prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    MessagesPlaceholder(variable_name="history"),
    ("human", "{input}"),
])

tutor_executor = RunnableWithMessageHistory(
    prompt | llm,
    get_session_history,
    input_messages_key="input",
    history_messages_key="history",
)

def process_voice_message(username: str, audio_bytes: bytes, context_header: str, mime_type: str = "audio/wav") -> str:
    api_k = st.secrets.get("GEMINI_API_KEY") or st.secrets.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    g_client = genai.Client(api_key=api_k)
    try:
        stt = g_client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=[
                types.Part.from_bytes(data=audio_bytes, mime_type=mime_type or "audio/wav"),
                "Transcribe this spoken audio accurately in Kĩkamba or English. Output only the spoken words."
            ],
        )
        spoken_text = (stt.text or "").strip() or "[Spoken Voice Message]"
    except Exception as e:
        return f"🎙️ Audio check ({mime_type}): {e}"
    res = tutor_executor.invoke(
        {"input": f"{context_header} [Spoken via microphone]: {spoken_text}"},
        config={"configurable": {"session_id": username}},
    )
    if isinstance(res.content, list):
        return "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in res.content)
    return str(res.content)

def _clean_for_tts(text: str) -> str:
    t = re.sub(r"[*#_`~>\[\]]", "", text)
    t = t.replace("ĩ", "ee").replace("Ĩ", "Ee").replace("ũ", "oo").replace("Ũ", "Oo")
    return re.sub(r"\s+", " ", t).strip()[:900]

def generate_speech(text: str, filename: str = "speech.mp3", speed: str = "+0%", gender: str = "Female") -> str:
    clean = _clean_for_tts(text)
    if not clean:
        return ""
    voice = "en-KE-AsiliaNeural" if gender == "Female" else "en-KE-ChilembaNeural"
    async def _run():
        comm = edge_tts.Communicate(clean, voice, rate=speed)
        await comm.save(filename)
    try:
        asyncio.run(_run())
        return filename
    except Exception:
        return ""
