# University Student Companion — Telegram + Ollama (`gemma4-7b`)

## Setup

1. Make sure Ollama is running locally with `gemma4-7b`:
   ```bash
   ollama pull gemma4-7b
   ollama serve
   ```
2. Install Python dependencies:
   ```bash
   pip install -r agent/requirements.txt
   ```
3. Run the Telegram bot:
   ```bash
   export TELEGRAM_BOT_TOKEN="your-telegram-bot-token"
   python3 agent/bot.py
   ```
