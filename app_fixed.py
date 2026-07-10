"""
app.py
------
Entry point for the Language Translator app. Run with:

    streamlit run app.py

Responsibilities of this file ONLY:
  - Page layout / UI (the "view")
  - Wiring user actions to translator.py / text_to_speech.py / utils.py

All translation logic lives in translator.py, all speech logic lives in
text_to_speech.py, all shared helpers live in utils.py. Keeping app.py free
of business logic is what makes the codebase easy to extend later.
"""

import base64
from pathlib import Path

import streamlit as st
from streamlit_option_menu import option_menu

from translator import TranslationService, TranslationError
from text_to_speech import text_to_speech_bytes, is_tts_supported
from utils import setup_logging, validate_input, character_count, add_to_history, truncate_preview, MAX_CHARACTERS

# -------------------------------------------------------------------------- #
# Page config -- must be the first Streamlit call
# -------------------------------------------------------------------------- #
st.set_page_config(
    page_title="LinguaBridge — Free AI Translator",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).parent
logger = setup_logging()


# -------------------------------------------------------------------------- #
# Cached resources / one-time setup
# -------------------------------------------------------------------------- #
@st.cache_resource(show_spinner=False)
def get_translation_service() -> TranslationService:
    """Built once per server process, not on every rerun -- avoids refetching
    the supported-languages list from the network on every keystroke."""
    return TranslationService()


def load_css(path: Path) -> None:
    with open(path, "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


def load_svg_b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("utf-8")


load_css(BASE_DIR / "styles" / "custom.css")
service = get_translation_service()

# -------------------------------------------------------------------------- #
# Session state defaults
# -------------------------------------------------------------------------- #
defaults = {
    "history": [],
    "recent_languages": [],
    "translated_text": "",
    "detected_lang_code": None,
    "source_lang": "Auto Detect",
    "target_lang": "Urdu" if "Urdu" in service.language_map else "French",
    "input_text": "",
    "translate_error": "",      
    "translate_success": False, 
}
   
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def remember_recent_language(name: str) -> None:
    recents = [l for l in st.session_state.recent_languages if l != name]
    st.session_state.recent_languages = ([name] + recents)[:5]


def swap_languages() -> None:
    if st.session_state.source_lang == "Auto Detect":
        return  # can't swap into an auto-detected source
    st.session_state.source_lang, st.session_state.target_lang = (
        st.session_state.target_lang,
        st.session_state.source_lang,
    )

def clear_translation() -> None:
    st.session_state.input_text = ""
    st.session_state.translated_text = ""
    st.session_state.translate_error = ""
    st.session_state.detected_lang_code = None    


def do_translate() -> None:
    text = st.session_state.input_text
    error = validate_input(text)
    if error:
        st.session_state.translate_error = error
        return

    st.session_state.translate_error = ""
    try:
        with st.spinner("Translating..."):
            translated, detected_code = service.translate(
                text, st.session_state.source_lang, st.session_state.target_lang
            )
        st.session_state.translated_text = translated
        st.session_state.detected_lang_code = detected_code
        st.session_state.history = add_to_history(
            st.session_state.history,
            st.session_state.source_lang,
            st.session_state.target_lang,
            text,
            translated,
        )
        remember_recent_language(st.session_state.target_lang)
        st.session_state.translate_success = True
    except TranslationError as exc:
        st.session_state.translate_error = str(exc)
        st.session_state.translate_success = False


# -------------------------------------------------------------------------- #
# Sidebar navigation
# -------------------------------------------------------------------------- #
with st.sidebar:
    st.markdown("### 🌐 LinguaBridge")
    page = option_menu(
        menu_title=None,
        options=["Translate", "History", "About"],
        icons=["translate", "clock-history", "info-circle"],
        default_index=0,
        styles={
            "container": {"padding": "0", "background-color": "transparent"},
            "icon": {"color": "#06b6d4", "font-size": "16px"},
            "nav-link": {"font-size": "14px", "text-align": "left", "margin": "2px 0", "border-radius": "8px"},
            "nav-link-selected": {"background-color": "#6366f1"},
        },
    )

    if st.session_state.recent_languages:
        st.markdown("---")
        st.markdown("**Recent target languages**")
        for lang in st.session_state.recent_languages:
            st.markdown(f'<span class="pill">{lang}</span>', unsafe_allow_html=True)

    st.markdown("---")
    st.caption("Powered by deep-translator (free) + gTTS + langdetect — no API keys, no billing.")

# -------------------------------------------------------------------------- #
# Header
# -------------------------------------------------------------------------- #
logo_b64 = load_svg_b64(BASE_DIR / "assets" / "logo.svg")
st.markdown(
    f"""
    <div class="app-header">
        <img class="app-logo" src="data:image/svg+xml;base64,{logo_b64}" />
        <div>
            <h1>LinguaBridge</h1>
            <p>Free, instant translation across {len(service.language_map)}+ languages — with speech &amp; history.</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ============================================================================
# PAGE: TRANSLATE
# ============================================================================
if page == "Translate":

    col_src, col_swap, col_tgt = st.columns([5, 1, 5])

    with col_src:
        st.markdown('<div class="card-label">Source language</div>', unsafe_allow_html=True)
        st.selectbox(
            "Source language", service.get_source_language_names(),
            key="source_lang", label_visibility="collapsed",
        )

    with col_swap:
        st.markdown('<div class="swap-col">', unsafe_allow_html=True)
        st.button("⇄", on_click=swap_languages, help="Swap languages", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with col_tgt:
        st.markdown('<div class="card-label">Target language</div>', unsafe_allow_html=True)
        st.selectbox(
            "Target language", service.get_target_language_names(),
            key="target_lang", label_visibility="collapsed",
        )

    st.markdown("<br>", unsafe_allow_html=True)
    col_in, col_out = st.columns(2)

    # ---------------- Input card ----------------
    with col_in:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown('<div class="card-label">Enter text</div>', unsafe_allow_html=True)

        st.text_area(
            "Enter text",
            key="input_text",
            height=220,
            placeholder="Type or paste text here...",
            label_visibility="collapsed",
        )

        count = character_count(st.session_state.input_text)
        warn_class = "warn" if count > MAX_CHARACTERS else ""

        st.markdown(
            f'<div class="char-counter {warn_class}">{count} / {MAX_CHARACTERS} characters</div>',
            unsafe_allow_html=True,
        )

        btn_col1, btn_col2 = st.columns([2, 1])

        with btn_col1:
            st.button(
                "✨ Translate",
                type="primary",
                use_container_width=True,
                on_click=do_translate,
            )

        with btn_col2:
            st.button(
                "🗑️ Clear",
                use_container_width=True,
                on_click=clear_translation,
            )

        if st.session_state.get("translate_error"):
            st.markdown(
                f'<div class="pill" style="background:rgba(248,113,113,0.12);'
                f'color:#f87171;border-color:rgba(248,113,113,0.35);">⚠ {st.session_state.translate_error}</div>',
                unsafe_allow_html=True,
            )

        st.markdown("</div>", unsafe_allow_html=True)

# ---------------- Output card ----------------
    with col_out:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        header_label = "Translation"
        if st.session_state.detected_lang_code:
            detected_name = service.name_for(st.session_state.detected_lang_code)
            header_label += f" · detected: {detected_name}"
        st.markdown(f'<div class="card-label">{header_label}</div>', unsafe_allow_html=True)

        st.text_area(
            "Translation", value=st.session_state.translated_text, height=220,
            disabled=True, label_visibility="collapsed",
        )

        if st.session_state.translated_text:
            if st.session_state.get("translate_success"):
                st.markdown('<span class="pill success">✓ Translated successfully</span>', unsafe_allow_html=True)

            action_col1, action_col2, action_col3 = st.columns(3)

            with action_col1:
                # Browser-side clipboard copy via a tiny JS component.
                # (pyperclip would copy on the SERVER, not the user's browser --
                # it silently fails once this app is deployed, so we avoid it.)
                safe_text = st.session_state.translated_text.replace("`", "\\`").replace("\n", "\\n")
                st.components.v1.html(
                    f"""
                    <button onclick="navigator.clipboard.writeText(`{safe_text}`);
                        this.innerText='Copied!'; setTimeout(()=>this.innerText='📋 Copy', 1500);"
                        style="width:100%;padding:0.5rem;border-radius:10px;border:1px solid #26314a;
                        background:#111827;color:#e5e7eb;font-weight:600;cursor:pointer;font-family:inherit;">
                        📋 Copy
                    </button>
                    """,
                    height=42,
                )

            with action_col2:
                st.download_button(
                    "⬇️ Download",
                    data=st.session_state.translated_text,
                    file_name="translation.txt",
                    mime="text/plain",
                    use_container_width=True,
                )

            with action_col3:
                target_code = service.code_for(st.session_state.target_lang)
                tts_ready = is_tts_supported(target_code)
                if st.button("🔊 Speak", use_container_width=True, disabled=not tts_ready):
                    audio = text_to_speech_bytes(st.session_state.translated_text, target_code)
                    if audio:
                        st.audio(audio, format="audio/mp3")
                    else:
                        st.warning("Couldn't generate audio for this language right now.")

        st.markdown("</div>", unsafe_allow_html=True)

    st.caption("Tip: press **Ctrl/Cmd + Enter** while the text box is focused to translate faster.")

# ============================================================================
# PAGE: HISTORY
# ============================================================================
elif page == "History":
    st.subheader("Translation history")
    if not st.session_state.history:
        st.info("No translations yet — head to the Translate tab to get started.")
    else:
        if st.button("Clear history"):
            st.session_state.history = []
            st.rerun()

        for item in st.session_state.history:
            st.markdown(
                f"""
                <div class="history-item">
                    <div class="meta">{item['timestamp']} · {item['source_lang']} → {item['target_lang']}</div>
                    <div><strong>{truncate_preview(item['original'])}</strong></div>
                    <div style="color:#94a3b8;">{truncate_preview(item['translated'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

# ============================================================================
# PAGE: ABOUT
# ============================================================================
else:
    st.subheader("About LinguaBridge")
    st.markdown(
        """
        LinguaBridge is a free, open-source translation tool built for
        the AI internship project. It uses only free, keyless services:

        - **Translation:** `deep-translator` (Google Translate web endpoint)
        - **Text-to-speech:** `gTTS`
        - **Language detection:** `langdetect` (fully offline)

        No paid APIs, no billing account, no credit card required to run
        or deploy this app.
        """
    )
    st.markdown(f'<span class="pill">{len(service.language_map)} languages supported</span>', unsafe_allow_html=True)
