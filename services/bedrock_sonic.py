"""
Helpers to call Amazon Bedrock Nova 2 Sonic directly (speech-to-speech).

These functions assume you will run them inside your Connect-invoked Lambda.
They accept raw audio bytes and return the Bedrock response payload. Adapt the
audio encoding/decoding to match your Connect media streaming format.
"""

import json
import logging
from typing import Any, Dict, Optional

import boto3
from botocore.exceptions import ClientError

from config import Config

logger = logging.getLogger(__name__)


class BedrockSonicClient:
    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.client = boto3.client("bedrock-runtime", region_name=self.config.AWS_REGION)

    def invoke_speech_to_speech(
        self,
        audio_bytes: bytes,
        input_format: str = "audio/pcm",
        sampling_rate: int = 16000,
        model_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Invoke Nova 2 Sonic with audio input and return the parsed response.

        Args:
            audio_bytes: Raw audio input in the format Connect provides.
            input_format: MIME type for the input audio (e.g., audio/pcm).
            sampling_rate: Sample rate of the input audio.
            model_id: Override model ID; defaults to configured BEDROCK_MODEL_ID.
        """
        model = model_id or self.config.BEDROCK_MODEL_ID
        body = {
            "input": {
                "format": input_format,
                "sample_rate": sampling_rate,
                "audio": audio_bytes.decode("latin-1"),  # placeholder encoding; replace with correct binary handling
            },
            "config": {
                "voice": "alloy",
            },
        }
        try:
            response = self.client.invoke_model(
                modelId=model,
                contentType="application/json",
                body=json.dumps(body),
            )
            payload = json.loads(response.get("body", "{}"))
            return payload
        except ClientError as exc:
            logger.exception("Failed to invoke Bedrock Nova 2 Sonic")
            raise exc

