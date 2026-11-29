import html
import os
import re
import time
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv
from utils.audio_processor import process_input
from core.transcriber import transcribe_all
from core.summarizer import summarize, generate_title
from core.extractor import extract_action_items, extract_key_decisions, extract_questions
from core.rag_engine import build_rag_chain, ask_question

load_dotenv()

st.set_page_config(page_title="AI Video Assistant", page_icon="◐", layout="wide", initial_sidebar_state="collapsed")

# ─── Icons (inline SVG) ─────────────────────────────────────────────────────────
def icon(paths: str, size: int = 18) -> str:
    return (f'<svg class="ico" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths}</svg>')

ICONS = {
    "mic":   '<path d="M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3z"/><path d="M19 11a7 7 0 0 1-14 0M12 18v3"/>',
    "doc":   '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>',
    "chat":  '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="m8.5 12.5 2.5 2.5 4.5-5"/>',
    "flag":  '<path d="M5 21V4M5 4h11l-2 4 2 4H5"/>',
    "help":  '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.5M12 17h.01"/>',
    "link":  '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
    "spark": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/>',
    "arrow": '<path d="M7 17 17 7M8 7h9v9"/>',
}

# ─── Styles ─────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Gabarito:wght@600;800;900&family=DM+Sans:wght@400;500;600&display=swap');

:root {
    --paper:#F3F2EC; --card:#FFFFFF; --ink:#0B0B0B; --muted:#5E5E57; --line:rgba(11,11,11,.12);
    --green:#1E8A4A; --green-b:#2FA45B; --yellow:#FFF08A; --blue:#1F5FFF; --sel:#1A73E8;
    --display:'Gabarito','Helvetica Neue',Arial,sans-serif;
    --body:'DM Sans','Helvetica Neue',Arial,sans-serif;
    --ease:cubic-bezier(.2,.7,.2,1);
    --noise:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .09 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>");
}

/* Base: forced light paper, identical in any system theme */
:root, html, body { color-scheme:light; }
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { background-color:var(--paper) !important; color:var(--ink) !important; }
.stApp { background-image:var(--noise) !important; }
.stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp button, .stApp summary { font-family:var(--body); }
.stApp p, .stApp li, .stApp span, .stApp strong, .stApp summary { color:var(--ink); }
.stApp p, .stApp li { line-height:1.65; }
.stApp h1, .stApp h2, .stApp h3 { font-family:var(--display); color:var(--ink); }
.stApp a { color:var(--sel); }
::selection { background:#BFD7FF; }

.block-container, [data-testid="stMainBlockContainer"] { max-width:min(1400px,94vw) !important; margin:0 auto; padding:2rem 2.5rem 8rem !important; }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"],
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer, header { display:none !important; }
[data-testid="InputInstructions"] { display:none; }

/* Top bar */
.topbar { display:flex; justify-content:space-between; align-items:center; margin-bottom:3.2rem; }
.logo { font-family:var(--display); font-weight:900; font-size:1.25rem; letter-spacing:-.02em; }
.outline-pill { display:inline-flex; align-items:center; gap:.45rem; padding:.45rem 1rem; border:1.5px solid var(--ink); border-radius:999px; font-size:.88rem; font-weight:500; background:transparent; }

/* Hero */
.hero-wrap { text-align:center; }
.hero { font-family:var(--display); font-weight:800; font-size:clamp(2.5rem,8.4vw,5.6rem); line-height:1.1; letter-spacing:-.035em; margin:1.6rem 0 0; }
.hero .line { display:block; white-space:nowrap; }
.w { position:relative; display:inline-block; }
.caret { position:absolute; left:-.03em; top:.14em; bottom:.1em; width:3px; background:var(--c); }
.flag { position:absolute; left:-.03em; bottom:calc(100% - .14em); font:600 13px/1 var(--body); letter-spacing:0; padding:.38rem .6rem; background:var(--c); color:#fff !important; border-radius:3px 7px 7px 0; white-space:nowrap; }
.pill { display:inline-block; width:1.95em; height:.9em; border-radius:999px; overflow:hidden; vertical-align:-.07em; margin:0 .1em; }
.pill svg { display:block; width:100%; height:100%; }
.sticker { display:inline-flex; vertical-align:-.12em; margin:0 .12em; }
.sticker .yel, .sticker .blu { width:.95em; height:.95em; border-radius:50%; display:grid; place-items:center; }
.sticker .yel { background:var(--yellow); font-size:1em; line-height:1; font-weight:800; z-index:1; }
.sticker .yel b { font-size:.7em; color:var(--ink); font-weight:800; }
.sticker .blu { background:var(--blue); margin-left:-.26em; }
.sticker .blu .ico { color:#fff; width:.42em; height:.42em; }
.sel { position:relative; display:inline-block; padding:.0em .2em; border:2px solid var(--sel); transform:rotate(-1.3deg); margin-top:.08em; }
.sel .h { position:absolute; width:9px; height:9px; background:var(--sel); }
.sel .tl { left:-5px; top:-5px; } .sel .tr { right:-5px; top:-5px; } .sel .bl { left:-5px; bottom:-5px; } .sel .br { right:-5px; bottom:-5px; }
.sel .tm { left:calc(50% - 4px); top:-5px; } .sel .bm { left:calc(50% - 4px); bottom:-5px; }
.sel .rot { position:absolute; left:calc(50% - 4px); top:-26px; width:9px; height:9px; border-radius:50%; background:var(--sel); }
.sel .rot::after { content:''; position:absolute; left:4px; top:9px; height:12px; border-left:2px dashed var(--sel); }
.sel .tip { position:absolute; left:100%; top:100%; margin:-4px 0 0 -8px; display:flex; align-items:flex-start; gap:2px; z-index:2; }
.sel .tip svg { width:24px; height:24px; flex:none; }
.sel .tip span { margin-top:14px; font:600 14px/1 var(--body); letter-spacing:0; padding:.6rem 1rem; background:var(--ink); color:#fff; border-radius:999px; white-space:nowrap; }
.reacts { display:flex; justify-content:center; gap:.6rem; flex-wrap:wrap; margin:2.1rem 0 1.4rem; }
.reacts span { display:inline-flex; align-items:center; gap:.45rem; padding:.38rem .9rem; border:1px solid var(--line); background:#fff; border-radius:999px; font-size:.9rem; color:var(--muted) !important; }
.reacts .ico { color:var(--ink); }
.stApp .lede { font-size:1.08rem; color:var(--muted) !important; max-width:30rem; margin:0 auto 2rem; line-height:1.6; text-align:center; }

/* Input row */
[data-testid="stForm"] { max-width:640px; margin:0 auto; border:none; padding:0; background:transparent; }
.stTextInput input {
    background:#FBFAF6 !important; border:1.5px solid var(--ink) !important; border-radius:999px !important;
    height:3.3rem; padding:0 1.4rem !important; font-size:1rem !important; color:var(--ink) !important; box-shadow:none !important;
    transition:box-shadow .25s var(--ease), border-color .25s var(--ease);
}
.stTextInput input::placeholder { color:#8B8B83 !important; }
.stTextInput input:focus { border-color:var(--sel) !important; box-shadow:0 0 0 4px rgba(26,115,232,.18) !important; }
.stTextInput > div, .stTextInput [data-baseweb="input"], .stTextInput [data-baseweb="base-input"] { border:none !important; background:transparent !important; }

/* Language: pill switch */
[data-testid="stRadio"] { display:flex; justify-content:center; }
[data-testid="stRadio"] [role="radiogroup"] { display:inline-flex; gap:.35rem; flex-wrap:nowrap; }
[data-testid="stRadio"] label[data-baseweb="radio"] { margin:0 !important; padding:.5rem 1.15rem; border:1.5px solid var(--line); border-radius:999px; cursor:pointer; background:rgba(255,255,255,.6); transition:all .25s var(--ease); }
[data-testid="stRadio"] label[data-baseweb="radio"]:hover { border-color:var(--ink); }
[data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child { display:none !important; }
[data-testid="stRadio"] label[data-baseweb="radio"] p { margin:0; font-size:.9rem; font-weight:500; color:var(--muted) !important; }
[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) { background:var(--ink); border-color:var(--ink); }
[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) p { color:#fff !important; }

/* Buttons */
.stButton > button, [data-testid="stFormSubmitButton"] > button {
    height:3.3rem; min-height:3.3rem; border-radius:999px !important; font-weight:600 !important; font-size:.95rem !important;
    transition:transform .2s var(--ease), background .25s var(--ease), border-color .25s var(--ease), box-shadow .25s var(--ease);
}
.stButton > button p, [data-testid="stFormSubmitButton"] > button p { margin:0 !important; line-height:1.2 !important; }
button[kind="primary"], button[kind="primaryFormSubmit"], [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] { background:var(--ink) !important; border:1.5px solid var(--ink) !important; }
button[kind="primary"] *, button[kind="primaryFormSubmit"] *, [data-testid="stBaseButton-primary"] *, [data-testid="stBaseButton-primaryFormSubmit"] * { color:#fff !important; }
button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover, [data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover { background:var(--green) !important; border-color:var(--green) !important; transform:translateY(-2px); box-shadow:0 12px 24px -12px rgba(30,138,74,.7); }
button[kind="secondary"], [data-testid="stBaseButton-secondary"] { background:#fff !important; border:1.5px solid var(--ink) !important; }
button[kind="secondary"] *, [data-testid="stBaseButton-secondary"] * { color:var(--ink) !important; }
button[kind="secondary"]:hover, [data-testid="stBaseButton-secondary"]:hover { background:var(--yellow) !important; transform:translateY(-1px); }
.stButton > button:active, [data-testid="stFormSubmitButton"] > button:active { transform:scale(.97); }
button:focus-visible { outline:3px solid rgba(26,115,232,.45) !important; outline-offset:2px; }
.st-key-suggest button { height:auto !important; min-height:2.9rem; padding:.55rem 1rem !important; font-weight:500 !important; font-size:.86rem !important; }

/* Landing stage: playful decoration (sits in the right column) */
.stage { position:relative; height:580px; }
.zig { position:absolute; pointer-events:none; }
.zig svg { display:block; width:100%; }
.zig-l { left:-4%; bottom:70px; width:250px; transform:rotate(-9deg); }
.zig-r { right:-5%; top:40px; width:320px; transform:rotate(-11deg); }
.dcard { position:absolute; left:6%; top:150px; width:300px; background:var(--ink); border-radius:12px; padding:1rem 1.15rem 1.15rem; box-shadow:0 22px 44px -20px rgba(0,0,0,.55); transform:rotate(-1.5deg); transition:transform .35s var(--ease); }
.dcard:hover { transform:rotate(0) translateY(-4px); }
.dcard .t { font-family:var(--display); font-weight:900; font-size:.95rem; color:#fff !important; padding-bottom:.7rem; border-bottom:1px solid rgba(255,255,255,.14); margin-bottom:.7rem; }
.dcard .row { display:flex; gap:.7rem; align-items:flex-start; font-size:.9rem; line-height:1.35; margin-bottom:.85rem; }
.dcard .row:last-child { margin:0; }
.dcard .row .tx, .dcard .row .tx b { color:#fff !important; display:block; }
.dcard .row .tx b { font-weight:600; }
.dcard .row .tx em { display:block; font-style:normal; font-size:.8rem; margin-top:.1rem; color:#A9ADB6 !important; }
.dcard .row .ico { color:#4ADE80; flex:none; margin-top:1px; }
.dpill { position:absolute; right:4%; top:205px; background:var(--ink); color:#fff !important; padding:.65rem 1.15rem; border-radius:999px; font-weight:600; font-size:.9rem; animation:bob 4s ease-in-out infinite; }
.dcursor { position:absolute; right:calc(4% + 128px); top:176px; width:26px; animation:bob 4s ease-in-out infinite; }
@keyframes bob { 0%,100% { transform:translateY(0); } 50% { transform:translateY(-6px); } }
.stamp { position:absolute; right:10%; bottom:24px; width:112px; height:112px; }
.stamp svg { width:100%; height:100%; animation:spin 18s linear infinite; }
.stamp .mid { position:absolute; inset:0; display:grid; place-items:center; }
.stamp .mid .ico { width:30px; height:30px; }
@keyframes spin { to { transform:rotate(360deg); } }
@media (max-width:980px) {
    .zig, .stamp, .dcursor { display:none; }
    .stage { height:auto; margin-top:2rem; }
    .dcard, .dpill { position:static; display:block; width:auto; max-width:320px; margin:1rem 0 0; transform:none; animation:none; }
    .dpill { text-align:center; }
    .hero .line { white-space:normal; }
}

/* Live pipeline panel */
.pipe { background:#fff; border:1.5px solid var(--ink); border-radius:26px; padding:1.5rem 1.6rem 1.3rem; box-shadow:0 26px 50px -28px rgba(0,0,0,.35); animation:fadeUp .5s var(--ease) both; }
.pipe-head { display:flex; align-items:center; gap:1rem; margin-bottom:1rem; }
.eq { display:flex; align-items:center; gap:3px; height:36px; }
.eq i { width:5px; height:8px; border-radius:3px; background:var(--blue); animation:eq 1s ease-in-out infinite; }
@keyframes eq { 0%,100% { height:8px; } 50% { height:32px; } }
.pipe-head b { display:block; font-family:var(--display); font-weight:800; font-size:1.25rem; letter-spacing:-.02em; }
.pipe-head em { display:block; font-style:normal; font-size:.88rem; color:var(--muted) !important; }
.pbar { height:6px; background:rgba(11,11,11,.08); border-radius:6px; overflow:hidden; margin-bottom:1.1rem; }
.pbar div { height:100%; background:linear-gradient(90deg,var(--green-b),var(--blue)); border-radius:6px; transition:width .5s var(--ease); }
.steps { list-style:none; margin:0; padding:0; }
.steps li { position:relative; display:flex; align-items:flex-start; gap:.95rem; padding:.5rem 0; }
.steps li:not(:last-child)::before { content:''; position:absolute; left:15px; top:2.5rem; bottom:-.35rem; width:2px; background:rgba(11,11,11,.12); }
.steps li.done:not(:last-child)::before { background:var(--green-b); }
.steps .node { width:32px; height:32px; border-radius:50%; flex:none; display:grid; place-items:center; font-size:.8rem; font-weight:600; border:1.5px solid rgba(11,11,11,.2); background:#fff; color:var(--muted); }
.steps li.done .node { background:var(--green); border-color:var(--green); color:#fff; }
.steps li.active .node { border-color:var(--blue); box-shadow:0 0 0 4px rgba(31,95,255,.14); }
.steps li.active .node::after { content:''; width:14px; height:14px; border:2.5px solid var(--blue); border-top-color:transparent; border-radius:50%; animation:spin .8s linear infinite; }
.steps li.error .node { background:#D92D20; border-color:#D92D20; color:#fff; }
.steps .txt { flex:1; min-width:0; }
.steps .txt b { display:block; font-weight:600; font-size:.98rem; }
.steps li.todo .txt b { color:var(--muted); font-weight:500; }
.steps .txt em { display:block; font-style:normal; font-size:.84rem; color:var(--muted); margin-top:.1rem; }
.steps li.error .txt em { color:#B42318; }
.stApp .steps .time { margin-left:auto; font-size:.82rem; color:var(--muted) !important; font-variant-numeric:tabular-nums; padding-top:.3rem; }

/* Progress */
.progress { height:6px; background:rgba(11,11,11,.1); border-radius:6px; overflow:hidden; margin:2rem auto 0; max-width:640px; }
.progress-bar { height:100%; background:var(--green-b); border-radius:6px; transition:width .5s var(--ease); }
.progress-label { display:flex; align-items:center; justify-content:center; gap:.6rem; margin-top:.9rem; font-size:.92rem; color:var(--muted) !important; }
.pulse { width:8px; height:8px; border-radius:50%; background:var(--green-b); animation:pulse 1.1s ease-in-out infinite; }
@keyframes pulse { 0%,100% { opacity:1; transform:scale(1); } 50% { opacity:.3; transform:scale(.75); } }

/* Results */
.session-title { font-family:var(--display); font-weight:800; font-size:clamp(2rem,5.5vw,3.3rem); line-height:1.05; letter-spacing:-.035em; margin:0 0 .9rem; }
.source { display:inline-flex; align-items:center; gap:.45rem; max-width:100%; padding:.32rem .85rem; border:1px solid var(--line); background:#fff; border-radius:999px; font-size:.82rem; color:var(--muted) !important; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.eyebrow { display:flex; align-items:center; gap:.6rem; font-family:var(--display); font-weight:800; font-size:1.35rem; letter-spacing:-.02em; margin:2.8rem 0 1rem; }
.st-key-summary p { font-size:1.2rem; line-height:1.75; max-width:46rem; }

[data-testid="stVerticalBlockBorderWrapper"] { background:#fff; border:1px solid var(--line) !important; border-radius:24px !important; padding:.45rem .6rem; box-shadow:0 1px 2px rgba(0,0,0,.04), 0 14px 30px -18px rgba(0,0,0,.18); transition:transform .3s var(--ease), box-shadow .3s var(--ease), border-color .3s var(--ease); }
[data-testid="stHorizontalBlock"] [data-testid="stVerticalBlockBorderWrapper"]:hover { transform:translateY(-3px); border-color:var(--ink) !important; }
.card-head { display:flex; align-items:center; gap:.6rem; font-family:var(--display); font-weight:800; font-size:1.05rem; margin-bottom:.7rem; }
.card-head .chipc { width:30px; height:30px; border-radius:50%; display:grid; place-items:center; background:var(--bg); }
.card-head .chipc .ico { color:var(--fg); }
[data-testid="stVerticalBlockBorderWrapper"] li, [data-testid="stVerticalBlockBorderWrapper"] p { font-size:.93rem; }

[data-testid="stExpander"] details { background:#fff; border:1px solid var(--line); border-radius:20px; transition:border-color .25s var(--ease); }
[data-testid="stExpander"] details:hover { border-color:var(--ink); }
[data-testid="stExpander"] summary { padding:1rem 1.3rem; font-weight:500; }
[data-testid="stExpander"] [data-testid="stText"], [data-testid="stExpander"] pre { font-family:var(--body) !important; font-size:.92rem; line-height:1.85; color:var(--muted); white-space:pre-wrap; background:transparent; }

[data-testid="stBottom"], [data-testid="stBottom"] > div { background:var(--paper) !important; }
[data-testid="stChatInput"] { background:#fff !important; border:1.5px solid var(--ink) !important; border-radius:999px !important; transition:box-shadow .25s var(--ease), border-color .25s var(--ease); }
[data-testid="stChatInput"]:focus-within { border-color:var(--sel) !important; box-shadow:0 0 0 4px rgba(26,115,232,.18); }
[data-testid="stChatInput"] > div, [data-testid="stChatInput"] [data-baseweb="textarea"], [data-testid="stChatInput"] [data-baseweb="base-input"] { background:#fff !important; border:none !important; }
[data-testid="stChatInput"] textarea { background:transparent !important; color:var(--ink) !important; -webkit-text-fill-color:var(--ink) !important; caret-color:var(--ink); font-size:.95rem; }
[data-testid="stChatInput"] textarea::placeholder { color:#6F6F68 !important; -webkit-text-fill-color:#6F6F68 !important; opacity:1; }
[data-testid="stChatInputSubmitButton"] { background:var(--ink) !important; border-radius:50% !important; transition:background .25s var(--ease); }
[data-testid="stChatInputSubmitButton"]:hover { background:var(--green) !important; }
[data-testid="stChatInputSubmitButton"] svg { fill:#fff !important; color:#fff !important; }
[data-testid^="stChatMessageAvatar"] { background:var(--ink) !important; color:#fff !important; }
[data-testid="stChatMessageAvatarAssistant"] { background:var(--green) !important; }
[data-testid^="stChatMessageAvatar"] svg { fill:#fff !important; color:#fff !important; }
[data-testid="stHeaderActionElements"] { display:none !important; }

/* Summary + chat side by side */
.eyebrow.first { margin-top:.4rem; }
.st-key-summary p, .st-key-summary li { font-size:1.04rem; line-height:1.7; }
.st-key-summary li p { margin:0; }
.st-key-summary ul { padding-left:1.2rem; }
[data-testid="stColumn"]:has(.st-key-chatcol) { position:sticky; top:1rem; align-self:flex-start; }
.st-key-chatcard:hover { transform:none !important; }
.st-key-chatmsgs, .st-key-chatmsgs [data-testid="stVerticalBlockBorderWrapper"] { background:transparent !important; border:none !important; box-shadow:none !important; padding:0 !important; backdrop-filter:none; transform:none !important; }
.st-key-suggest button { width:100%; justify-content:flex-start; }
@media (max-width:760px) { [data-testid="stColumn"]:has(.st-key-chatcol) { position:static; } }
.stApp .chat-hint { color:var(--muted) !important; font-size:.95rem; margin:.2rem 0 .8rem; }
[data-testid="stAlert"] { border-radius:16px; }

/* Results page refinements */
.st-key-topact button { height:2.7rem !important; min-height:2.7rem !important; font-size:.88rem !important; }
.session-title { font-size:clamp(2.2rem,4.2vw,3.6rem); max-width:62rem; margin:1.8rem 0 .9rem; }
.meta { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; margin-bottom:.4rem; }
.stApp a.source { color:var(--muted) !important; text-decoration:none !important; transition:border-color .25s var(--ease), color .25s var(--ease); }
.stApp a.source:hover { border-color:var(--ink); color:var(--ink) !important; }
.source .ico { flex:none; }
.st-key-summary { background:#fff; border:1px solid var(--line); border-radius:24px; padding:1.3rem 1.7rem 1.5rem; box-shadow:0 1px 2px rgba(0,0,0,.04), 0 14px 30px -18px rgba(0,0,0,.18); }
.st-key-summary p, .st-key-summary li { max-width:68ch; }
.chat-sub { color:var(--muted) !important; font-size:.88rem; margin:-.5rem 0 .9rem; }

/* Chat: bubbles instead of avatars */
[data-testid^="stChatMessageAvatar"] { display:none !important; }
[data-testid="stChatMessage"] { background:transparent !important; padding:0 !important; margin:0 0 .8rem; width:fit-content; max-width:92%; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { margin-left:auto; }
[data-testid="stChatMessage"] [data-testid="stChatMessageContent"] { padding:.75rem 1.05rem; border-radius:18px 18px 18px 6px; background:var(--paper); border:1px solid var(--line); }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] { background:var(--ink); border-color:var(--ink); border-radius:18px 18px 6px 18px; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] * { color:#fff !important; }
[data-testid="stChatMessageContent"] p, [data-testid="stChatMessageContent"] li { font-size:.93rem; line-height:1.6; }
[data-testid="stChatMessageContent"] > div > div > :last-child { margin-bottom:0; }

/* Chat input: one clean pill (no dark arcs at the ends) */
[data-testid="stChatInput"], [data-testid="stChatInput"] div { background:#fff !important; border-radius:999px !important; }
[data-testid="stChatInput"] div { border:none !important; box-shadow:none !important; }
[data-testid="stChatInput"] { overflow:hidden; }

/* ── Summary: lime testimonial card, stacked + tilted ── */
.stApp:has(.rm) { background-image:var(--noise), linear-gradient(rgba(11,11,11,.04) 1px,transparent 1px), linear-gradient(90deg,rgba(11,11,11,.04) 1px,transparent 1px) !important; background-size:auto,40px 40px,40px 40px !important; }
.lime-pill, .cream-pill { display:inline-block; padding:.3rem 1.05rem; border:1.5px solid var(--ink); border-radius:999px; font-size:1.05rem; }
.lime-pill { background:#C9F76F; } .cream-pill { background:#EFE8DA; }
.st-key-summary { position:relative; isolation:isolate; background:transparent !important; border:none !important; box-shadow:none !important; padding:1.5rem 1.8rem 1.8rem; margin:.7rem .6rem 1.4rem; }
.st-key-summary::before { content:''; position:absolute; inset:0; background:#C9F76F; border:1.5px solid var(--ink); border-radius:26px; transform:rotate(-.7deg); z-index:-1; }
.st-key-summary::after { content:''; position:absolute; inset:12px -9px -14px 10px; background:#fff; border:1.5px solid var(--ink); border-radius:26px; transform:rotate(1.5deg); z-index:-2; }
.st-key-summary p, .st-key-summary li, .st-key-summary strong { color:var(--ink); }
.sum-head { display:flex; align-items:center; gap:.9rem; margin-bottom:1.1rem; }
.sum-head .avatar { width:50px; height:50px; border-radius:50%; background:#F26B2A; display:grid; place-items:center; flex:none; }
.sum-head .avatar .ico { color:#fff; }
.sum-head .who { flex:1; min-width:0; }
.sum-head .who b { display:block; font-family:var(--display); font-weight:800; font-size:1.2rem; line-height:1.1; letter-spacing:-.02em; }
.sum-head .who em { display:block; font-style:normal; font-size:.88rem; color:rgba(11,11,11,.7) !important; margin-top:.15rem; }
.stApp .sum-head .ai-pill { display:inline-flex; align-items:center; gap:.4rem; padding:.45rem .9rem; border-radius:999px; background:var(--ink); color:#fff !important; font-size:.84rem; font-weight:600; white-space:nowrap; }
.sum-head .ai-pill .ico { color:#C9F76F; }
.spark { position:absolute; pointer-events:none; animation:twinkle 3.2s ease-in-out infinite; }
.spark.s1 { width:34px; height:34px; left:-16px; top:-16px; }
.spark.s2 { width:44px; height:44px; right:-16px; bottom:22px; animation-delay:1.1s; }
@keyframes twinkle { 0%,100% { transform:scale(1) rotate(0); } 50% { transform:scale(1.18) rotate(10deg); } }

/* ── Chat: blue / cream bubbles on a grainy night card ── */
.st-key-chatcol { --grain:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='140' height='140'><filter id='g'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .5 -.12'/></filter><rect width='100%' height='100%' filter='url(%23g)'/></svg>"); }
.st-key-chatcard {
    position:relative; overflow:hidden; padding:1rem 1rem .9rem !important; border:1.5px solid var(--ink) !important; border-radius:28px !important;
    background: radial-gradient(60% 45% at 88% 0%, rgba(76,141,255,.42), transparent 70%), radial-gradient(55% 40% at 0% 100%, rgba(96,165,250,.28), transparent 70%), linear-gradient(165deg,#1B2440 0%,#10131C 55%,#241D19 100%) !important;
    box-shadow:0 26px 50px -26px rgba(20,30,70,.75) !important; backdrop-filter:none;
}
.st-key-chatcard::before { content:''; position:absolute; inset:0; background-image:var(--grain); opacity:.55; mix-blend-mode:overlay; pointer-events:none; z-index:0; }
.st-key-chatcard::after { content:''; position:absolute; right:-70px; top:-46px; width:250px; height:110px; border-radius:60px 60px 60px 12px; background:linear-gradient(180deg,#5B9BFF,#2563EB); opacity:.32; pointer-events:none; z-index:0; }
.st-key-chatcard > * { position:relative; z-index:1; }

/* bubbles */
[data-testid="stChatMessage"] [data-testid="stChatMessageContent"] { position:relative; background:#EFE8DA; border:none; border-radius:20px 20px 20px 6px; box-shadow:0 8px 18px -12px rgba(0,0,0,.6); }
[data-testid="stChatMessage"] [data-testid="stChatMessageContent"] * { color:#14161C !important; }
[data-testid="stChatMessage"] [data-testid="stChatMessageContent"]::after { content:''; position:absolute; left:-5px; bottom:0; width:14px; height:14px; background:#EFE8DA; clip-path:polygon(100% 0,0 100%,100% 100%); }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] { background:linear-gradient(160deg,#5B9BFF,#2563EB); border:none; border-radius:20px 20px 6px 20px; box-shadow:0 10px 22px -12px rgba(37,99,235,.9); }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] * { color:#fff !important; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"]::after { left:auto; right:-5px; background:#2563EB; clip-path:polygon(0 0,100% 100%,0 100%); }

/* typing indicator */
.typing { display:inline-flex; gap:6px; padding:.9rem 1.15rem; margin:0 0 .8rem; background:#EFE8DA; border-radius:20px 20px 20px 6px; position:relative; }
.typing i { width:8px; height:8px; border-radius:50%; background:#8C8578; animation:dots 1.2s ease-in-out infinite; }
.typing i:nth-child(2) { animation-delay:.15s; } .typing i:nth-child(3) { animation-delay:.3s; }
@keyframes dots { 0%,60%,100% { transform:translateY(0); opacity:.5; } 30% { transform:translateY(-5px); opacity:1; } }

/* chat controls on the dark card */
.st-key-chatcol .chat-hint { color:#B9C4DE !important; }
.st-key-chatcol .st-key-suggest button { background:#EFE8DA !important; border:none !important; }
.st-key-chatcol .st-key-suggest button * { color:#14161C !important; }
.st-key-chatcol .st-key-suggest button:hover { background:#4C8DFF !important; }
.st-key-chatcol .st-key-suggest button:hover * { color:#fff !important; }
.st-key-clear button { background:transparent !important; border:1px solid rgba(255,255,255,.3) !important; height:2.4rem !important; min-height:2.4rem !important; }
.st-key-clear button * { color:#fff !important; }
.st-key-clear button:hover { background:rgba(255,255,255,.12) !important; transform:none; }
.st-key-chatcol [data-testid="stChatInput"], .st-key-chatcol [data-testid="stChatInput"] div { background:#EFE8DA !important; }
.st-key-chatcol [data-testid="stChatInput"] { border:none !important; }
.st-key-chatcol [data-testid="stChatInput"]:focus-within { box-shadow:0 0 0 3px rgba(91,155,255,.55); }
.st-key-chatcol [data-testid="stChatInput"] textarea::placeholder { color:#6F6A5E !important; -webkit-text-fill-color:#6F6A5E !important; }
.st-key-chatcol [data-testid="stChatInputSubmitButton"] { background:#2563EB !important; }
.st-key-chatcol [data-testid="stChatInputSubmitButton"]:hover { background:#4C8DFF !important; }
.st-key-chatmsgs ::-webkit-scrollbar-thumb { background:rgba(255,255,255,.25); border-radius:4px; }

/* Takeaway cards (keyed, so styling works in every Streamlit version) */
[class*="st-key-tk-"] { background:#fff !important; border:1px solid var(--line) !important; border-radius:24px !important; padding:1.2rem 1.4rem !important; box-shadow:0 1px 2px rgba(0,0,0,.04), 0 14px 30px -18px rgba(0,0,0,.18); transition:transform .3s var(--ease), border-color .3s var(--ease); }
[class*="st-key-tk-"]:hover { transform:translateY(-3px); border-color:var(--ink) !important; }
[class*="st-key-tk-"] p, [class*="st-key-tk-"] li { font-size:.96rem; }

/* Landing: two-column layout for wide screens */
.topbar { margin-bottom:2rem; }
.hero-wrap { text-align:left; }
.hero { font-size:clamp(2.4rem,4.7vw,4.6rem); }
.reacts { justify-content:flex-start; margin:1.6rem 0 1.2rem; }
.stApp .lede { margin:0 0 1.8rem; text-align:left; max-width:32rem; }
[data-testid="stForm"] { max-width:none; margin:0; }

/* Text input: the border lives on the wrapper so there are no dark arcs at the ends */
[data-testid="stTextInputRootElement"] { background:#FBFAF6 !important; border:1.5px solid var(--ink) !important; border-radius:999px !important; overflow:hidden; transition:box-shadow .25s var(--ease), border-color .25s var(--ease); }
[data-testid="stTextInputRootElement"]:focus-within { border-color:var(--sel) !important; box-shadow:0 0 0 4px rgba(26,115,232,.18); }
[data-testid="stTextInputRootElement"] > div, [data-testid="stTextInputRootElement"] [data-baseweb] { background:transparent !important; border:none !important; border-radius:999px !important; }
.stTextInput input, .stTextInput input:focus { border:none !important; background:transparent !important; box-shadow:none !important; height:3.3rem; padding:0 1.4rem !important; }

/* Language switch */
[data-testid="stRadio"] { display:flex; justify-content:flex-start; margin-top:.3rem; }
[data-testid="stRadio"] [role="radiogroup"] { display:inline-flex !important; flex-direction:row !important; gap:.4rem; flex-wrap:nowrap; }
[data-testid="stRadio"] label { margin:0 !important; padding:.5rem 1.15rem !important; border:1.5px solid var(--line); border-radius:999px; cursor:pointer; background:rgba(255,255,255,.6); transition:all .25s var(--ease); }
[data-testid="stRadio"] label:hover { border-color:var(--ink); }
[data-testid="stRadio"] label > *:not(input):not(:has(p)) { display:none !important; }
[data-testid="stRadio"] label p { margin:0; font-size:.9rem; font-weight:500; color:var(--muted) !important; }
[data-testid="stRadio"] label:has(input:checked) { background:var(--ink); border-color:var(--ink); }
[data-testid="stRadio"] label:has(input:checked) p { color:#fff !important; }

/* Watch-while-you-wait player + live preview */
.watch-label { display:flex; align-items:center; gap:.55rem; font-family:var(--display); font-weight:800; font-size:1.05rem; letter-spacing:-.01em; margin:1.8rem 0 .7rem; }
.watch-label .live { width:9px; height:9px; border-radius:50%; background:#EF4444; animation:pulse 1.2s ease-in-out infinite; }
[data-testid="stVideo"] { border:1.5px solid var(--ink); border-radius:22px; overflow:hidden; background:#000; box-shadow:0 22px 44px -26px rgba(0,0,0,.5); }
[data-testid="stVideo"] iframe, [data-testid="stVideo"] video { display:block; width:100% !important; aspect-ratio:16/9; height:auto !important; border:none; }
.prev { background:#C9F76F; border:1.5px solid var(--ink); border-radius:24px; padding:1.2rem 1.4rem 1.3rem; margin-top:1.3rem; animation:fadeUp .5s var(--ease) both; }
.stApp .prev .tag { display:inline-flex; align-items:center; gap:.4rem; padding:.28rem .85rem; background:var(--ink); color:#fff !important; border-radius:999px; font-size:.8rem; font-weight:600; }
.prev .tag .ico { color:#C9F76F; }
.prev p { margin:.85rem 0 0; font-size:.96rem; line-height:1.65; color:var(--ink); -webkit-mask-image:linear-gradient(#000 62%,transparent); mask-image:linear-gradient(#000 62%,transparent); }

/* Motion */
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
SUGGESTIONS = ["What were the main decisions?", "Who owns which action item?", "Summarise in three bullets"]

for key, default in {"result": None, "chat_history": [], "pending_q": None}.items():
    if key not in st.session_state:
        st.session_state[key] = default


PIPE = [
    ("fetch",      "Fetch, download & convert", "Downloading the video and converting it to audio"),
    ("transcribe", "Transcribing speech",       "Turning the audio into text"),
    ("title",      "Naming the session",        "Reading the transcript for a title"),
    ("summary",    "Writing the summary",       "Condensing the key points"),
    ("extract",    "Extracting takeaways",      "Actions, decisions and open questions"),
    ("index",      "Indexing for chat",         "Building the search index"),
]


def pipeline_html(states: dict, t0: float) -> str:
    done = sum(1 for k, _, _ in PIPE if states[k]["state"] == "done")
    pct = int(done / len(PIPE) * 100)
    elapsed = time.perf_counter() - t0
    bars = ''.join(f'<i style="animation-delay:{i * 0.12:.2f}s"></i>' for i in range(7))
    items = []
    for i, (k, label, doing) in enumerate(PIPE):
        st_ = states[k]
        state = st_["state"]
        if state == "done":
            node = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>'
            detail, tm = plain(st_["detail"], 100), f'{st_["secs"]:.1f}s'
        elif state == "active":
            node, detail, tm = "", st_.get("live") or doing, ""
        elif state == "error":
            node, detail, tm = "!", st_["detail"], ""
        else:
            node, detail, tm = str(i + 1), "", ""
        items.append(
            f'<li class="{state}"><div class="node">{node}</div>'
            f'<div class="txt"><b>{label}</b><em>{html.escape(detail)}</em></div><span class="time">{tm}</span></li>'
        )
    return (
        '<div class="pipe"><div class="pipe-head"><div class="eq">' + bars + '</div>'
        f'<div><b>Working on it</b><em>Step {min(done + 1, len(PIPE))} of {len(PIPE)} · {elapsed:.0f}s elapsed</em></div></div>'
        f'<div class="pbar"><div style="width:{pct}%"></div></div><ol class="steps">' + ''.join(items) + '</ol></div>'
    )


def plain(text: str, n: int = 420) -> str:
    t = re.sub(r"[#*_`>]+", " ", text or "")
    t = re.sub(r"\s+", " ", t).strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


_BAD_TITLE = ("not sure", "could you provide", "please provide", "i can't", "i cannot", "as an ai", "clarify")


def clean_title(title: str, summary: str) -> str:
    """Guard against the model answering with an apology instead of a title."""
    t = re.sub(r'^[#*\s"\']+|[*\s"\']+$', "", (title or "").strip())
    if t and len(t) <= 90 and not any(b in t.lower() for b in _BAD_TITLE):
        return t
    first = plain((summary or "").split("\n")[0], 70)
    return first if first and len(first) <= 70 else "Untitled session"


def show_player(src: str):
    """Embed the source so people can watch while the pipeline runs."""
    src = src.strip().strip("\"'")
    try:
        if src.lower().startswith("http"):
            st.video(src)
        elif os.path.isfile(src):
            ext = os.path.splitext(src)[1].lower()
            if ext in (".mp3", ".wav", ".m4a", ".flac", ".ogg", ".aac"):
                st.audio(src)
            else:
                st.video(src)
        else:
            st.markdown('<p class="chat-sub">No preview available for this source.</p>', unsafe_allow_html=True)
    except Exception:
        st.markdown('<p class="chat-sub">No preview available for this source.</p>', unsafe_allow_html=True)


def preview_html(tag: str, text: str) -> str:
    return f'<div class="prev"><span class="tag">{icon(ICONS["spark"], 14)}{tag}</span><p>{html.escape(text)}</p></div>'


def sparkle(cls: str) -> str:
    return (f'<svg class="spark {cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 1c1 7 4 10 11 11-7 1-10 4-11 11-1-7-4-10-11-11 7-1 10-4 11-11z" '
            f'fill="#F9A826" stroke="#0B0B0B" stroke-width=".8" stroke-linejoin="round"/></svg>')


def summary_head(r: dict) -> str:
    mins = max(1, round(len(r["summary"].split()) / 200))
    return (f'{sparkle("s1")}{sparkle("s2")}'
            f'<div class="sum-head"><span class="avatar">{icon(ICONS["spark"], 24)}</span>'
            f'<div class="who"><b>Summary</b><em>{mins} min read</em></div>'
            f'<span class="ai-pill">{icon(ICONS["spark"], 14)}AI generated</span></div>')


TYPING = '<div class="typing" aria-label="Assistant is typing"><i></i><i></i><i></i></div>'


def notes_md(r: dict) -> str:
    parts = [
        f"# {r['title']}", f"Source: {r['source']}",
        "## Summary", r["summary"],
        "## Action items", r["action_items"] or "None identified.",
        "## Key decisions", r["key_decisions"] or "None identified.",
        "## Open questions", r["open_questions"] or "None identified.",
    ]
    return "\n\n".join(parts)


def reset():
    st.session_state.result = None
    st.session_state.chat_history = []
    st.session_state.pending_q = None


def queue_question(q: str):
    st.session_state.pending_q = q


def card(icon_key: str, title: str, body: str, bg: str, fg: str, key: str):
    with st.container(border=True, key=f"tk-{key}"):
        st.markdown(
            f'<div class="card-head"><span class="chipc" style="--bg:{bg};--fg:{fg}">{icon(ICONS[icon_key], 16)}</span>{title}</div>',
            unsafe_allow_html=True,
        )
        st.markdown(body or "_Nothing identified._")


# ─── Landing building blocks ────────────────────────────────────────────────────
def play_pill() -> str:
    return ('<span class="pill"><svg viewBox="0 0 120 52" preserveAspectRatio="xMidYMid slice"><defs>'
            '<linearGradient id="gpl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0F3D2E"/>'
            '<stop offset=".55" stop-color="#1E8A4A"/><stop offset="1" stop-color="#F6D365"/></linearGradient></defs>'
            '<rect width="120" height="52" fill="url(#gpl)"/><circle cx="60" cy="26" r="16" fill="#fff"/>'
            '<path d="M55 18v16l14-8z" fill="#0B0B0B"/></svg></span>')


def wave_pill() -> str:
    heights = [10, 22, 34, 18, 40, 26, 14, 30, 12]
    bars = ''.join(f'<rect x="{14 + i * 11}" y="{(52 - h) / 2}" width="6" height="{h}" rx="3" fill="#fff"/>' for i, h in enumerate(heights))
    return f'<span class="pill"><svg viewBox="0 0 120 52" preserveAspectRatio="xMidYMid slice"><rect width="120" height="52" fill="#1F5FFF"/>{bars}</svg></span>'


def flag(label: str, color: str) -> str:
    return f'<i class="caret" style="--c:{color}"></i><span class="flag" style="--c:{color}">{label}</span>'


def selection(text: str) -> str:
    handles = ''.join(f'<i class="h {c}"></i>' for c in ("tl", "tr", "bl", "br", "tm", "bm"))
    cursor = '<svg viewBox="0 0 24 24"><path d="M4 3l16 7-7 2.5L10 20z" fill="#0B0B0B" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/></svg>'
    return f'<span class="sel">{text}{handles}<i class="rot"></i><span class="tip">{cursor}<span>Ask anything</span></span></span>'


def hero_html() -> str:
    sticker = f'<span class="sticker"><span class="yel"><b>&amp;</b></span><span class="blu">{icon(ICONS["mic"])}</span></span>'
    return (
        '<div class="hero-wrap"><h1 class="hero">'
        f'<span class="line"><span class="w">Your{flag("Summary", "#1E8A4A")}</span> {play_pill()} <span class="w">videos{flag("Transcript", "#1F5FFF")}</span></span>'
        f'<span class="line">{sticker} meetings,{wave_pill()}</span>'
        f'<span class="line">{selection("answered.")}</span>'
        '</h1></div>'
    )


def reacts_html() -> str:
    items = [("check", "Action items"), ("flag", "Key decisions"), ("help", "Open questions")]
    return '<div class="reacts">' + ''.join(f'<span>{icon(ICONS[k], 16)}{t}</span>' for k, t in items) + '</div>'


def stage_html() -> str:
    zig = ('<svg viewBox="0 0 300 90"><polyline points="8,80 60,14 110,70 160,10 210,66 262,12 292,40" fill="none" '
           'stroke="#2FA45B" stroke-width="22" stroke-miterlimit="10"/></svg>')
    cursor = '<svg viewBox="0 0 24 24"><path d="M4 3l16 7-7 2.5L10 20z" fill="#0B0B0B"/></svg>'
    ring = ('<svg viewBox="0 0 120 120"><defs><path id="ringpath" d="M60,60 m-44,0 a44,44 0 1,1 88,0 a44,44 0 1,1 -88,0"/></defs>'
            '<circle cx="60" cy="60" r="58" fill="#fff" stroke="#0B0B0B" stroke-width="2"/>'
            '<text font-size="10.5" font-weight="600" letter-spacing="2.2" fill="#0B0B0B" font-family="DM Sans, sans-serif">'
            '<textPath href="#ringpath">TRANSCRIBE • SUMMARISE • ASK • </textPath></text></svg>')
    points = [
        ("Paste a link or file path", "A YouTube URL, or a video or audio file on your machine."),
        ("Pick your language", "English or Hinglish, so the transcript comes out right."),
        ("Read it, then ask", "Get the summary and to-dos, then chat with the transcript."),
    ]
    rows = ''.join(
        f'<div class="row">{icon(ICONS["arrow"], 16)}<span class="tx"><b>{t}</b><em>{d}</em></span></div>'
        for t, d in points
    )
    return (
        '<div class="stage">'
        f'<div class="zig zig-l">{zig}</div><div class="zig zig-r">{zig}</div>'
        f'<div class="dcard"><div class="t">How it works</div>{rows}</div>'
        f'<div class="dcursor">{cursor}</div><div class="dpill">Chat with it</div>'
        f'<div class="stamp">{ring}<div class="mid">{icon(ICONS["arrow"], 30)}</div></div>'
        '</div>'
    )


# ─── Landing ────────────────────────────────────────────────────────────────────
if not st.session_state.result:
    st.markdown('<div class="topbar"><span class="logo">AI Video Assistant</span><span class="outline-pill">English · Hinglish</span></div>', unsafe_allow_html=True)

    left, right = st.columns([1.12, 1], gap="large", vertical_alignment="center")

    with left:
        st.markdown(hero_html(), unsafe_allow_html=True)
        st.markdown(reacts_html(), unsafe_allow_html=True)
        st.markdown('<p class="lede">Paste a YouTube link or a file path. Get a summary, the to-dos, and a chat that knows what was said.</p>', unsafe_allow_html=True)

        with st.form("analyse", border=False):
            row_l, row_r = st.columns([4.2, 1.6], gap="small", vertical_alignment="center")
            with row_l:
                source = st.text_input("Source", placeholder="Paste a YouTube link or a file path", label_visibility="collapsed")
            with row_r:
                run_btn = st.form_submit_button("Analyse", type="primary", use_container_width=True)
            language = st.radio("Language", ["English", "Hinglish"], horizontal=True, label_visibility="collapsed")
        msg_ph = st.empty()
        video_ph = st.empty()

    go = bool(run_btn and source.strip())
    with right:
        stage_ph = st.empty()
        prev_ph = st.empty()
        if not go:
            stage_ph.markdown(stage_html(), unsafe_allow_html=True)

    if run_btn and not source.strip():
        msg_ph.error("Add a YouTube link or a file path to get started.")

    if go:
        states = {k: {"state": "todo", "detail": "", "secs": None} for k, _, _ in PIPE}
        t0 = time.perf_counter()

        def paint():
            stage_ph.markdown(pipeline_html(states, t0), unsafe_allow_html=True)

        def begin(k):
            states[k]["state"] = "active"
            paint()
            return time.perf_counter()

        def finish(k, t, detail=""):
            states[k].update(state="done", detail=detail, secs=time.perf_counter() - t)
            paint()

        current = None
        try:
            with video_ph.container():
                st.markdown('<div class="watch-label"><span class="live"></span>Watch while you wait</div>', unsafe_allow_html=True)
                show_player(source.strip())
            paint()
            current = "fetch"
            t = begin("fetch")
            chunks = process_input(source.strip())
            n = len(chunks) if hasattr(chunks, "__len__") else 0
            finish("fetch", t, f"{n} audio chunk{'s' if n != 1 else ''} ready" if n else "Audio ready")

            current = "transcribe"
            t = begin("transcribe")
            transcript = transcribe_all(chunks, language.lower())
            finish("transcribe", t, f"{len(transcript.split()):,} words transcribed")
            prev_ph.markdown(preview_html("Live transcript", plain(transcript, 420)), unsafe_allow_html=True)

            current = "title"
            t = begin("title")
            title = generate_title(transcript)
            finish("title", t, title)

            current = "summary"
            t = begin("summary")
            summary = summarize(transcript)
            finish("summary", t, f"{len(summary.split()):,} words")
            title = clean_title(title, summary)
            prev_ph.markdown(preview_html("Summary preview", plain(summary, 420)), unsafe_allow_html=True)

            current = "extract"
            t = begin("extract")
            states["extract"]["live"] = "Finding action items…"; paint()
            action_items = extract_action_items(transcript)
            states["extract"]["live"] = "Finding key decisions…"; paint()
            decisions = extract_key_decisions(transcript)
            states["extract"]["live"] = "Finding open questions…"; paint()
            questions = extract_questions(transcript)
            finish("extract", t, "Actions, decisions and questions")

            current = "index"
            t = begin("index")
            rag_chain = build_rag_chain(transcript)
            finish("index", t, "Ready to chat")

            st.session_state.result = {
                "source": source.strip(), "title": title, "transcript": transcript, "summary": summary,
                "action_items": action_items, "key_decisions": decisions,
                "open_questions": questions, "rag_chain": rag_chain,
            }
            st.session_state.chat_history = []
            time.sleep(0.7)
            st.rerun()

        except Exception as e:
            if current:
                states[current].update(state="error", detail=str(e)[:140])
                paint()
            msg_ph.error(f"Something went wrong: {e}. Check the link or file path and try again.")

# ─── Results ────────────────────────────────────────────────────────────────────
else:
    r = st.session_state.result
    words = len(r["transcript"].split())
    src = r["source"]
    src_label = html.escape(re.sub(r"^https?://", "", src))
    if src.startswith("http"):
        src_html = (f'<a class="source" href="{html.escape(src, quote=True)}" target="_blank" rel="noopener noreferrer">'
                    f'{icon(ICONS["link"], 14)}{src_label}</a>')
    else:
        src_html = f'<span class="source">{icon(ICONS["link"], 14)}{src_label}</span>'
    slug = re.sub(r"[^a-z0-9]+", "-", r["title"].lower()).strip("-")[:60] or "notes"

    tb_logo, tb_act = st.columns([2.2, 2.4], vertical_alignment="center")
    with tb_logo:
        st.markdown('<span class="logo">AI Video Assistant</span><span class="rm"></span>', unsafe_allow_html=True)
    with tb_act:
        with st.container(key="topact"):
            b1, b2 = st.columns(2, gap="small")
            with b1:
                st.download_button("Download notes", data=notes_md(r), file_name=f"{slug}.md",
                                   mime="text/markdown", use_container_width=True)
            with b2:
                st.button("New analysis", on_click=reset, use_container_width=True)

    st.markdown(f'<h1 class="session-title">{html.escape(r["title"])}</h1>', unsafe_allow_html=True)
    st.markdown(f'<div class="meta">{src_html}<span class="source">{words:,} words transcribed</span></div>', unsafe_allow_html=True)

    left, right = st.columns([1.2, 1], gap="large")

    with left:
        st.markdown('<div class="eyebrow first"><span class="lime-pill">Summary</span></div>', unsafe_allow_html=True)
        with st.container(key="summary"):
            st.markdown(summary_head(r), unsafe_allow_html=True)
            st.markdown(r["summary"])

    with right:
        with st.container(key="chatcol"):
            st.markdown('<div class="eyebrow first"><span class="cream-pill">Ask this video</span></div>', unsafe_allow_html=True)
            st.markdown('<p class="chat-sub">Answers come from this video\'s transcript.</p>', unsafe_allow_html=True)
            with st.container(border=True, key="chatcard"):
                msgs = st.container(height=560, border=False, key="chatmsgs")
                prompt = st.chat_input("Ask about this video…")

    question = prompt or st.session_state.pending_q
    st.session_state.pending_q = None
    pending = question.strip() if question and question.strip() else None

    with msgs:
        if pending:
            st.session_state.chat_history.append({"role": "user", "content": pending})

        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        if pending:
            typing = st.empty()
            typing.markdown(TYPING, unsafe_allow_html=True)
            try:
                answer = ask_question(r["rag_chain"], pending)
                st.session_state.chat_history.append({"role": "assistant", "content": answer})
            except Exception as e:
                answer = None
                typing.empty()
                st.error(f"I couldn't answer that: {e}. Please try again.")
            if answer is not None:
                typing.empty()
                with st.chat_message("assistant"):
                    st.markdown(answer)

        if st.session_state.chat_history:
            st.button("Clear chat", key="clear", on_click=lambda: st.session_state.update(chat_history=[]))
            components.html(
                "<script>setTimeout(function(){try{var r=window.parent.document.querySelector('.st-key-chatmsgs');"
                "if(!r)return;var c=[r,r.parentElement,r.parentElement&&r.parentElement.parentElement].concat(Array.prototype.slice.call(r.querySelectorAll('div')));"
                "c.forEach(function(e){if(e&&e.scrollHeight>e.clientHeight+4){var o=getComputedStyle(e).overflowY;"
                "if(o==='auto'||o==='scroll'){e.scrollTop=e.scrollHeight;}}});}catch(x){}},200);</script>",
                height=0,
            )
        else:
            st.markdown('<p class="chat-hint">Try one of these, or type your own below.</p>', unsafe_allow_html=True)
            with st.container(key="suggest"):
                for i, q in enumerate(SUGGESTIONS):
                    st.button(q, key=f"sg{i}", on_click=queue_question, args=(q,), use_container_width=True)

    st.markdown('<div class="eyebrow">Takeaways</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        card("check", "Action items", r["action_items"], "#1E8A4A", "#fff", "actions")
    with c2:
        card("flag", "Key decisions", r["key_decisions"], "#FFF08A", "#0B0B0B", "decisions")
    with c3:
        card("help", "Open questions", r["open_questions"], "#1F5FFF", "#fff", "questions")

    st.markdown('<div class="eyebrow">Transcript</div>', unsafe_allow_html=True)
    with st.expander("Read the full transcript"):
        st.text(r["transcript"])