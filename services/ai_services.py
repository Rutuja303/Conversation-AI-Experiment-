"""
AI Services module for the Healthcare Voice Agent.

This module provides a centralized service factory for AI services
including Text-to-Speech (TTS), Speech-to-Text (STT), and Large Language Model (LLM)
services using the Pipecat framework.
"""

import os
import logging
from typing import Optional
from pipecat.services.aws.tts import AWSPollyTTSService
from pipecat.services.aws.stt import AWSTranscribeSTTService
from pipecat.services.aws.llm import AWSBedrockLLMService
from config import Config

logger = logging.getLogger(__name__)


class AiServices:
    """
    AI Services factory for AWS-based voice and language processing.

    This class provides methods to create and configure AWS AI services
    including Polly TTS, Transcribe STT, and Bedrock LLM services with
    appropriate parameters for the healthcare voice agent.
    """

    def __init__(self):
        """
        Initialize the AI Services factory.

        Sets up AWS region configuration and prepares the service factory
        for creating AI service instances.
        """
        self.config = Config()
        self.AWS_REGION = self.config.AWS_REGION
        self.BEDROCK_MODEL_ID = self.config.BEDROCK_MODEL_ID

    def get_tts(self, voice_id: str = "Joanna") -> AWSPollyTTSService:
        """
        Create and configure AWS Polly Text-to-Speech service.

        Args:
            voice_id: AWS Polly voice identifier (default: 'Joanna')

        Returns:
            AWSPollyTTSService: Configured TTS service instance

        Note:
            Uses the generative engine for high-quality speech synthesis
            suitable for healthcare appointment scheduling conversations.
        """
        tts = AWSPollyTTSService(
            region=self.AWS_REGION,
            voice_id=voice_id,
            params=AWSPollyTTSService.InputParams(engine="generative"),
        )
        return tts

    def get_stt(self, language_code: str = "en-US") -> AWSTranscribeSTTService:
        """
        Create and configure AWS Transcribe Speech-to-Text service.

        Args:
            language_code: Language code for speech recognition (default: 'en-US')

        Returns:
            AWSTranscribeSTTService: Configured STT service instance

        Note:
            Configured for real-time speech recognition with support for
            healthcare terminology and patient conversation patterns.
        """
        logger.info(f"Creating AWS Transcribe STT service with region={self.AWS_REGION}, language_code={language_code}")
        stt = AWSTranscribeSTTService(
            region=self.AWS_REGION,
            language_code=language_code
        )
        logger.info(f"AWS Transcribe STT service created successfully")
        return stt

    def get_llm(
        self, model_id: Optional[str] = None
    ) -> AWSBedrockLLMService:
        """
        Create and configure AWS Bedrock Large Language Model service.

        Args:
            model_id: Bedrock model identifier (default: Claude 3 Haiku)

        Returns:
            AWSBedrockLLMService: Configured LLM service instance

        Note:
            Configured with optimized parameters for healthcare conversations:
            - Temperature: 0.7 for conversational variety
            - Max tokens: 150 for concise voice responses
            - Latency: optimized for real-time interactions
        """
        selected_model = model_id or self.BEDROCK_MODEL_ID
        logger.info(
            "Creating AWS Bedrock LLM service",
            extra={"region": self.AWS_REGION, "model": selected_model},
        )
        llm = AWSBedrockLLMService(
            aws_region=self.AWS_REGION,
            model=selected_model,
            params=AWSBedrockLLMService.InputParams(
                temperature=0.7,
                max_tokens=150,
            ),
        )
        return llm


# Global services instance
ai_services = AiServices()