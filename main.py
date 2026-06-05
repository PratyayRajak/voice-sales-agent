"""Runnable entrypoint for the Ambitio voice sales agent.

The CLI mode is useful for local demos. HTTP mode exposes a small JSON API
that can be connected to a telephony, websocket, or frontend layer.
"""

import argparse
import asyncio
import logging
import os
import uuid
from dataclasses import asdict, is_dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Dict

from aiohttp import web
from dotenv import load_dotenv

from src.calendar.google_calendar_adapter import GoogleCalendarAdapter
from src.conversation.conversation_manager import ConversationManager
from src.crm.crm_adapter import CRMAdapter
from src.data.collector import DataCollector
from src.data.validator import DataValidator
from src.intent.intent_classifier import IntentClassifier
from src.llm.gemini_service import GeminiService
from src.models.data_models import ConversationContext, QualificationData
from src.tts.omni_tts_service import OmniTTSService

logger = logging.getLogger(__name__)


def _env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _jsonable(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, datetime):
        return value.isoformat()
    if is_dataclass(value):
        return {key: _jsonable(val) for key, val in asdict(value).items()}
    if isinstance(value, set):
        return [_jsonable(item) for item in value]
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {key: _jsonable(val) for key, val in value.items()}
    return value


class AgentRuntime:
    """In-memory runtime for interactive and HTTP conversations."""

    def __init__(self, manager: ConversationManager, tts: OmniTTSService):
        self.manager = manager
        self.tts = tts
        self.sessions: Dict[str, ConversationContext] = {}

    def create_session(self, session_id: str | None = None) -> ConversationContext:
        session_id = session_id or f"session_{uuid.uuid4().hex[:12]}"
        context = ConversationContext(
            session_id=session_id,
            qualification_data=QualificationData(session_id=session_id),
        )
        self.sessions[session_id] = context
        return context

    async def process_message(self, session_id: str, text: str, synthesize: bool = False) -> Dict[str, Any]:
        context = self.sessions.get(session_id) or self.create_session(session_id)
        response = await self.manager.process_utterance(context, text)
        audio_size = None
        if synthesize:
            audio_size = len(await self.tts.synthesize(response))

        return {
            "session_id": session_id,
            "response": response,
            "phase": context.current_phase.value,
            "qualification_complete": context.qualification_data.is_complete(),
            "qualification_data": _jsonable(context.qualification_data),
            "audio_bytes": audio_size,
        }


def build_runtime() -> AgentRuntime:
    """Create services from environment configuration."""
    load_dotenv()

    llm = None
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key and not _env_bool("MOCK_GEMINI", False):
        llm = GeminiService(gemini_key, os.getenv("GEMINI_MODEL", "gemini-1.5-flash"))

    validator = DataValidator()
    collector = DataCollector(validator)
    classifier = IntentClassifier(llm)
    calendar = GoogleCalendarAdapter(use_simulator=_env_bool("CALENDAR_SIMULATOR", True))
    crm = CRMAdapter(use_simulator=_env_bool("CRM_SIMULATOR", True))
    tts = OmniTTSService()

    manager = ConversationManager(
        intent_classifier=classifier,
        data_collector=collector,
        calendar_service=calendar,
        crm_service=crm,
        llm_service=llm,
    )
    return AgentRuntime(manager, tts)


async def run_cli(runtime: AgentRuntime) -> None:
    """Run an interactive text simulation of the voice agent."""
    context = runtime.create_session()
    print(f"Started session: {context.session_id}")
    print("Type prospect messages. Use /quit to end.\n")

    first = await runtime.process_message(context.session_id, "")
    print(f"Agent: {first['response']}")

    while True:
        text = await asyncio.to_thread(input, "Prospect: ")
        if text.strip().lower() in {"/quit", "/exit"}:
            break
        result = await runtime.process_message(context.session_id, text)
        print(f"Agent: {result['response']}")


async def run_http(runtime: AgentRuntime, host: str, port: int) -> None:
    """Run a compact HTTP API for session-based conversations."""
    app = web.Application()

    async def health(_: web.Request) -> web.Response:
        return web.json_response({"status": "ok", "sessions": len(runtime.sessions)})

    async def create_session(request: web.Request) -> web.Response:
        body = await request.json() if request.can_read_body else {}
        context = runtime.create_session(body.get("session_id"))
        return web.json_response({"session_id": context.session_id})

    async def message(request: web.Request) -> web.Response:
        session_id = request.match_info["session_id"]
        body = await request.json()
        text = str(body.get("text", ""))
        synthesize = bool(body.get("synthesize", False))
        result = await runtime.process_message(session_id, text, synthesize=synthesize)
        return web.json_response(result)

    async def get_session(request: web.Request) -> web.Response:
        session_id = request.match_info["session_id"]
        context = runtime.sessions.get(session_id)
        if not context:
            raise web.HTTPNotFound(text="Unknown session")
        return web.json_response(_jsonable(context))

    app.router.add_get("/health", health)
    app.router.add_post("/sessions", create_session)
    app.router.add_get("/sessions/{session_id}", get_session)
    app.router.add_post("/sessions/{session_id}/message", message)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host, port)
    await site.start()
    logger.info("HTTP server listening on http://%s:%s", host, port)
    print(f"Ambitio voice agent API listening on http://{host}:{port}")

    try:
        while True:
            await asyncio.sleep(3600)
    finally:
        await runner.cleanup()


def configure_logging() -> None:
    level = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(level=level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


async def async_main() -> None:
    parser = argparse.ArgumentParser(description="Ambitio voice sales agent")
    parser.add_argument("--http", action="store_true", help="Run JSON HTTP API instead of CLI")
    parser.add_argument("--host", default=os.getenv("HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "8000")))
    args = parser.parse_args()

    configure_logging()
    runtime = build_runtime()
    if args.http:
        await run_http(runtime, args.host, args.port)
    else:
        await run_cli(runtime)


if __name__ == "__main__":
    asyncio.run(async_main())
