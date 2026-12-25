import importlib
import importlib.util
import importlib.machinery
from pathlib import Path
import streamlit as st
from langchain_core.messages import HumanMessage
from engine import (
    get_db_connection,
    SQLiteUserChatHistory,
    generate_speech,
    register_user,
    authenticate_user,
    process_voice_message,
)

_g_file = next((p for p in Path(__file__).parent.iterdir() if p.is_file() and "game" in p.name.lower()), None)
if _g_file:
    _loader = importlib.machinery.SourceFileLoader("game", str(_g_file))
    _spec = importlib.util.spec_from_loader("game", _loader)
    game = importlib.util.module_from_spec(_spec)
    _loader.exec_module(game)
else:
    class _DummyGame:
        @staticmethod
        def render_game():
            st.warning("game.py not found in repository root.")
    game = _DummyGame()

SUPPORT_URL = ""

st.set_page_config(page_title="Ũĩ Mũseũvye — Kĩkamba & English AI Tutor", page_icon="🇰🇪", layout="wide")

UI_TEXT = {
    "Kĩkamba": {
        "subtitle": "Mũĩ nĩ mũtae — Mũmanyĩsya wa Kĩkamba na Kĩsũngũ",
        "login_tab": "Lika (Login)",
        "reg_tab": "Ĩyandĩkĩthye (Register)",
        "guest_btn": "▶ Endeea ta Mũeni (Demo)",
        "tutor_tab": "🤖 Kĩvanza kya Kũmanyĩsya (AI Tutor)",
        "game_tab": "🎮 Ĩthaũ ya Kĩkamba (Kĩkamba Game)",
        "lesson_lbl": "Nyuva Ĩsomo (Choose Lesson)",
        "voice_spd": "Ũtũlũ wa Wasya (Voice Speed)",
        "voice_gen": "Wasya wa Mũmanyĩsya",
        "clear_btn": "Vuta wĩa Wakwa",
        "vowel_hint": "⌨️ Tũmĩa ndemwa ii sya Kĩkamba (ĩ, ũ):",
        "chat_placeholder": "Andĩka ĩkũlyo yaku vaa kana ũtũmĩe makolofoni...",
    },
    "English": {
        "subtitle": "Mũĩ nĩ mũtae — Kĩkamba & English AI Tutor",
        "login_tab": "Login",
        "reg_tab": "Register",
        "guest_btn": "▶ Continue as Guest (Demo)",
        "tutor_tab": "🤖 Conversational Tutoring Canvas",
        "game_tab": "🎮 Kĩkamba Learning Game",
        "lesson_lbl": "Choose Lesson Module",
        "voice_spd": "Voice Speed",
        "voice_gen": "Tutor Voice",
        "clear_btn": "Clear My History",
        "vowel_hint": "⌨️ Tap copy icon on any Kĩkamba letter to paste into your answer:",
        "chat_placeholder": "Type your Kĩkamba or English question here...",
    },
}

LESSONS = [
    "1. Ndetembo (Kĩkamba Vowels: a, e, i, ĩ, o, u, ũ)",
    "2. Ngethi sya Kĩla Mũthenya (Daily Greetings: Mũuo, Wĩ mũseo)",
    "3. Mũsyĩ na Andũ (Family & Relatives)",
    "4. Motalo (Numbers 1–100)",
    "5. Kĩoko, Mũthenya na Ũtukũ (Time & Days)",
    "6. Malĩu na Kĩw'ũ (Food, Water & Hospitality)",
    "7. Thoko na Kũthooa (Market & Buying)",
    "8. Nthimo sya Akamba (Kĩkamba Proverbs & Wisdom)",
    "9. Kwĩmanyĩsya Kĩsũngũ: Sivitalĩ (Elder English: Hospital & Clinic)",
    "10. Kwĩmanyĩsya Kĩsũngũ: M-Pesa na Bengi (Elder English: Mobile Money & Bank)",
    "11. Kwĩmanyĩsya Kĩsũngũ: Kyalo na Nzĩa (Elder English: Travel & Directions)",
    "12. Kũneena na Mũmanyĩsya (Free Kĩkamba / English Conversation)",
]

def get_metrics(username: str) -> tuple[int, int, int]:
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT xp, correct_count, attempt_count FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    return (row[0], row[1], row[2]) if row else (0, 0, 0)

def update_metrics(username: str, is_correct: bool):
    conn = get_db_connection()
    cur = conn.cursor()
    xp_add = 15 if is_correct else 3
    c_add = 1 if is_correct else 0
    cur.execute(
        "UPDATE users SET xp = xp + ?, correct_count = correct_count + ?, attempt_count = attempt_count + 1 WHERE username = ?",
        (xp_add, c_add, username),
    )
    conn.commit()
    try:
        conn.sync()
    except Exception:
        pass

if "username" not in st.session_state:
    st.session_state["username"] = ""

with st.sidebar:
    ui_lang = st.radio("🌐 Language / Kĩthyomo", ["Kĩkamba", "English"], horizontal=True)
    t = UI_TEXT[ui_lang]
    st.markdown(f"### 🇰🇪 Ũĩ Mũseũvye\n*{t['subtitle']}*")
    st.divider()

    if not st.session_state["username"]:
        t1, t2 = st.tabs([t["login_tab"], t["reg_tab"]])
        with t1:
            lu = st.text_input("Username", key="lu")
            lp = st.text_input("Password", type="password", key="lp")
            if st.button("Login", use_container_width=True):
                if authenticate_user(lu, lp):
                    st.session_state["username"] = lu.strip().lower()
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
        with t2:
            ru = st.text_input("Choose Username", key="ru")
            rd = st.text_input("Display Name", key="rd")
            rp = st.text_input("Choose Password (min 4 chars)", type="password", key="rp")
            if st.button("Create Account", use_container_width=True):
                ok, msg = register_user(ru, rp, rd)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)
        if st.button(t["guest_btn"], use_container_width=True):
            register_user("mgeni_demo", "demo1234", "Mũeni")
            st.session_state["username"] = "mgeni_demo"
            st.rerun()
    else:
        username = st.session_state["username"]
        xp, corr, att = get_metrics(username)
        acc = int((corr / att) * 100) if att else 100
        st.success(f"👤 **{username}** | ⭐ **{xp} XP** | 🎯 **{acc}%**")
        lesson_selection = st.selectbox(t["lesson_lbl"], LESSONS)
        voice_speed = st.select_slider(t["voice_spd"], options=["-20%", "-10%", "+0%", "+10%"], value="+0%")
        voice_gender = st.radio(t["voice_gen"], ["Female", "Male"], horizontal=True)
        if st.button(t["clear_btn"], use_container_width=True):
            SQLiteUserChatHistory(username).clear()
            st.rerun()
        if st.button("Logout", use_container_width=True):
            st.session_state["username"] = ""
            st.rerun()
        if SUPPORT_URL:
            st.link_button("💚 Support Ũĩ Mũseũvye", SUPPORT_URL, use_container_width=True)

if not st.session_state["username"]:
    st.title("🇰🇪 Ũĩ Mũseũvye")
    st.subheader(t["subtitle"])
    st.info("👈 Log in, register, or tap **Continue as Guest (Demo)** in the sidebar to begin.")
    st.stop()

username = st.session_state["username"]
tab_tutor, tab_game = st.tabs([t["tutor_tab"], t["game_tab"]])

with tab_tutor:
    st.subheader(t["tutor_tab"])
    hist = SQLiteUserChatHistory(username)
    saved = hist.messages
    if not saved:
        welcome = f"Mũuo {username}! Nĩ mũseo kũkwona. Let's begin {lesson_selection}."
        with st.chat_message("assistant"):
            st.write(welcome)

    for idx, msg in enumerate(saved):
        role = "user" if isinstance(msg, HumanMessage) else "assistant"
        with st.chat_message(role):
            st.write(msg.content)
            if role == "assistant":
                mp3_f = Path(f"speech_{username}_{idx}.mp3")
                if mp3_f.exists():
                    st.audio(mp3_f.read_bytes(), format="audio/mp3")

    st.caption(t["vowel_hint"])
    cols = st.columns(5)
    for idx, ch in enumerate(["ĩ", "ũ", "Ĩ", "Ũ", "ng'"]):
        cols[idx].code(ch, language=None)

    voice_audio = st.audio_input("🎙️ Neena na Mũmanyĩsya (Speak Kĩkamba or English)", key=f"elder_mic_{len(saved)}")
    if voice_audio:
        with st.spinner("🎙️ Mũmanyĩsya nũkwĩthukĩĩsya..."):
            audio_bytes = voice_audio.getvalue()
            ctx = f"[Context: {lesson_selection} | UI Language: {ui_lang}]"
            raw_v = process_voice_message(username, audio_bytes, ctx, voice_audio.type)
            if "[EVAL: CORRECT]" in raw_v:
                update_metrics(username, True)
            elif "[EVAL: INCORRECT]" in raw_v:
                update_metrics(username, False)
            clean_v = raw_v.replace("[EVAL: CORRECT]", "").replace("[EVAL: INCORRECT]", "").strip()
            mp3_path = generate_speech(clean_v, filename=f"speech_{username}_{len(saved) + 1}.mp3", speed=voice_speed, gender=voice_gender)
        with st.chat_message("assistant"):
            st.write(clean_v)
            if mp3_path and Path(mp3_path).exists():
                st.audio(Path(mp3_path).read_bytes(), format="audio/mp3", autoplay=True)
        st.rerun()

    if user_input := st.chat_input(t["chat_placeholder"]):
        with st.chat_message("user"):
            st.write(user_input)
        from engine import tutor_executor
        ctx = f"[Context: {lesson_selection} | UI Language: {ui_lang}]"
        res = tutor_executor.invoke(
            {"input": f"{ctx} {user_input}"},
            config={"configurable": {"session_id": username}},
        )
        raw_reply = "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in res.content) if isinstance(res.content, list) else str(res.content)
        if "[EVAL: CORRECT]" in raw_reply:
            update_metrics(username, True)
        elif "[EVAL: INCORRECT]" in raw_reply:
            update_metrics(username, False)
        clean_reply = raw_reply.replace("[EVAL: CORRECT]", "").replace("[EVAL: INCORRECT]", "").strip()
        mp3_path = generate_speech(clean_reply, filename=f"speech_{username}_{len(saved) + 1}.mp3", speed=voice_speed, gender=voice_gender)
        with st.chat_message("assistant"):
            st.write(clean_reply)
            if mp3_path and Path(mp3_path).exists():
                st.audio(Path(mp3_path).read_bytes(), format="audio/mp3", autoplay=True)
        st.rerun()
def render_game():
    html = HTML_TEMPLATE.replace("__HERO__", HERO_URI).replace("__TUNE__", TUNE_URI).replace("__WARN__", WARN_URI)
    components.html(html, height=460)

