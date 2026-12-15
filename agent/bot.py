import json
import logging
import os
import requests
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
ODOO_BASE_URL = os.environ.get("ODOO_BASE_URL", "http://fedora:8069").rstrip("/")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://harir:11434/api/chat")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "gemma4:e4b")

CAPABILITIES_MESSAGE = (
    "Welcome, {name}! (ID: {student_id})\n\n"
    "Here is everything I can help you with:\n"
    "1. Profile & Points — view your student profile and campus points\n"
    "2. Weekly Timetable — check your upcoming classes and rooms\n"
    "3. Exam Marks & Grades — view your exam results\n"
    "4. Matching Side Jobs — find campus jobs & volunteer offers\n"
    "5. Apply to a Side Job — apply to a job by ID\n"
    "6. Job Applications — track your submitted job applications\n"
    "7. Eligible Elections — see active student elections\n"
    "8. Vote in an Election — cast your vote for a candidate\n"
    "9. Store & Benefits — browse rewards you can redeem\n"
    "10. Redeem a Reward — spend your campus points on a reward\n"
    "11. Problem Reports — view reported campus problems\n"
    "12. Report a Problem — submit a new academic/facility issue\n\n"
    "Just ask me anything in natural language! (Use /logout to switch ID.)"
)

TOOLS = [
    {"type": "function", "function": {"name": "get_student_profile", "description": "Get student profile and campus points.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "get_timetable", "description": "Get the student's weekly timetable.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "get_grades", "description": "Get the student's exam marks and grades.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "get_jobs", "description": "Get matching side jobs and volunteer offers.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "apply_job", "description": "Apply to a side job.", "parameters": {"type": "object", "properties": {"job_id": {"type": "integer"}, "motivation": {"type": "string"}}, "required": ["job_id"]}}},
    {"type": "function", "function": {"name": "get_applications", "description": "Get the student's job applications.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "get_elections", "description": "Get eligible active elections.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "vote_election", "description": "Vote for a candidate in an election.", "parameters": {"type": "object", "properties": {"election_id": {"type": "integer"}, "candidate_id": {"type": "integer"}}, "required": ["election_id", "candidate_id"]}}},
    {"type": "function", "function": {"name": "get_store", "description": "Get available store rewards and benefits.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "redeem_reward", "description": "Redeem a reward from the store.", "parameters": {"type": "object", "properties": {"reward_id": {"type": "integer"}}, "required": ["reward_id"]}}},
    {"type": "function", "function": {"name": "get_problems", "description": "Get problem reports.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "report_problem", "description": "Report a campus problem.", "parameters": {"type": "object", "properties": {"name": {"type": "string"}, "category": {"type": "string"}, "priority": {"type": "string"}, "description": {"type": "string"}}, "required": ["name", "description"]}}},
]

GET_ENDPOINTS = {
    "get_student_profile": "",
    "get_timetable": "/timetable",
    "get_grades": "/grades",
    "get_jobs": "/jobs",
    "get_applications": "/applications",
    "get_elections": "/elections",
    "get_store": "/store",
    "get_problems": "/problems",
}

POST_ENDPOINTS = {
    "apply_job": "/jobs/apply",
    "vote_election": "/elections/vote",
    "redeem_reward": "/store/redeem",
    "report_problem": "/problems/report",
}


def call_odoo_tool(student_id: str, tool_name: str, args: dict) -> dict:
    base = f"{ODOO_BASE_URL}/api/agent/student/{student_id}"
    try:
        if tool_name in GET_ENDPOINTS:
            resp = requests.get(base + GET_ENDPOINTS[tool_name], timeout=15)
            return resp.json()
        if tool_name in POST_ENDPOINTS:
            resp = requests.post(base + POST_ENDPOINTS[tool_name], json=args or {}, timeout=15)
            return resp.json()
        return {"error": f"Unknown tool: {tool_name}"}
    except Exception as exc:
        return {"error": str(exc)}


def run_ollama_agent(student_id: str, user_message: str, history: list) -> str:
    system_prompt = (
        f"You are the University Student Companion AI for student ID {student_id}. "
        "Use the provided tools to fetch real data or perform actions on behalf of the student. "
        "When you list items (jobs, rewards, elections, candidates) from tool results, always include each item's real database ID (e.g. [ID: 5]) and keep track of the list order. "
        "If the student replies with a list number like '1', '2', or '3' (e.g. 'apply to 1' or '3'), map that list position to the exact database 'id' of that item from the previous tool output before calling apply_job, redeem_reward, or vote_election. "
        "Keep answers clear, concise, and helpful."
    )
    messages = [{"role": "system", "content": system_prompt}] + history[-8:] + [
        {"role": "user", "content": user_message}
    ]

    for _ in range(4):
        resp = requests.post(
            OLLAMA_URL,
            json={"model": OLLAMA_MODEL, "messages": messages, "tools": TOOLS, "stream": False},
            timeout=60,
        )
        resp.raise_for_status()
        msg = resp.json().get("message", {})
        tool_calls = msg.get("tool_calls") or []
        if not tool_calls:
            return msg.get("content", "I could not generate a response.")

        messages.append(msg)
        for tc in tool_calls:
            fn = tc.get("function", {})
            fn_name = fn.get("name", "")
            fn_args = fn.get("arguments") or {}
            if isinstance(fn_args, str):
                fn_args = json.loads(fn_args)
            result = call_odoo_tool(student_id, fn_name, fn_args)
            messages.append({"role": "tool", "content": json.dumps(result)})

    return "Done."


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.pop("student_id", None)
    context.user_data["history"] = []
    await update.message.reply_text(
        "Welcome to the University Student Companion Bot!\n"
        "Please enter your University ID Number (e.g. 20260001) to continue:"
    )


async def logout_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.pop("student_id", None)
    context.user_data["history"] = []
    await update.message.reply_text("Logged out. Please enter your University ID Number:")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (update.message.text or "").strip()
    if not text:
        return

    student_id = context.user_data.get("student_id")
    if not student_id:
        try:
            resp = requests.get(f"{ODOO_BASE_URL}/api/agent/student/{text}", timeout=10)
            data = resp.json()
            if resp.status_code == 200 and not data.get("error"):
                context.user_data["student_id"] = text
                context.user_data["history"] = []
                student_name = data.get("name") or data.get("student", {}).get("name") or "Student"
                await update.message.reply_text(
                    CAPABILITIES_MESSAGE.format(name=student_name, student_id=text)
                )
            else:
                await update.message.reply_text(
                    "University ID not found. Please check your ID number and try again:"
                )
        except Exception as exc:
            await update.message.reply_text(f"Could not verify ID with server: {exc}")
        return

    history = context.user_data.setdefault("history", [])
    try:
        reply = run_ollama_agent(student_id, text, history)
        history.append({"role": "user", "content": text})
        history.append({"role": "assistant", "content": reply})
        await update.message.reply_text(reply)
    except Exception as exc:
        logger.exception("Ollama agent error")
        await update.message.reply_text(f"Agent error: {exc}")


def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN environment variable before running.")
    app = (
        Application.builder()
        .token(TELEGRAM_BOT_TOKEN)
        .connect_timeout(30.0)
        .read_timeout(30.0)
        .write_timeout(30.0)
        .build()
    )
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("logout", logout_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    logger.info("Starting Telegram Bot with Ollama model %s", OLLAMA_MODEL)
    app.run_polling()


if __name__ == "__main__":
    main()
