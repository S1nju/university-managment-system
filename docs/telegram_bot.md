# Telegram AI Agent (Ollama `gemma4-7b` + Odoo)

A local AI Student Companion running on **Telegram** and powered by **Ollama (`gemma4-7b`)**, connected to the Odoo University Management System via the [AI Agent Tools API](../ai_agent_api.md).

## Source Files

- [agent/bot.py](../../agent/bot.py) — Telegram bot with Student ID authentication, Ollama `gemma4-7b` tool-calling loop, and `/start` / `/logout` commands.
- [agent/requirements.txt](../../agent/requirements.txt) — Python dependencies (`python-telegram-bot`, `requests`).
- [agent/README.md](../../agent/README.md) — Setup instructions.

## How It Works

1. **Authenticate with Student ID**: Send `/start` and enter your University Student ID (`student_numeric_id`, e.g. `20260001`).
2. **Capabilities Overview**: Once verified against `GET /api/agent/student/<id>`, the bot sends a message listing all 12 supported actions (profile & points, timetable, grades, matching side jobs, job applications, elections & voting, store & reward redemption, and problem reporting).
3. **Natural Language + Tool Calling**: Ask questions or reply with list numbers (e.g. `1`, `apply to 3`), and `gemma4-7b` calls the matching Odoo REST endpoint.

## Quick Start

```bash
ollama pull gemma4-7b
pip install -r agent/requirements.txt
export TELEGRAM_BOT_TOKEN="your-telegram-bot-token"
python3 agent/bot.py
```

## Screenshots

![Telegram AI Agent - Screenshot 1](screenshot_2026-12-16_00-18-52.png)

![Telegram AI Agent - Screenshot 2](screenshot_2026-12-16_00-19-20.png)

![Telegram AI Agent - Screenshot 3](screenshot_2026-12-16_00-19-42.png)

![Telegram AI Agent - Screenshot 4](screenshot_2026-12-16_00-19-50.png)
