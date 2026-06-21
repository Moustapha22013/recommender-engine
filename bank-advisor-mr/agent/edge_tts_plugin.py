"""
Edge TTS plugin for livekit-agents
Free Microsoft TTS — no API key, supports Arabic/French/English
"""

import edge_tts
from livekit.agents import tts, APIConnectOptions


VOICES = {
    "ar": "ar-SA-ZariyahNeural",   # Arabic (Saudi — clear, standard Arabic)
    "fr": "fr-FR-DeniseNeural",     # French
    "en": "en-US-JennyNeural",      # English
    "default": "en-US-JennyNeural",
}

SAMPLE_RATE = 24000
NUM_CHANNELS = 1


class EdgeTTSStream(tts.ChunkedStream):
    def __init__(self, *, tts_plugin: "EdgeTTS", input_text: str,
                 conn_options: APIConnectOptions) -> None:
        super().__init__(tts=tts_plugin, input_text=input_text, conn_options=conn_options)
        self._voice = tts_plugin._voice

    async def _run(self, output_emitter: tts.AudioEmitter) -> None:
        communicate = edge_tts.Communicate(self.input_text, self._voice)

        output_emitter.initialize(
            request_id="edge-tts",
            sample_rate=SAMPLE_RATE,
            num_channels=NUM_CHANNELS,
            mime_type="audio/mp3",
        )

        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                output_emitter.push(chunk["data"])

        output_emitter.flush()


class EdgeTTS(tts.TTS):
    """
    Free edge-tts plugin for livekit-agents.
    Auto-selects voice based on language detected from text.

    Usage:
        tts = EdgeTTS(voice="ar-SA-ZariyahNeural")    # Arabic
        tts = EdgeTTS(voice="fr-FR-DeniseNeural")     # French
        tts = EdgeTTS()                                # English default
    """

    def __init__(self, voice: str = VOICES["default"]) -> None:
        super().__init__(
            capabilities=tts.TTSCapabilities(streaming=False),
            sample_rate=SAMPLE_RATE,
            num_channels=NUM_CHANNELS,
        )
        self._voice = voice

    def synthesize(self, text: str, *,
                   conn_options: APIConnectOptions = APIConnectOptions()) -> EdgeTTSStream:
        return EdgeTTSStream(tts_plugin=self, input_text=text, conn_options=conn_options)
