"""
Sample Lambda handler for Connect → Lambda → Bedrock Nova 2 Sonic.

Adjust this to your actual Connect event shape and audio encoding. This is a
turn-based (non-streaming) example for clarity.
"""

import base64
import json
import logging
from typing import Any, Dict

from services.bedrock_sonic import BedrockSonicClient

logger = logging.getLogger()
logger.setLevel(logging.INFO)

sonic_client = BedrockSonicClient()


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Expected event (simplified):
    {
      "audio_b64": "<base64-encoded PCM>",
      "sampling_rate": 16000,
      "input_format": "audio/pcm",
      "session": { ... }  # optional session state from Connect
    }

    Returns:
    {
      "audio_b64": "<base64-encoded response audio>",
      "agent_done": false,
      "session": { ... }
    }
    """
    audio_b64 = event.get("audio_b64")
    if not audio_b64:
        return {"error": "missing audio_b64"}

    sampling_rate = event.get("sampling_rate", 16000)
    input_format = event.get("input_format", "audio/pcm")
    session = event.get("session", {})

    audio_bytes = base64.b64decode(audio_b64)

    # Call Bedrock Nova 2 Sonic
    bedrock_response = sonic_client.invoke_speech_to_speech(
        audio_bytes=audio_bytes,
        input_format=input_format,
        sampling_rate=sampling_rate,
    )

    # TODO: adapt to the exact Bedrock response fields once available
    response_audio_bytes = bedrock_response.get("output_audio", b"")
    response_audio_b64 = (
        base64.b64encode(response_audio_bytes).decode("utf-8")
        if isinstance(response_audio_bytes, (bytes, bytearray))
        else ""
    )

    return {
        "audio_b64": response_audio_b64,
        "agent_done": bedrock_response.get("agent_done", False),
        "session": session,
    }

