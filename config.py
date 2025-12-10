import os
from dataclasses import dataclass

from dotenv import load_dotenv

# Load environment variables from a .env file if present
load_dotenv()


@dataclass
class Config:
    """
    Central configuration for AWS integrations.

    All values can be overridden via environment variables. Sensible defaults are
    provided for local development.
    """

    AWS_REGION: str = os.getenv("AWS_REGION", "us-east-1")

    # Bedrock
    BEDROCK_MODEL_ID: str = os.getenv("BEDROCK_MODEL_ID", "amazon.nova-2-sonic-v1:0")

    # AWS Connect
    AWS_CONNECT_INSTANCE_ID: str = os.getenv("AWS_CONNECT_INSTANCE_ID", "")
    AWS_CONNECT_CONTACT_FLOW_ID: str = os.getenv("AWS_CONNECT_CONTACT_FLOW_ID", "")
    AWS_CONNECT_SOURCE_PHONE_NUMBER: str = os.getenv("AWS_CONNECT_SOURCE_PHONE_NUMBER", "")
    AWS_CONNECT_QUEUE_ID: str = os.getenv("AWS_CONNECT_QUEUE_ID", "")

    # Lex + Lambda bridge (for Connect orchestration with Nova 2 Sonic)
    LEX_BOT_ID: str = os.getenv("LEX_BOT_ID", "")
    LEX_BOT_ALIAS_ID: str = os.getenv("LEX_BOT_ALIAS_ID", "")
    LEX_BOT_LOCALE_ID: str = os.getenv("LEX_BOT_LOCALE_ID", "en_US")
    LEX_LAMBDA_FUNCTION_NAME: str = os.getenv("LEX_LAMBDA_FUNCTION_NAME", "")

    def validate_connect_config(self) -> None:
        """
        Ensure the critical AWS Connect configuration is present.
        Raises a ValueError with a helpful message if anything is missing.
        """
        missing = []
        if not self.AWS_CONNECT_INSTANCE_ID:
            missing.append("AWS_CONNECT_INSTANCE_ID")
        if not self.AWS_CONNECT_CONTACT_FLOW_ID:
            missing.append("AWS_CONNECT_CONTACT_FLOW_ID")
        if not self.AWS_CONNECT_SOURCE_PHONE_NUMBER:
            missing.append("AWS_CONNECT_SOURCE_PHONE_NUMBER")

        if missing:
            raise ValueError(
                "Missing AWS Connect configuration values: "
                + ", ".join(missing)
                + ". Set them in the environment or .env file."
            )

