"""
Bank Advisor MR — LiveKit Voice Agent (fully self-hosted, free)
================================================================
Stack:
  LiveKit  → self-hosted Docker (ws://localhost:7880)
  STT      → faster-whisper local (localhost:8880)
  LLM      → OpenRouter qwen3-8b  ($0.05/1M)
  TTS      → edge-tts (Microsoft, free, no API key)

Run:
    python main.py
"""

import os
import json
import asyncio
import logging
import warnings
import httpx
from dotenv import load_dotenv

warnings.filterwarnings("ignore")

from livekit import rtc
from livekit.agents import AgentSession, Agent, function_tool
from livekit.agents.voice.room_io import RoomInputOptions
from livekit.api import AccessToken, VideoGrants
from livekit.plugins import openai as lk_openai
from edge_tts_plugin import EdgeTTS, VOICES

load_dotenv(
    dotenv_path=os.path.join(os.path.dirname(__file__), "../.env"),
    override=True,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("bank-advisor")

LIVEKIT_URL    = os.getenv("LIVEKIT_URL",        "ws://localhost:7880")
LIVEKIT_KEY    = os.getenv("LIVEKIT_API_KEY",    "devkey")
LIVEKIT_SECRET = os.getenv("LIVEKIT_API_SECRET", "devsecret")
BACKEND_URL    = os.getenv("BACKEND_URL",         "http://localhost:8001")
WHISPER_URL    = os.getenv("WHISPER_URL",         "http://localhost:8880/v1")
ROOM_NAME      = os.getenv("LIVEKIT_ROOM",        "rec")


# ── Tool ─────────────────────────────────────────────────────────────────────

@function_tool
async def recommend_bank(city: str, need: str, history_json: str = "{}") -> str:
    """
    Get bank recommendations for a user in Mauritania.

    Args:
        city: City — Nouakchott, Nouadhibou, Kiffa, Zouérat, Atar, Kaédi
        need: mobile | loan | card | account | transfer | islamic
        history_json: JSON of rated banks e.g. '{"BMCI": 5, "BNM": 3}'
    """
    try:
        history = json.loads(history_json)
    except Exception:
        history = {}
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{BACKEND_URL}/recommend",
                json={"city": city, "need": need, "history": history},
                timeout=10,
            )
            resp.raise_for_status()
            return resp.json()["spoken"]
    except Exception as e:
        logger.error(f"Recommender error: {e}")
        return "I could not retrieve recommendations right now. Please try again."


# ── Agent ─────────────────────────────────────────────────────────────────────

class BankAdvisor(Agent):
    def __init__(self):
        super().__init__(
            instructions="""
You are a friendly banking advisor for Mauritania.
Respond in the same language as the user (Arabic, French, or English).

RULES:
- Keep every answer under 3 sentences — this is a voice conversation.
- ALWAYS call recommend_bank() before answering a bank question.
- Ask for city and need if missing, then call the tool.
- If the user had a bad experience at a bank, include it in history_json with a low rating (2).

NEED MAPPING:
  mobile   → app, Bankily, digital, mobile money, portefeuille
  loan     → credit, financement, prêt, قرض
  card     → Visa, Mastercard, ATM, carte, بطاقة
  account  → open account, compte, حساب
  transfer → wire, virement, Western Union, تحويل
  islamic  → halal, sharia, إسلامي, murabaha

CITIES: Nouakchott, Nouadhibou, Kiffa, Zouérat, Atar, Kaédi, Aleg, Sélibaby
""",
            tools=[recommend_bank],
        )

    async def on_enter(self):
        await self.session.say(
            "Welcome! I am your banking advisor for Mauritania. "
            "Which city are you in, and what banking service do you need?"
        )


# ── Main ──────────────────────────────────────────────────────────────────────

async def run_agent():
    openrouter_key = os.getenv("OPENROUTER_API_KEY")
    if not openrouter_key:
        raise EnvironmentError("OPENROUTER_API_KEY missing in .env")

    token = (
        AccessToken(LIVEKIT_KEY, LIVEKIT_SECRET)
        .with_identity("bank-advisor-bot")
        .with_name("Bank Advisor MR")
        .with_grants(VideoGrants(
            room_join=True,
            room=ROOM_NAME,
            can_publish=True,
            can_subscribe=True,
            can_publish_data=True,
        ))
        .to_jwt()
    )

    room = rtc.Room()
    disconnected = asyncio.Event()

    @room.on("disconnected")
    def _on_disconnect(*_):
        logger.info("Room disconnected")
        disconnected.set()

    @room.on("participant_connected")
    def _on_join(p: rtc.RemoteParticipant):
        logger.info(f"Participant joined: {p.identity}")

    @room.on("participant_disconnected")
    def _on_leave(p: rtc.RemoteParticipant):
        logger.info(f"Participant left: {p.identity}")

    logger.info(f"Connecting to room '{ROOM_NAME}' at {LIVEKIT_URL}")
    await room.connect(LIVEKIT_URL, token)
    already = [p.identity for p in room.remote_participants.values()]
    logger.info(f"Connected. Existing participants: {already}")

    session = AgentSession(
        stt=lk_openai.STT(
            model="Systran/faster-whisper-small",
            base_url=WHISPER_URL,
            api_key="local",
            detect_language=True,
        ),
        llm=lk_openai.LLM(
            model=os.getenv("OPENROUTER_MODEL", "qwen/qwen3-8b"),
            base_url="https://openrouter.ai/api/v1",
            api_key=openrouter_key,
        ),
        tts=EdgeTTS(voice=os.getenv("EDGE_TTS_VOICE", VOICES["en"])),
    )

    await session.start(
        agent=BankAdvisor(),
        room=room,
        room_input_options=RoomInputOptions(
            noise_cancellation=None,
            pre_connect_audio=True,     # handle audio tracks already in room
            close_on_disconnect=False,  # keep session alive
        ),
    )

    logger.info("Agent session started — ready to talk")

    # Keep running until room disconnects
    await disconnected.wait()
    await session.aclose()
    logger.info("Session closed")


if __name__ == "__main__":
    asyncio.run(run_agent())
