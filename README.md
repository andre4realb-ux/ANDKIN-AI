# ANDKIN-AI

ANDKIN-AI is an AI-powered educational assistant built with Python and Flask. Its goal is to make technical and general knowledge easier to understand through structured explanations, practical examples and responsible handling of evidence.

## Features

- Educational explanations adapted to the learner's requested level.
- Structured teaching with foundations, deeper explanations, examples and knowledge checks where appropriate.
- AI-powered conversations using Google Gemini.
- Optional Groq provider fallback for text conversations.
- Image uploads for visual questions and analysis.
- Research mode using Gemini Google Search grounding when available.
- Source links returned when search grounding provides them.
- Evidence-status reporting to distinguish retrieved sources from answers that have not been independently verified.

## Technology

- Python
- Flask
- Google Gemini API
- Groq API (optional fallback)
- HTML, CSS and JavaScript

## Project structure

```text
ANDKIN-AI/
├── app.py
├── core/
│   └── ai_engine.py
├── education/
│   └── tutor.py
├── verification/
│   └── fact_checker.py
├── templates/
├── static/
├── backend/
├── requirements.txt
└── .gitignore
```

## Setup

Install the project dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the project folder and add your own API settings:

```env
AI_PRIMARY=gemini
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=your_available_gemini_model
GEMINI_FALLBACK_MODELS=your_fallback_gemini_model
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=your_available_groq_model
AI_TIMEOUT=15
```

Never publish your actual API keys.

Start the application:

```bash
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

## Research and evidence limitations

Research mode requests Google Search grounding through Gemini. Source links are displayed when grounding sources are returned.

An answer without retrieved sources is not independently verified. The current evidence-status helper provides conservative labels; it does not independently validate every factual claim or establish source credibility.

AI-generated explanations can contain errors. Important technical, scientific and other consequential claims should be checked against authoritative sources.

## Image uploads

The application accepts JPEG, PNG, WEBP and GIF images, subject to the configured upload-size limit.

## Project status

ANDKIN-AI is under active development. Features and capabilities may change as testing and development continue.