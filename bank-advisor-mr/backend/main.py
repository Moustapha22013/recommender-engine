import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from livekit.api import LiveKitAPI, AccessToken, VideoGrants
from dotenv import load_dotenv
from recommender import recommend, to_spoken

load_dotenv()

app = FastAPI(title="Bank Advisor MR — API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Models ───────────────────────────────────────────────────────────────────

class RecommendRequest(BaseModel):
    city: str
    need: str
    history: dict[str, float] = {}  # {bank_name: star_rating}
    top_n: int = 5


class TokenRequest(BaseModel):
    room: str
    user_id: str


# ── Routes ───────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/recommend")
def get_recommendation(req: RecommendRequest):
    recs   = recommend(req.city, req.need, req.history, req.top_n)
    spoken = to_spoken(recs, req.city, req.need, req.history)
    return {"recommendations": recs, "spoken": spoken}


@app.post("/token")
async def get_livekit_token(req: TokenRequest):
    """Generate a LiveKit room token for the frontend."""
    lk_url    = os.getenv("LIVEKIT_URL")
    lk_key    = os.getenv("LIVEKIT_API_KEY")
    lk_secret = os.getenv("LIVEKIT_API_SECRET")

    if not lk_secret or lk_secret == "REPLACE_WITH_YOUR_SECRET_FROM_DASHBOARD":
        raise HTTPException(503, detail={
            "error": "LiveKit API Secret not configured",
            "fix": "Go to cloud.livekit.io → Settings → copy API Secret → add to .env as LIVEKIT_API_SECRET"
        })

    token = (
        AccessToken(lk_key, lk_secret)
        .with_identity(req.user_id)
        .with_name(req.user_id)
        .with_grants(VideoGrants(room_join=True, room=req.room))
    )
    return {"token": token.to_jwt(), "url": lk_url}
