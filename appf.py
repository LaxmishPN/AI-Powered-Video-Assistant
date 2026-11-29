import html
import streamlit as st
from dotenv import load_dotenv
from utils.audio_processor import process_input
from core.transcriber import transcribe_all
from core.summarizer import summarize, generate_title
from core.extractor import extract_action_items, extract_key_decisions, extract_questions
from core.rag_engine import build_rag_chain, ask_question

load_dotenv()

st.set_page_config(
    page_title="Meeting Assistant",
    page_icon="◐",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ─── Icons (inline SVG, no emoji) ───────────────────────────────────────────────
def icon(paths: str, size: int = 18) -> str:
    return (f'<svg class="ico" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
            f'aria-hidden="true">{paths}</svg>')

ICONS = {
    "mic":      '<path d="M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3z"/><path d="M19 11a7 7 0 0 1-14 0M12 18v3"/>',
    "doc":      '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>',
    "chat":     '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/>',
    "check":    '<circle cx="12" cy="12" r="9"/><path d="m8.5 12.5 2.5 2.5 4.5-5"/>',
    "flag":     '<path d="M5 21V4M5 4h11l-2 4 2 4H5"/>',
    "help":     '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.5M12 17h.01"/>',
    "link":     '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
}

# ─── Styles ─────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&family=Instrument+Sans:wght@400;500;600&display=swap');

:root {
    --paper:#F6F7FB; --card:#FFFFFF; --ink:#0E1116; --muted:#5B6270; --line:#E6E8EF;
    --accent:#3D3DF5; --accent-soft:#ECECFE; --teal:#14B8A6;
    --display:'Bricolage Grotesque','Helvetica Neue',Arial,sans-serif;
    --body:'Instrument Sans','Helvetica Neue',Arial,sans-serif;
    --ease:cubic-bezier(.2,.7,.2,1);
    --shadow:0 1px 2px rgba(14,17,22,.04), 0 12px 32px -14px rgba(14,17,22,.14);
}

/* Base: forced light, so it looks the same in any system theme */
:root, html, body { color-scheme: light; }
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { background: var(--paper) !important; color: var(--ink) !important; }
.stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp button, .stApp summary { font-family: var(--body); }
.stApp p, .stApp li, .stApp span, .stApp strong, .stApp summary { color: var(--ink); }
.stApp p, .stApp li { line-height: 1.65; }
.stApp h1, .stApp h2, .stApp h3 { font-family: var(--display); color: var(--ink); letter-spacing: -0.03em; }

/* Soft ambient glow */
.stApp::before {
    content:''; position: fixed; inset: 0; pointer-events: none; z-index: 0;
    background:
        radial-gradient(600px 380px at 85% -5%, rgba(61,61,245,.13), transparent 70%),
        radial-gradient(520px 340px at 5% 0%, rgba(20,184,166,.10), transparent 70%);
}

/* Layout + chrome */
.block-container, [data-testid="stMainBlockContainer"] { max-width: 820px !important; margin: 0 auto; padding: 5rem 2rem 8rem !important; position: relative; z-index: 1; }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"],
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer, header { display: none !important; }
[data-testid="InputInstructions"] { display: none; }

/* Hero */
.chip { display:inline-flex; align-items:center; gap:.5rem; padding:.35rem .8rem; border:1px solid var(--line); background:rgba(255,255,255,.7); backdrop-filter: blur(6px); border-radius:999px; font-size:.82rem; font-weight:500; color:var(--muted); margin-bottom:1.4rem; }
.chip .dot { width:7px; height:7px; border-radius:50%; background: var(--teal); box-shadow:0 0 0 3px rgba(20,184,166,.18); }
.hero { font-family:var(--display); font-weight:800; font-size:clamp(2.8rem,8vw,5rem); line-height:.98; letter-spacing:-.045em; margin:0 0 1.25rem; }
.hero em { font-style:normal; color:var(--accent); }
.lede { font-size:1.1rem; color:var(--muted) !important; max-width:33rem; margin:0 0 2.4rem; line-height:1.6; }

/* Input card (the form) */
[data-testid="stForm"] { background:var(--card); border:1px solid var(--line); border-radius:22px; padding:1.1rem; box-shadow:var(--shadow); }
.stTextInput input {
    background:#F9FAFC !important; border:1px solid var(--line) !important; border-radius:14px !important;
    height:3.4rem; padding:0 1.1rem !important; font-size:1rem !important; color:var(--ink) !important; box-shadow:none !important;
}
.stTextInput input::placeholder { color:#8A90A0 !important; }
.stTextInput input:focus { border-color:var(--accent) !important; box-shadow:0 0 0 4px var(--accent-soft) !important; background:#fff !important; }
.stTextInput > div, .stTextInput [data-baseweb="input"], .stTextInput [data-baseweb="base-input"] { border:none !important; background:transparent !important; }

/* Language: segmented pills (radio restyled) */
[data-testid="stRadio"] [role="radiogroup"] { display:inline-flex; gap:2px; background:#EEF0F5; padding:4px; border-radius:13px; flex-wrap:nowrap; }
[data-testid="stRadio"] label[data-baseweb="radio"] { margin:0 !important; padding:.55rem 1.15rem; border-radius:10px; cursor:pointer; transition:background .25s var(--ease), box-shadow .25s var(--ease); }
[data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child { display:none !important; }
[data-testid="stRadio"] label[data-baseweb="radio"] p { margin:0; font-size:.92rem; font-weight:500; color:var(--muted) !important; }
[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) { background:#fff; box-shadow:0 1px 3px rgba(14,17,22,.14); }
[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) p { color:var(--ink) !important; }

/* Buttons */
.stButton > button, [data-testid="stFormSubmitButton"] > button {
    height:3.1rem; min-height:3.1rem; border-radius:13px !important; font-weight:600 !important; font-size:.95rem !important;
    transition: transform .2s var(--ease), background .25s var(--ease), border-color .25s var(--ease), box-shadow .25s var(--ease);
}
.stButton > button p, [data-testid="stFormSubmitButton"] > button p { margin:0 !important; line-height:1.2 !important; }
button[kind="primary"], button[kind="primaryFormSubmit"], [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {
    background:var(--ink) !important; border:1px solid var(--ink) !important;
}
button[kind="primary"] *, button[kind="primaryFormSubmit"] *, [data-testid="stBaseButton-primary"] *, [data-testid="stBaseButton-primaryFormSubmit"] * { color:#fff !important; }
button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover, [data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover {
    background:var(--accent) !important; border-color:var(--accent) !important; transform:translateY(-1px); box-shadow:0 10px 24px -10px rgba(61,61,245,.6);
}
button[kind="secondary"], [data-testid="stBaseButton-secondary"] { background:var(--card) !important; border:1px solid var(--line) !important; }
button[kind="secondary"] *, [data-testid="stBaseButton-secondary"] * { color:var(--ink) !important; }
button[kind="secondary"]:hover, [data-testid="stBaseButton-secondary"]:hover { border-color:var(--ink) !important; transform:translateY(-1px); }
.stButton > button:active, [data-testid="stFormSubmitButton"] > button:active { transform:scale(.98); }
button:focus-visible { outline:3px solid var(--accent-soft) !important; outline-offset:2px; }
.st-key-suggest button { height:auto !important; min-height:3rem; padding:.65rem .9rem !important; text-align:left; font-weight:500 !important; font-size:.86rem !important; }

/* Feature trio */
.trio { display:grid; grid-template-columns:repeat(3,1fr); gap:1.25rem; margin-top:2.4rem; }
.trio div { color:var(--muted); font-size:.92rem; line-height:1.5; }
.trio .ico { display:block; color:var(--accent); margin-bottom:.55rem; }
.trio b { display:block; color:var(--ink); font-weight:600; margin-bottom:.15rem; }
@media (max-width:640px) { .trio { grid-template-columns:1fr; } }

/* Progress */
.progress { height:3px; background:var(--line); border-radius:3px; overflow:hidden; margin-top:2rem; }
.progress-bar { height:100%; background:linear-gradient(90deg,var(--accent),var(--teal)); border-radius:3px; transition:width .5s var(--ease); }
.progress-label { display:flex; align-items:center; gap:.6rem; margin-top:.9rem; font-size:.92rem; color:var(--muted) !important; }
.pulse { width:8px; height:8px; border-radius:50%; background:var(--accent); animation:pulse 1.2s ease-in-out infinite; }
@keyframes pulse { 0%,100% { opacity:1; transform:scale(1); } 50% { opacity:.35; transform:scale(.8); } }

/* Results */
.session-title { font-family:var(--display); font-weight:800; font-size:clamp(1.9rem,5vw,2.8rem); line-height:1.05; letter-spacing:-.04em; margin:0 0 .7rem; }
.source { display:inline-flex; align-items:center; gap:.45rem; max-width:100%; padding:.3rem .75rem; border:1px solid var(--line); background:rgba(255,255,255,.7); border-radius:999px; font-size:.82rem; color:var(--muted) !important; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.eyebrow { display:flex; align-items:center; gap:.55rem; font-family:var(--display); font-weight:600; font-size:1rem; letter-spacing:-.01em; margin:2.6rem 0 .9rem; }
.eyebrow .ico { color:var(--accent); }
.st-key-summary p { font-size:1.16rem; line-height:1.75; max-width:42rem; }

[data-testid="stVerticalBlockBorderWrapper"] { background:var(--card); border:1px solid var(--line) !important; border-radius:20px !important; box-shadow:var(--shadow); padding:.35rem .5rem; transition:transform .3s var(--ease), box-shadow .3s var(--ease), border-color .3s var(--ease); }
[data-testid="stHorizontalBlock"] [data-testid="stVerticalBlockBorderWrapper"]:hover { transform:translateY(-2px); border-color:#d5d8e3 !important; }
.card-head { display:flex; align-items:center; gap:.55rem; font-family:var(--display); font-weight:600; font-size:1rem; margin-bottom:.6rem; }
.card-head .ico { color:var(--accent); }
[data-testid="stVerticalBlockBorderWrapper"] li, [data-testid="stVerticalBlockBorderWrapper"] p { font-size:.93rem; }

[data-testid="stExpander"] details { background:var(--card); border:1px solid var(--line); border-radius:16px; box-shadow:var(--shadow); transition:border-color .25s var(--ease); }
[data-testid="stExpander"] details:hover { border-color:#c9ccd6; }
[data-testid="stExpander"] summary { padding:1rem 1.2rem; font-weight:500; }
[data-testid="stExpander"] [data-testid="stText"], [data-testid="stExpander"] pre { font-family:var(--body) !important; font-size:.92rem; line-height:1.85; color:var(--muted); white-space:pre-wrap; background:transparent; }

[data-testid="stChatMessage"] { background:transparent; padding:.9rem 0; border-top:1px solid var(--line); }
[data-testid="stChatMessage"]:first-of-type { border-top:none; }
[data-testid="stBottom"], [data-testid="stBottom"] > div { background:var(--paper) !important; }
[data-testid="stChatInput"] { background:var(--card); border:1px solid var(--line); border-radius:18px; box-shadow:var(--shadow); transition:border-color .25s var(--ease), box-shadow .25s var(--ease); }
[data-testid="stChatInput"]:focus-within { border-color:var(--accent); box-shadow:0 0 0 4px var(--accent-soft); }
[data-testid="stChatInput"] textarea { color:var(--ink) !important; background:transparent !important; }
.chat-hint { color:var(--muted) !important; font-size:.95rem; margin:.2rem 0 .8rem; }
[data-testid="stAlert"] { border-radius:14px; }

/* Motion: soft entrance */
@keyframes fadeUp { from { opacity:0; transform:translateY(14px); } to { opacity:1; transform:none; } }
.block-container [data-testid="stElementContainer"], .block-container [data-testid="stForm"] { animation:fadeUp .55s var(--ease) both; }
.block-container [data-testid="stElementContainer"]:nth-child(2) { animation-delay:.06s; }
.block-container [data-testid="stElementContainer"]:nth-child(3) { animation-delay:.12s; }
.block-container [data-testid="stElementContainer"]:nth-child(4) { animation-delay:.18s; }
[data-testid="stChatMessage"] { animation:fadeUp .4s var(--ease) both; }
@media (prefers-reduced-motion: reduce) { * { animation:none !important; transition:none !important; } }
</style>
""", unsafe_allow_html=True)

# ─── State ──────────────────────────────────────────────────────────────────────
STEPS = [
    "Processing audio",
    "Transcribing speech",
    "Naming the session",
    "Writing the summary",
    "Finding actions, decisions and questions",
    "Preparing the chat",
]
SUGGESTIONS = [
    "What were the main decisions?",
    "Who owns which action item?",
    "Summarise in three bullets",
]

for key, default in {"result": None, "chat_history": [], "pending_q": None}.items():
    if key not in st.session_state:
        st.session_state[key] = default


def render_progress(placeholder, index: int):
    pct = int(index / len(STEPS) * 100)
    placeholder.markdown(
        f'<div class="progress"><div class="progress-bar" style="width:{pct}%"></div></div>'
        f'<div class="progress-label"><span class="pulse"></span>Step {index + 1} of {len(STEPS)} · {STEPS[index]}…</div>',
        unsafe_allow_html=True,
    )


def reset():
    st.session_state.result = None
    st.session_state.chat_history = []
    st.session_state.pending_q = None


def queue_question(q: str):
    st.session_state.pending_q = q


def card(icon_key: str, title: str, body: str):
    with st.container(border=True):
        st.markdown(f'<div class="card-head">{icon(ICONS[icon_key])}{title}</div>', unsafe_allow_html=True)
        st.markdown(body or "_Nothing identified._")


# ─── Landing ────────────────────────────────────────────────────────────────────
if not st.session_state.result:
    st.markdown('<span class="chip"><span class="dot"></span>AI meeting assistant</span>', unsafe_allow_html=True)
    st.markdown('<h1 class="hero">Your videos, meetings,<br><em>answered.</em></h1>', unsafe_allow_html=True)
    st.markdown('<p class="lede">Paste a YouTube link or a file path. Get a summary, the to-dos, and a chat that knows what was said.</p>', unsafe_allow_html=True)

    with st.form("analyse", border=False):
        source = st.text_input("Source", placeholder="Paste a YouTube link or a file path", label_visibility="collapsed")
        left, right = st.columns([1, 1], gap="small", vertical_alignment="center")
        with left:
            language = st.radio("Language", ["English", "Hinglish"], horizontal=True, label_visibility="collapsed")
        with right:
            run_btn = st.form_submit_button("Analyse  →", type="primary", use_container_width=True)

    progress_ph = st.empty()

    if not run_btn:
        st.markdown(
            '<div class="trio">'
            f'<div>{icon(ICONS["mic"], 22)}<b>Transcribe</b>Speech to text, in English or Hinglish.</div>'
            f'<div>{icon(ICONS["doc"], 22)}<b>Summarise</b>Key points, actions, decisions, open questions.</div>'
            f'<div>{icon(ICONS["chat"], 22)}<b>Ask</b>Chat with the meeting and get grounded answers.</div>'
            '</div>',
            unsafe_allow_html=True,
        )

    if run_btn:
        if not source.strip():
            st.error("Add a YouTube link or a file path to get started.")
        else:
            try:
                render_progress(progress_ph, 0)
                chunks = process_input(source.strip())

                render_progress(progress_ph, 1)
                transcript = transcribe_all(chunks, language.lower())

                render_progress(progress_ph, 2)
                title = generate_title(transcript)

                render_progress(progress_ph, 3)
                summary = summarize(transcript)

                render_progress(progress_ph, 4)
                action_items = extract_action_items(transcript)
                decisions    = extract_key_decisions(transcript)
                questions    = extract_questions(transcript)

                render_progress(progress_ph, 5)
                rag_chain = build_rag_chain(transcript)

                st.session_state.result = {
                    "source": source.strip(),
                    "title": title,
                    "transcript": transcript,
                    "summary": summary,
                    "action_items": action_items,
                    "key_decisions": decisions,
                    "open_questions": questions,
                    "rag_chain": rag_chain,
                }
                st.session_state.chat_history = []
                st.rerun()

            except Exception as e:
                progress_ph.empty()
                st.error(f"Something went wrong: {e}. Check the link or file path and try again.")

# ─── Results ────────────────────────────────────────────────────────────────────
else:
    r = st.session_state.result

    head, action = st.columns([4, 1.3], vertical_alignment="top")
    with head:
        st.markdown(f'<h1 class="session-title">{html.escape(r["title"])}</h1>', unsafe_allow_html=True)
        st.markdown(f'<span class="source">{icon(ICONS["link"], 14)}{html.escape(r["source"])}</span>', unsafe_allow_html=True)
    with action:
        st.button("New analysis", on_click=reset, use_container_width=True)

    st.markdown(f'<div class="eyebrow">{icon(ICONS["doc"])}Summary</div>', unsafe_allow_html=True)
    with st.container(key="summary"):
        st.markdown(r["summary"])

    st.markdown('<div class="eyebrow">Takeaways</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        card("check", "Action items", r["action_items"])
    with c2:
        card("flag", "Key decisions", r["key_decisions"])
    with c3:
        card("help", "Open questions", r["open_questions"])

    st.markdown('<div class="eyebrow">Transcript</div>', unsafe_allow_html=True)
    with st.expander("Read the full transcript"):
        st.text(r["transcript"])

    st.markdown(f'<div class="eyebrow">{icon(ICONS["chat"])}Ask this meeting</div>', unsafe_allow_html=True)

    prompt = st.chat_input("Ask anything about the meeting")
    question = prompt or st.session_state.pending_q
    st.session_state.pending_q = None

    with st.container(border=True):
        if question and question.strip():
            st.session_state.chat_history.append({"role": "user", "content": question.strip()})
            with st.spinner("Thinking…"):
                answer = ask_question(r["rag_chain"], question.strip())
            st.session_state.chat_history.append({"role": "assistant", "content": answer})

        if st.session_state.chat_history:
            for msg in st.session_state.chat_history:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])
            st.button("Clear chat", key="clear", on_click=lambda: st.session_state.update(chat_history=[]))
        else:
            st.markdown('<p class="chat-hint">Try one of these, or type your own below.</p>', unsafe_allow_html=True)
            with st.container(key="suggest"):
                cols = st.columns(len(SUGGESTIONS), gap="small")
                for i, (col, q) in enumerate(zip(cols, SUGGESTIONS)):
                    with col:
                        st.button(q, key=f"sg{i}", on_click=queue_question, args=(q,), use_container_width=True)