# 🌐 LinguaBridge — Free AI Language Translator

A polished, production-style web app that translates text across 130+
languages, speaks the result aloud, and remembers your translation history —
built entirely on **free, keyless** services. No paid APIs, no billing
account, no credit card, ever.

---

## ✨ Features

| Category | Feature |
|---|---|
| Core | Text input, source/target language selection, instant translation |
| Core | Free translation engine (`deep-translator`, no API key) |
| Smart | Auto language detection (offline, via `langdetect`) |
| Smart | Swap source ↔ target languages in one click |
| Smart | Recent target languages remembered in the sidebar |
| Output | Copy to clipboard (browser-side, works after deployment) |
| Output | Download translation as `.txt` |
| Output | Text-to-speech playback (`gTTS`) |
| UX | Live character counter with a 5,000-character limit |
| UX | Loading spinner during translation |
| UX | Success / error messages with clear wording |
| UX | Translation history tab with timestamps |
| UX | Responsive layout, dark "SaaS product" theme |
| Reliability | Input validation, empty-input detection |
| Reliability | Network error handling with friendly messages |
| Reliability | App-wide logging for debugging |

---

## 🧠 How it works

```
User types text
      │
      ▼
utils.validate_input()  ──▶ rejects empty / too-long text
      │
      ▼
translator.TranslationService.translate()
      │   - resolves display names ("English") to language codes ("en")
      │   - if source = Auto Detect → langdetect.detect() runs offline
      │   - deep_translator.GoogleTranslator() sends the actual request
      ▼
Translated text shown in the UI
      │
      ├──▶ text_to_speech.text_to_speech_bytes() → gTTS → MP3 → st.audio()
      ├──▶ Copy button → JS navigator.clipboard.writeText()
      ├──▶ Download button → st.download_button() → translation.txt
      └──▶ utils.add_to_history() → stored in st.session_state
```

**Why these libraries specifically?**

- **`deep-translator`** — actively maintained (unlike `googletrans`, which
  frequently breaks), supports several free backends, and has a very
  simple `translate()` interface. It calls Google Translate's public web
  endpoint — the same free service your browser uses at translate.google.com.
- **`langdetect`** — runs entirely offline using statistical language
  models, so "Auto Detect" never fails due to network issues, and doesn't
  need a separate paid detection API.
- **`gTTS`** — free wrapper around Google's public text-to-speech endpoint.
- **`streamlit-option-menu`** — gives the sidebar a proper nav-bar look
  instead of plain radio buttons.

**A deliberate design choice:** the brief mentioned `pyperclip` for
copying text, but `pyperclip` copies to the *server's* clipboard, not the
visitor's browser — it does nothing useful once this app is deployed to
the web. Instead, the Copy button uses a small JavaScript snippet
(`navigator.clipboard.writeText`) that copies directly in the user's
browser, which is the correct approach for a real web app.

---

## 📁 Project structure

```
Language_Translator/
│
├── app.py                 # Streamlit UI — layout, pages, wiring (the "view")
├── translator.py          # Translation engine + language detection (the "model")
├── text_to_speech.py       # gTTS wrapper for audio generation
├── utils.py                # Validation, history, logging, formatting helpers
├── requirements.txt        # Exact free-library dependencies
├── README.md                # You are here
├── .gitignore
├── assets/
│   └── logo.svg             # Hand-crafted vector logo (no external image APIs)
└── styles/
    └── custom.css            # Dark theme, cards, gradients, responsive rules
```

**Why split into these files?** Each file has exactly one job
(single-responsibility principle):
- `app.py` never talks to the translation service directly — it always
  goes through `translator.py`. This means you could swap the translation
  backend (e.g. to MyMemory or LibreTranslate) by editing *one file* and
  the UI wouldn't need to change at all.
- `utils.py` holds logic that has nothing to do with Streamlit specifically
  (validation, history, logging) so it's easy to unit-test independently.

---

## 🚀 Installation & running

### 1. Clone / download the project
```bash
cd Language_Translator
```

### 2. Create a virtual environment (recommended)
```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the app
```bash
streamlit run app.py
```

Streamlit will open the app in your browser automatically at
`http://localhost:8501`. That's it — no `.env` file, no API keys, no
billing setup required.

> **Note:** translation and text-to-speech both need an active internet
> connection (they call free public Google endpoints), but require no
> account or key of any kind.

---

## 🗺️ Using the app

1. Choose a **source language** (or leave it on "Auto Detect").
2. Choose a **target language**.
3. Type or paste text into the left box (up to 5,000 characters).
4. Click **✨ Translate**.
5. Use **📋 Copy**, **⬇️ Download**, or **🔊 Speak** on the result.
6. Check the **History** tab any time to revisit past translations.

---

## 🔮 Future improvements

- Swap in `LibreTranslate` as a self-hosted fallback if Google's endpoint
  ever rate-limits a deployment.
- Batch/file translation (upload a `.txt` or `.docx` and translate the
  whole document).
- Persist history to a local SQLite file instead of session memory, so it
  survives a page refresh.
- Add a side-by-side "document mode" for paragraph-level translation with
  formatting preserved.
- Multi-user deployment with per-user rate limiting.

---

## 🧾 Tech stack summary

| Layer | Choice |
|---|---|
| Frontend | Streamlit |
| Backend | Python 3.10+ |
| Translation | deep-translator (GoogleTranslator, free) |
| Text-to-speech | gTTS |
| Language detection | langdetect (offline) |
| Styling | Custom CSS (dark theme) |

Built as part of an AI internship project — designed to exceed the base
requirements with a professional UI/UX and clean, modular, well-documented
code.
