# PDF to Audiobook Converter

A full-stack Python and Flask web application that extracts, sanitizes, and converts PDF documents into natural-sounding MP3 audiobooks using RESTful AI Text-to-Speech APIs.

## Key Features

- **Two-Step Preview & Quota Protection:** Extracts text from a user-selected page range and displays the exact character count and live API credit balance *before* making a synthesis request.
- **Smart PDF Text Sanitization:** Automatically rejoins words split by line-break hyphens (`infor-\nmation` → `information`), normalizes paragraph spacing, and detects encrypted or image-only scanned PDFs.
- **Pluggable TTS Architecture (Strategy Pattern):** Decouples Flask routes from vendor APIs via an abstract `BaseTTSProvider` interface—allowing seamless switching between **ElevenLabs** and **Google Cloud Text-to-Speech** via environment configuration alone.
- **Security & Resource Hygiene:** Includes Flask-WTF CSRF protection, `secure_filename` sanitization, immediate deletion of uploaded PDFs after text extraction, and automatic cleanup of expired audio files.
- **Minimalist Accessible UI:** Features a low-contrast light/dark theme toggle, editable extracted text preview, inline HTML5 audio playback, and one-click MP3 download.

## Switching TTS Providers
1. **To switch from ElevenLabs to Google Cloud Text-to-Speech without modifying application code, update .env:**
   ```bash
    TTS_PROVIDER=google
    GOOGLE_TTS_API_KEY=your_google_cloud_api_key_here
## ⚙️ Installation & Running Locally
1. **Clone the repository:**
   ```bash
   git clone [https://github.com/](https://github.com/)<your-username>/pdf-to-audiobook.git
   cd pdf-to-audiobook
2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   # On Windows (Git Bash / PowerShell):
   source venv/Scripts/activate
   # On macOS/Linux:
   source venv/bin/activate
3. **Install dependencies:**
    ```bash
    pip install -r requirements.txt
4. **Configure environment variables:**
   ```bash
   cp .env.example .env
5. **Run the application:**
    ```bash
    python app.py
    Open your browser and navigate to http://127.0.0.1:5000 to run the app locally!
## Architecture
```text
pdf-to-audiobook/
├── app/
│   ├── __init__.py              # Flask application factory & CSRF setup
│   ├── routes.py                # Blueprint endpoints (/, /inspect, /synthesize, /audio)
│   ├── services/
│   │   ├── pdf_extractor.py     # pypdf extraction & regex text sanitizer
│   │   └── tts/
│   │       ├── __init__.py      # Provider factory (reads TTS_PROVIDER from .env)
│   │       ├── base.py          # Abstract Base Class & VoiceOption contract
│   │       ├── elevenlabs_tts.py# ElevenLabs REST API client
│   │       └── google_tts.py    # Google Cloud TTS REST API client
│   ├── templates/               # Jinja2 templates (base.html, index.html)
│   └── static/                  # Low-contrast CSS & vanilla JS fetch client
├── samples/                     # Sample PDF for quick testing
├── config.py                    # Environment & upload configuration
└── run.py                       # Application entry point