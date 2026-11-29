"""
app.py
------
The main Streamlit app: sidebar navigation, styling and all six pages.

Run it with:   streamlit run app.py

How the files connect:
  app.py -> vocabulary.py   (10 AI vocabulary words)
         -> quiz.py         (5 AI quiz questions + scoring)
         -> ai_engine.py    (AI lessons, API key check, error type)
         -> pronunciation.py (gTTS audio)
         -> progress.py     (saves and loads quiz scores in data/progress.json)

Design note: all colours are set explicitly in the CSS below, and cards, tables,
bars and messages are drawn with our own HTML. This keeps the look the same
whether Streamlit is in its light or dark theme.
"""

import html

import streamlit as st

import ai_engine
import progress
import pronunciation
import quiz as quiz_module
import vocabulary as vocab_module
from ai_engine import AIEngineError

# This must be the first Streamlit command in the script.
st.set_page_config(
    page_title="Lingua - Language Learning",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

LANGUAGES = ["English", "French", "German", "Spanish", "Japanese"]
LEVELS = ["Beginner", "Intermediate", "Advanced"]
PAGES = [
    "🏠 Home",
    "📚 Learn Vocabulary",
    "🧠 AI Lessons",
    "📝 Practice Quiz",
    "🔊 Pronunciation",
    "📈 My Progress",
]

# Colour and picture for each language card on the Home page
COURSE_STYLE = {
    "English": ("#2D9CFF", "📖"),
    "French": ("#FF8A3D", "🥐"),
    "German": ("#7DBB3C", "🥨"),
    "Spanish": ("#F2A71B", "💃"),
    "Japanese": ("#8B6CF0", "🌸"),
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');

/* ================= Page frame: blue background + light panel ================= */
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { background: #2D9CFF !important; }
.stApp { font-family: 'Poppins', 'Segoe UI', sans-serif; }
header[data-testid="stHeader"] { background: transparent !important; }
.block-container {
    background: #F7F9FC !important; border-radius: 26px; margin: 1.2rem auto;
    padding: 2rem 2.4rem 2.6rem 2.4rem; max-width: 1150px;
}
/* Do not dim the page while it reloads */
.stApp [data-stale="true"] { opacity: 1 !important; }

/* ================= Text colours (readable in any Streamlit theme) ================= */
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
.stApp p, .stApp li, .stApp label { color: #1F2A44 !important; }
.stApp hr { border-color: #E1E8F2 !important; }

/* ================= Sidebar ================= */
section[data-testid="stSidebar"], section[data-testid="stSidebar"] > div { background: #FFFFFF !important; }
section[data-testid="stSidebar"] { border-right: 1px solid #E6EBF2; }

.brand { font-size: 1.6rem; font-weight: 700; color: #2D9CFF; margin-bottom: 0.2rem; }
.brand-sub { color: #5F6F8A; font-size: 0.85rem; margin-bottom: 1rem; }

/* Navigation buttons in the sidebar */
.stApp section[data-testid="stSidebar"] .stButton { width: 100%; }
.stApp section[data-testid="stSidebar"] .stButton > button {
    width: 100%; justify-content: flex-start !important; text-align: left;
    background: transparent !important; color: #1F2A44 !important; border: 0 !important;
    box-shadow: none !important; border-radius: 12px !important;
    padding: 0.6rem 0.9rem; font-weight: 500;
}
.stApp section[data-testid="stSidebar"] .stButton > button:hover { background: #F0F6FE !important; color: #1F2A44 !important; }
.stApp section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"],
.stApp section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: #EAF4FF !important; color: #2D9CFF !important; font-weight: 600;
}

.goal { background: #EAF4FF; border-radius: 14px; padding: 14px 16px; margin-top: 10px; }
.goal-title { font-weight: 600; color: #1F2A44; }
.goal-sub { color: #5B6B86; font-size: 0.85rem; }
.bar { height: 8px; background: #CFE5FF; border-radius: 8px; margin-top: 8px; }
.bar div { height: 100%; background: #2D9CFF; border-radius: 8px; }

/* ================= Form controls: always white with dark text ================= */
.stApp div[data-baseweb="input"], .stApp div[data-baseweb="base-input"],
.stApp div[data-baseweb="textarea"], .stApp div[data-baseweb="select"] > div {
    background: #FFFFFF !important; border: 1px solid #D3DDEC !important; border-radius: 10px !important;
}
.stApp input, .stApp textarea {
    background: #FFFFFF !important; color: #1F2A44 !important; -webkit-text-fill-color: #1F2A44 !important;
}
.stApp input::placeholder, .stApp textarea::placeholder { color: #8A94A6 !important; -webkit-text-fill-color: #8A94A6 !important; }
.stApp div[data-baseweb="select"] * { color: #1F2A44 !important; }
.stApp div[data-baseweb="select"] svg { fill: #5F6F8A !important; }

/* The dropdown list that opens under a select box */
div[data-baseweb="popover"] > div, div[data-baseweb="popover"] ul, ul[role="listbox"] {
    background: #FFFFFF !important; border-radius: 12px !important;
}
li[role="option"] { background: #FFFFFF !important; color: #1F2A44 !important; }
li[role="option"] * { color: #1F2A44 !important; }
li[role="option"]:hover, li[role="option"][aria-selected="true"] { background: #EAF4FF !important; }

/* Radio options (quiz answers) look like selectable cards */
.block-container div[role="radiogroup"] label {
    background: #FFFFFF; border: 1px solid #E1E8F2; border-radius: 10px; padding: 8px 12px; margin-bottom: 6px;
}
.block-container div[role="radiogroup"] label:has(input:checked) { border-color: #2D9CFF; background: #EAF4FF; }

.stApp div[data-testid="stForm"] { background: #FFFFFF; border: 1px solid #E1E8F2 !important; border-radius: 14px; }
.stApp div[data-testid="stExpander"] details { background: #FFFFFF !important; border: 1px solid #E1E8F2 !important; border-radius: 12px !important; }
.stApp div[data-testid="stExpander"] summary, .stApp div[data-testid="stExpander"] summary * { color: #1F2A44 !important; }

.stApp button[data-baseweb="tab"] p { color: #5F6F8A !important; font-weight: 600; }
.stApp button[data-baseweb="tab"][aria-selected="true"] p { color: #2D9CFF !important; }
.stApp div[data-baseweb="tab-highlight"] { background-color: #2D9CFF !important; }
.stApp div[data-baseweb="tab-border"] { background-color: #E1E8F2 !important; }

/* ================= Buttons (blue) ================= */
.stApp .stButton > button, .stApp div[data-testid="stFormSubmitButton"] > button {
    background: #2D9CFF !important; color: #FFFFFF !important; border: 0 !important;
    border-radius: 12px !important; padding: 0.55rem 1.3rem; font-weight: 600;
}
.stApp .stButton > button p, .stApp div[data-testid="stFormSubmitButton"] > button p { color: inherit !important; }
.stApp .stButton > button:hover, .stApp div[data-testid="stFormSubmitButton"] > button:hover { background: #1A8BF0 !important; }
.stApp .stButton > button:disabled { opacity: 0.45; }

/* ================= Headings and text ================= */
.hello { color: #2D9CFF; font-size: 1.05rem; margin-bottom: 6px; }
.hello b { font-weight: 700; }
.section-title { font-size: 1.6rem; font-weight: 700; color: #1F2A44; margin: 18px 0 12px 0; }
.page-title { font-size: 1.8rem; font-weight: 700; color: #1F2A44; margin-bottom: 2px; }
.page-sub { color: #5F6F8A; margin-bottom: 18px; }
.muted { color: #5F6F8A; font-size: 0.93rem; }

/* ================= Stat cards, messages, progress bar ================= */
.stat { background: #FFFFFF; border: 1px solid #E1E8F2; border-radius: 14px; padding: 14px 16px; margin-bottom: 10px; }
.stat-label { color: #5F6F8A; font-size: 0.85rem; }
.stat-value { color: #1F2A44; font-size: 1.5rem; font-weight: 700; }

.note { border-radius: 12px; padding: 12px 16px; margin: 8px 0 14px 0; border: 1px solid; color: #1F2A44; font-size: 0.95rem; }
.note-info { background: #EAF4FF; border-color: #BBD9FA; }
.note-warn { background: #FFF6DD; border-color: #F3DC9C; }
.note-ok { background: #EAF8F1; border-color: #BFE8D3; }
.note-err { background: #FDEEEE; border-color: #F5C9C9; }

.pbar-text { color: #1F2A44; font-size: 0.9rem; margin: 6px 0 6px 0; }
.pbar { height: 10px; background: #DCE9FA; border-radius: 10px; margin-bottom: 14px; }
.pbar div { height: 100%; background: #2D9CFF; border-radius: 10px; }

/* ================= Course cards (My Courses) ================= */
.course {
    position: relative; border-radius: 18px; padding: 18px 20px; min-height: 132px;
    color: #FFFFFF; overflow: hidden; margin-bottom: 16px;
}
.course.selected { outline: 3px solid rgba(255,255,255,0.9); outline-offset: -7px; }
.c-name { font-size: 1.25rem; font-weight: 700; color: #FFFFFF; }
.c-sub { font-size: 0.8rem; color: #FFFFFF; margin-bottom: 12px; }
.ring { width: 56px; height: 56px; border-radius: 50%; display: flex; align-items: center; justify-content: center; }
.ring span {
    width: 44px; height: 44px; border-radius: 50%; display: flex; align-items: center;
    justify-content: center; font-size: 0.8rem; font-weight: 700; color: #FFFFFF;
}
.c-emoji { position: absolute; right: 18px; bottom: 8px; font-size: 3.4rem; }
.c-tag { position: absolute; right: 16px; top: 12px; font-size: 0.72rem; font-weight: 600;
         background: rgba(255,255,255,0.3); color: #FFFFFF; padding: 2px 10px; border-radius: 20px; }

/* ================= Planning rows ================= */
.plan {
    display: flex; align-items: center; gap: 14px; background: #FFFFFF;
    border: 1px solid #E1E8F2; border-radius: 14px; padding: 12px 14px; margin-bottom: 12px;
}
.plan-icon { width: 46px; height: 46px; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 1.3rem; }
.plan-title { font-weight: 600; color: #1F2A44; font-size: 0.95rem; }
.plan-sub { color: #5F6F8A; font-size: 0.8rem; }

/* ================= Cards on the other pages ================= */
.card {
    background: #FFFFFF; border: 1px solid #E1E8F2; border-radius: 16px; padding: 16px 18px;
    margin-bottom: 14px; box-shadow: 0 8px 18px -14px rgba(31, 42, 68, 0.35);
}
.word-title { font-size: 1.45rem; font-weight: 700; color: #2D9CFF; }
.reading { color: #5F6F8A; font-size: 0.95rem; margin-bottom: 4px; }
.meaning { color: #1F2A44; font-weight: 600; margin: 6px 0; }
.example { color: #33415C; margin-top: 8px; }

.q-box { background: #F3F7FD; border: 1px solid #E1E8F2; border-radius: 14px; padding: 14px 18px; margin: 14px 0 6px 0; color: #1F2A44; }
.result-ok  { background: #EAF8F1; border: 1px solid #BFE8D3; border-left: 5px solid #34C38F; border-radius: 14px; padding: 14px 18px; margin-bottom: 12px; color: #1F2A44; }
.result-bad { background: #FDEEEE; border: 1px solid #F5C9C9; border-left: 5px solid #F26D6D; border-radius: 14px; padding: 14px 18px; margin-bottom: 12px; color: #1F2A44; }

/* ================= Tables and charts (our own HTML) ================= */
.tbl-wrap { overflow-x: auto; background: #FFFFFF; border: 1px solid #E1E8F2; border-radius: 14px; margin-bottom: 14px; }
table.lingua-table { width: 100%; border-collapse: collapse; font-size: 0.92rem; }
table.lingua-table th { text-align: left; background: #EAF4FF; color: #1F2A44; padding: 10px 12px; font-weight: 600; }
table.lingua-table td { padding: 10px 12px; border-top: 1px solid #EEF2F8; color: #1F2A44; }

.vbars {
    display: flex; align-items: flex-end; gap: 10px; height: 215px; padding: 10px 12px 8px 12px;
    background: #FFFFFF; border: 1px solid #E1E8F2; border-radius: 14px; overflow-x: auto; margin-bottom: 14px;
}
.vbar { flex: 1; min-width: 34px; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; }
.vbar-fill { width: 100%; max-width: 46px; background: #2D9CFF; border-radius: 8px 8px 0 0; }
.vbar-val { font-size: 0.75rem; color: #1F2A44; font-weight: 600; margin-bottom: 3px; }
.vbar-lab { font-size: 0.72rem; color: #5F6F8A; margin-top: 4px; }

.hbars { background: #FFFFFF; border: 1px solid #E1E8F2; border-radius: 14px; padding: 14px 16px; margin-bottom: 14px; }
.hrow { display: flex; align-items: center; gap: 12px; margin: 8px 0; }
.hname { width: 90px; color: #1F2A44; font-size: 0.9rem; font-weight: 500; }
.htrack { flex: 1; height: 14px; background: #EAF0F8; border-radius: 10px; }
.hfill { height: 100%; border-radius: 10px; }
.hval { width: 46px; text-align: right; color: #1F2A44; font-size: 0.85rem; font-weight: 600; }
</style>
"""


# --------------------------------------------------------------------------
# Small helpers that draw our own HTML (so the look never depends on the theme)
# --------------------------------------------------------------------------
def esc(value) -> str:
    """Make text safe to place inside our own HTML."""
    return html.escape(str(value))


def page_header(title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="page-title">{esc(title)}</div><div class="page-sub">{esc(subtitle)}</div>',
        unsafe_allow_html=True,
    )


def notice(kind: str, text: str) -> None:
    """A coloured message box. kind: info, warn, ok or err."""
    st.markdown(f'<div class="note note-{kind}">{esc(text)}</div>', unsafe_allow_html=True)


def hint(text: str) -> None:
    """Small grey helper text."""
    st.markdown(f'<div class="muted" style="margin:4px 0 10px 0;">{esc(text)}</div>', unsafe_allow_html=True)


def stat_card(label: str, value) -> str:
    return f'<div class="stat"><div class="stat-label">{esc(label)}</div><div class="stat-value">{esc(value)}</div></div>'


def progress_bar(fraction: float, text: str) -> None:
    percent = int(max(0.0, min(1.0, fraction)) * 100)
    st.markdown(
        f'<div class="pbar-text">{esc(text)}</div><div class="pbar"><div style="width:{percent}%"></div></div>',
        unsafe_allow_html=True,
    )


def show_table(table, index: bool = True) -> None:
    """Show a pandas table as a styled HTML table."""
    raw = table.to_html(classes="lingua-table", border=0, index=index)
    raw = "".join(line.strip() for line in raw.splitlines())
    st.markdown(f'<div class="tbl-wrap">{raw}</div>', unsafe_allow_html=True)


def show_score_bars(history) -> None:
    """Vertical bars: the score of each of the latest quizzes."""
    bars = []
    for _, row in history.tail(15).iterrows():
        percent = int(row["Score (%)"])
        bars.append(
            '<div class="vbar">'
            f'<div class="vbar-val">{percent}%</div>'
            f'<div class="vbar-fill" style="height:{max(4, int(percent * 1.4))}px;"></div>'
            f'<div class="vbar-lab">#{int(row["Quiz #"])}</div></div>'
        )
    st.markdown(f'<div class="vbars">{"".join(bars)}</div>', unsafe_allow_html=True)


def show_language_bars(averages) -> None:
    """Horizontal bars: average score for each language."""
    rows = []
    for lang, value in averages["Average score (%)"].items():
        percent = int(round(value))
        color = COURSE_STYLE.get(lang, ("#2D9CFF", ""))[0]
        rows.append(
            '<div class="hrow">'
            f'<div class="hname">{esc(lang)}</div>'
            f'<div class="htrack"><div class="hfill" style="width:{percent}%;background:{color};"></div></div>'
            f'<div class="hval">{percent}%</div></div>'
        )
    st.markdown(f'<div class="hbars">{"".join(rows)}</div>', unsafe_allow_html=True)


def init_state() -> None:
    """Create the values we keep between button clicks (session state)."""
    defaults = {
        "page": PAGES[0],
        "language": "Spanish",
        "level": "Beginner",
        "vocab": None,  # {"language", "level", "words"}
        "lesson": None,  # {"language", "level", "lesson"}
        "lesson_history": [],  # (language, level, title) of earlier lessons
        "quiz": None,  # {"language", "level", "questions"}
        "quiz_result": None,  # result dict from quiz.score_quiz()
        "quiz_id": 0,  # changes for every new quiz so the answers reset
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


# --------------------------------------------------------------------------
# Sidebar
# --------------------------------------------------------------------------
def render_sidebar() -> str:
    with st.sidebar:
        st.markdown(
            '<div class="brand">🧠 Lingua</div>'
            '<div class="brand-sub">Your AI language tutor</div>',
            unsafe_allow_html=True,
        )

        # Navigation: one button per page. The current page is highlighted.
        for page_name in PAGES:
            is_current = st.session_state["page"] == page_name
            if st.button(page_name, key=f"nav_{page_name}", type="primary" if is_current else "secondary"):
                st.session_state["page"] = page_name
                st.rerun()

        st.divider()
        st.selectbox("Language to learn", LANGUAGES, key="language")
        st.selectbox("Your level", LEVELS, key="level")

        stats = progress.get_stats()
        st.markdown(
            '<div class="goal"><div class="goal-title">Quiz goal</div>'
            f'<div class="goal-sub">{stats["total_quizzes"]} of {stats["goal"]} quizzes done</div>'
            f'<div class="bar"><div style="width:{int(stats["goal_fraction"] * 100)}%"></div></div></div>',
            unsafe_allow_html=True,
        )
        st.write("")
        if ai_engine.is_api_key_configured():
            notice("ok", "Groq API key found")
        else:
            notice("warn", "Groq API key missing. See the Home page.")
    return st.session_state["page"]


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
def page_home() -> None:
    language = st.session_state["language"]
    level = st.session_state["level"]
    stats = progress.get_stats()
    entries = progress.load_progress()

    st.markdown(
        '<div class="hello">Hello, <b>learner</b>, welcome back!</div>'
        '<div class="page-title">Your learning dashboard</div>',
        unsafe_allow_html=True,
    )

    if not ai_engine.is_api_key_configured():
        notice(
            "warn",
            "The AI features need a Groq API key. Open the .env file in your project folder, "
            "add GROQ_API_KEY=your_key_here, save it and restart the app. "
            "You can still use My Progress, and Pronunciation with text you type yourself.",
        )

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(stat_card("Language", language), unsafe_allow_html=True)
    c2.markdown(stat_card("Level", level), unsafe_allow_html=True)
    c3.markdown(stat_card("Quizzes completed", stats["total_quizzes"]), unsafe_allow_html=True)
    c4.markdown(stat_card("Average score", f"{stats['average_score']}%"), unsafe_allow_html=True)
    progress_bar(
        stats["goal_fraction"],
        f"Learning progress: {stats['total_quizzes']} of {stats['goal']} quizzes completed",
    )

    # ---- My Courses: one separate coloured card for each language ----
    st.markdown('<div class="section-title">My Courses</div>', unsafe_allow_html=True)
    columns = st.columns(3)
    for index, lang in enumerate(LANGUAGES):
        color, emoji = COURSE_STYLE[lang]
        scores = [e["percentage"] for e in entries if e["language"] == lang]
        average = round(sum(scores) / len(scores)) if scores else 0
        if scores:
            sub = f"{len(scores)} quiz" if len(scores) == 1 else f"{len(scores)} quizzes"
        else:
            sub = "No quizzes yet"
        selected = " selected" if lang == language else ""
        tag = '<div class="c-tag">Learning now</div>' if lang == language else ""
        columns[index % 3].markdown(
            f'<div class="course{selected}" style="background:{color};box-shadow:0 12px 22px -12px {color};">'
            f'{tag}<div class="c-name">{esc(lang)}</div>'
            f'<div class="c-sub">{esc(sub)}</div>'
            f'<div class="ring" style="background:conic-gradient(#FFFFFF {average}%, rgba(255,255,255,0.35) 0);">'
            f'<span style="background:{color};">{average}%</span></div>'
            f'<div class="c-emoji">{emoji}</div></div>',
            unsafe_allow_html=True,
        )
    hint("The ring shows your average quiz score for each language. Change the language in the sidebar.")

    # ---- Planning: what to do next ----
    st.markdown('<div class="section-title">Planning</div>', unsafe_allow_html=True)
    plans = [
        ("📚", "#E3F0FF", f"Vocabulary - {level} topic", "10 new words with examples (Learn Vocabulary)"),
        ("✏️", "#FFE9DA", f"Grammar - {level} topic", "A short lesson in simple language (AI Lessons)"),
        ("🎧", "#E4F3D6", f"Listening - {level} topic", "Hear words and sentences aloud (Pronunciation)"),
        ("📝", "#FFF1CC", f"Quiz - {level} topic", "5 questions with explanations (Practice Quiz)"),
    ]
    plan_columns = st.columns(2)
    for index, (icon, tint, title, sub) in enumerate(plans):
        plan_columns[index % 2].markdown(
            '<div class="plan">'
            f'<div class="plan-icon" style="background:{tint};">{icon}</div>'
            f'<div><div class="plan-title">{esc(title)}</div>'
            f'<div class="plan-sub">{esc(sub)}</div></div></div>',
            unsafe_allow_html=True,
        )

    # ---- Recent quizzes ----
    st.markdown('<div class="section-title">Recent quizzes</div>', unsafe_allow_html=True)
    recent = entries[-3:][::-1]
    if not recent:
        notice("info", "No quizzes yet. Take your first one on the Practice Quiz page.")
    for entry in recent:
        st.markdown(
            f"**{entry['language']}** ({entry['level']}): "
            f"{entry['score']}/{entry['total']} ({entry['percentage']}%) on {entry['date']}"
        )


def page_vocabulary() -> None:
    page_header("Learn Vocabulary", "Ten new words with meanings and example sentences.")
    language = st.session_state["language"]
    level = st.session_state["level"]

    if st.button(f"Generate 10 {language} words"):
        with st.spinner("Your AI tutor is choosing words..."):
            try:
                words = vocab_module.generate_vocabulary(language, level)
                st.session_state["vocab"] = {"language": language, "level": level, "words": words}
            except AIEngineError as exc:
                notice("err", str(exc))

    data = st.session_state["vocab"]
    if not data:
        notice("info", "Click the button above to generate your first word list.")
        return

    if (data["language"], data["level"]) != (language, level):
        notice(
            "info",
            f"These words are for {data['language']} ({data['level']}). "
            "Click the button to get words for your current selection.",
        )

    cards_tab, table_tab = st.tabs(["Cards", "Table"])
    with cards_tab:
        columns = st.columns(2)
        for index, word in enumerate(data["words"]):
            reading = f'<div class="reading">{esc(word["reading"])}</div>' if word["reading"] else ""
            card = (
                '<div class="card">'
                f'<div class="word-title">{esc(word["word"])}</div>'
                f"{reading}"
                f'<div class="meaning">{esc(word["meaning"])}</div>'
                f'<div class="example">{esc(word["example"])}</div>'
                f'<div class="muted">{esc(word["example_translation"])}</div>'
                "</div>"
            )
            columns[index % 2].markdown(card, unsafe_allow_html=True)
    with table_tab:
        show_table(vocab_module.vocabulary_to_dataframe(data["words"]))
    hint("Want to hear these words? Open the Pronunciation page.")


def page_lessons() -> None:
    page_header("AI Lessons", "Short lessons that explain grammar in simple language.")
    language = st.session_state["language"]
    level = st.session_state["level"]

    topic = st.text_input(
        "Topic (optional)", placeholder="For example: greetings, past tense, ordering food"
    )
    has_lesson = st.session_state["lesson"] is not None
    label = "Generate another lesson" if has_lesson else "Generate lesson"

    if st.button(label):
        earlier = [t for lang, lvl, t in st.session_state["lesson_history"] if (lang, lvl) == (language, level)]
        with st.spinner("Writing your lesson..."):
            try:
                lesson = ai_engine.generate_lesson(language, level, topic, earlier[-5:])
                st.session_state["lesson"] = {"language": language, "level": level, "lesson": lesson}
                st.session_state["lesson_history"].append((language, level, lesson["title"]))
            except AIEngineError as exc:
                notice("err", str(exc))

    data = st.session_state["lesson"]
    if not data:
        notice("info", "Click the button above to create your first lesson.")
        return

    lesson = data["lesson"]
    hint(f"Lesson for {data['language']} ({data['level']})")
    st.markdown(f"### {lesson['title']}")
    st.markdown(lesson["introduction"])

    st.markdown("#### Grammar and sentence structure")
    st.markdown(lesson["grammar_explanation"])

    st.markdown("#### Key points")
    for point in lesson["key_points"]:
        st.markdown(f"- {point}")

    st.markdown("#### Examples")
    for example in lesson["examples"]:
        st.markdown(
            '<div class="card">'
            f'<div class="example"><b>{esc(example["sentence"])}</b></div>'
            f'<div class="muted">{esc(example["translation"])}</div>'
            "</div>",
            unsafe_allow_html=True,
        )

    if lesson["practice_tip"]:
        notice("info", f"Practice tip: {lesson['practice_tip']}")


def show_quiz_result(result: dict) -> None:
    """Score, encouragement and a breakdown of every question."""
    st.markdown("### Your results")
    c1, c2 = st.columns(2)
    c1.markdown(stat_card("Score", f"{result['score']} / {result['total']}"), unsafe_allow_html=True)
    c2.markdown(stat_card("Percentage", f"{result['percentage']}%"), unsafe_allow_html=True)
    progress_bar(result["percentage"] / 100, "Your score")
    notice("ok", quiz_module.feedback_message(result["percentage"]))

    for number, item in enumerate(result["results"], start=1):
        css_class = "result-ok" if item["is_correct"] else "result-bad"
        verdict = "Correct" if item["is_correct"] else "Not quite"
        yours = item["selected"] if item["selected"] else "No answer"
        extra = ""
        if not item["is_correct"]:
            extra = f'<div>Correct answer: <b>{esc(item["correct_answer"])}</b></div>'
        st.markdown(
            f'<div class="{css_class}">'
            f'<div><b>Question {number}: {verdict}</b></div>'
            f'<div style="margin:6px 0;">{esc(item["question"])}</div>'
            f'<div>Your answer: <b>{esc(yours)}</b></div>'
            f"{extra}"
            f'<div class="muted" style="margin-top:6px;">{esc(item["explanation"])}</div>'
            "</div>",
            unsafe_allow_html=True,
        )


def page_quiz() -> None:
    page_header("Practice Quiz", "Five multiple-choice questions. Your score is saved automatically.")
    language = st.session_state["language"]
    level = st.session_state["level"]

    label = "Start a quiz" if st.session_state["quiz"] is None else "Generate a new quiz"
    if st.button(label):
        with st.spinner("Preparing your quiz..."):
            try:
                questions = quiz_module.generate_quiz(language, level)
                st.session_state["quiz"] = {"language": language, "level": level, "questions": questions}
                st.session_state["quiz_result"] = None
                st.session_state["quiz_id"] += 1
            except AIEngineError as exc:
                notice("err", str(exc))

    quiz_data = st.session_state["quiz"]
    if quiz_data is None:
        notice("info", "Click the button above to start a quiz for your selected language and level.")
        return

    hint(f"Quiz for {quiz_data['language']} ({quiz_data['level']})")

    if st.session_state["quiz_result"] is not None:
        show_quiz_result(st.session_state["quiz_result"])
        return

    quiz_id = st.session_state["quiz_id"]
    answers = []
    with st.form(f"quiz_form_{quiz_id}"):
        for number, question in enumerate(quiz_data["questions"], start=1):
            st.markdown(
                f'<div class="q-box"><b>Question {number}.</b> {esc(question["question"])}</div>',
                unsafe_allow_html=True,
            )
            choice = st.radio(
                f"Question {number}",
                question["options"],
                index=None,
                key=f"quiz_{quiz_id}_q{number}",
                label_visibility="collapsed",
            )
            answers.append(choice)
        submitted = st.form_submit_button("Submit answers")

    if submitted:
        if any(answer is None for answer in answers):
            notice("warn", "Please answer every question before you submit.")
            return
        result = quiz_module.score_quiz(quiz_data["questions"], answers)
        try:
            progress.save_quiz_result(
                quiz_data["language"], quiz_data["level"], result["score"], result["total"]
            )
        except (OSError, ValueError):
            notice("warn", "Your score could not be saved, but your results are shown below.")
        st.session_state["quiz_result"] = result
        st.rerun()


def page_pronunciation() -> None:
    page_header("Pronunciation", "Listen to words and sentences read aloud.")

    vocab = st.session_state["vocab"]
    lesson = st.session_state["lesson"]

    sources = []
    if vocab:
        sources += ["Vocabulary words", "Vocabulary example sentences"]
    if lesson:
        sources.append("Lesson examples")
    sources.append("Type my own text")

    if len(sources) == 1:
        notice("info", "Generate vocabulary or a lesson first to listen to it here, or type your own text below.")
    source = st.radio("What would you like to hear?", sources, horizontal=True)

    language = st.session_state["language"]
    items = []  # list of (text to speak, short note)
    if source == "Vocabulary words":
        language = vocab["language"]
        items = [(w["word"], w["meaning"]) for w in vocab["words"]]
    elif source == "Vocabulary example sentences":
        language = vocab["language"]
        items = [(w["example"], w["example_translation"]) for w in vocab["words"]]
    elif source == "Lesson examples":
        language = lesson["language"]
        items = [(e["sentence"], e["translation"]) for e in lesson["lesson"]["examples"]]

    if not pronunciation.is_supported(language):
        notice("warn", f"Audio is not available for {language} yet. Please choose another language.")
        return

    if source == "Type my own text":
        text = st.text_area(
            f"Text in {language}", placeholder=f"Type something in {language}...", max_chars=500
        )
        note = ""
    else:
        position = st.selectbox(
            f"Choose something to hear ({language})",
            range(len(items)),
            format_func=lambda i: items[i][0],
        )
        text, note = items[position]

    if text.strip():
        st.markdown(
            '<div class="card">'
            f'<div class="word-title">{esc(text)}</div>'
            f'<div class="muted">{esc(note)}</div>'
            "</div>",
            unsafe_allow_html=True,
        )

    slow = st.checkbox("Speak slowly")
    if st.button("Play pronunciation"):
        if not text.strip():
            notice("warn", "Please type some text first.")
            return
        with st.spinner("Creating audio..."):
            try:
                audio = pronunciation.get_audio_bytes(text.strip(), language, slow)
            except pronunciation.PronunciationError as exc:
                notice("err", str(exc))
                return
        st.audio(audio, format="audio/mp3")


def page_progress() -> None:
    page_header("My Progress", "Your quiz history and scores. They are saved on this computer.")
    stats = progress.get_stats()
    history = progress.get_history_dataframe()

    c1, c2, c3 = st.columns(3)
    c1.markdown(stat_card("Quizzes completed", stats["total_quizzes"]), unsafe_allow_html=True)
    c2.markdown(stat_card("Average score", f"{stats['average_score']}%"), unsafe_allow_html=True)
    c3.markdown(stat_card("Best score", f"{stats['best_score']}%"), unsafe_allow_html=True)
    progress_bar(
        stats["goal_fraction"],
        f"{stats['total_quizzes']} of {stats['goal']} quizzes completed (your goal)",
    )

    if history.empty:
        notice("info", "No quizzes yet. Take your first one on the Practice Quiz page.")
        return

    st.markdown("#### Score of your latest quizzes")
    show_score_bars(history)

    st.markdown("#### Average score by language")
    show_language_bars(progress.get_language_averages())

    st.markdown("#### Quiz history")
    show_table(history.iloc[::-1], index=False)

    with st.expander("Reset my progress"):
        st.write("This permanently deletes all saved quiz results on this computer.")
        confirmed = st.checkbox("Yes, I want to delete my history")
        if st.button("Delete history", disabled=not confirmed):
            progress.clear_progress()
            st.rerun()


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main() -> None:
    init_state()
    st.markdown(CSS, unsafe_allow_html=True)
    page = render_sidebar()

    if page == PAGES[0]:
        page_home()
    elif page == PAGES[1]:
        page_vocabulary()
    elif page == PAGES[2]:
        page_lessons()
    elif page == PAGES[3]:
        page_quiz()
    elif page == PAGES[4]:
        page_pronunciation()
    else:
        page_progress()


main()