# Solivana — Student Mental Health Sanctuary

**Live Website:** https://solivana-w4a5.onrender.com  
*Built by **Team Kintsugi** — Sudip Saha & Supratim Banerjee*

A calm, privacy-first mental health and psychological first-aid web application for college students, powered by Flask, SQLite, and **SOL** (our compassionate AI companion with psychiatrist-style tone and automatic crisis escalation).

## Key Features

- **SOL AI Companion** — Corner pop-up + fullscreen Gemini-style workspace (`/chatbot.html`) with SQLite chat history (`instance/chats.db`), search, rename, delete, live AI engine switching (`SOL (Live)` / `SOL (Offline)`), and 3-tier safety escalation (lightweight chat, heavy-topic warning/terms gate, immediate crisis helpline & psychiatrist cards).
- **Unified Calm & Grounding UI** — Consistent frosted pill navigation ordered by student priority: `Home → Doctors → Resources → Meditation → Sleep → ASMR → Journal → Podcasts → Library → Stories → About → Contact`.
- **Interactive Wellness Tools**
  - **Doctors & Psychologists** (`/doctors.html`) — Interactive cards with booking modal & direct call actions.
  - **Resources & Helplines** (`/resources.html`) — Live 24/7 helplines synced from Admin Console + copy/call buttons.
  - **Meditation Studio** (`/meditation.html`) — Preset levels (`Beginner` → `Expert` + auto `Custom`), breathing orb, timer, soothing male/female voices, live volume slider, ambient soundscapes.
  - **Sleep & Insomnia Sanctuary** (`/sleep.html`) — Night soundscape mixer, auto-fade sleep timer, 4-7-8 breath pacer, worry dump, sleep cycle calculator, Dim & eye-protection Reading Mode.
  - **ASMR & Ambient Audio** (`/asmr.html`) — Native HTML5 looping WAV soundscape mixer + admin-managed ASMR videos.
  - **Private Journal** (`/journal.html`) — Open-notebook UI with tactile typing sounds, volume slider, mood tags, prompts, history, and `.txt` export.
  - **Podcasts** (`/podcast.html`) — Separate **Listen (audio-only)** & **Watch (video)** modes with genre filters & favorites.
  - **Reading Library** (`/ebook.html`) — Multi-chapter books with warm yellowish eye-protection Reading Mode, ambient rain, font sizing, and auto-bookmarking.
  - **Stories & Articles** (`/blog.html`) — Live admin-managed stories feed with in-page reader modal.
- **Admin Console** (`/admin`) — Sidebar dashboard with anonymous analytics charts, student/admin management, live SOL API key configuration (masked), full Content Manager CRUD (`ASMR`, `Podcasts`, `E-Books`, `Stories`, `Doctors`), Crisis Helplines & Announcements editor, and Contact Inbox.

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 app.py
```

Open **http://127.0.0.1:5000**

### Real Accounts & Authentication
- All demo accounts have been removed — register real **Personal** or **Admin** accounts via **Continue with Google** (OAuth 2.0) or the email **Create Account / Register Admin** forms.
- Set `ADMIN_INVITE_CODE` in production environment variables if you want to restrict Admin Console sign-ups.

### Configure Free Gemini API Key
1. Open `/admin` → **SOL AI & API Keys**
2. Paste your key from Google AI Studio (`gemini-2.5-flash-lite`)
3. Click **Save & Apply Live** *(no restart needed)*

Or copy `.env.example` to `.env` and set `GEMINI_API_KEY`.

## Production Run
```bash
gunicorn app:app
```

> **Disclaimer:** Solivana and SOL provide educational mental health first-aid support and do not replace licensed medical professionals. In an emergency, dial **112** or **Tele-MANAS 14416**.
