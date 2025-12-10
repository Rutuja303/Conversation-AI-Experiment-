"""
Lex ↔ Lambda bridge helpers for Connect + Nova 2 Sonic.

This client invokes a Lambda function that, in turn, calls Amazon Bedrock
(e.g., Nova 2 Sonic via InvokeModel or a Bedrock Agent via InvokeAgent).
Lex uses the Lambda response to drive the next conversational turn inside
an Amazon Connect contact flow.
"""

import json
import logging
from typing import Any, Dict, Optional

import boto3
from botocore.exceptions import ClientError

from config import Config

logger = logging.getLogger(__name__)


class LexLambdaBridge:
    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        if not self.config.LEX_LAMBDA_FUNCTION_NAME:
            raise ValueError("LEX_LAMBDA_FUNCTION_NAME is required to invoke the Bedrock bridge Lambda.")
        self.client = boto3.client("lambda", region_name=self.config.AWS_REGION)

    def invoke(
        self,
        user_input: str,
        session_attributes: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Invoke the Lambda bridge with Lex user input and session state.
        The Lambda should call Bedrock (Nova 2 Sonic) and return:
            {
              "messages": [ { "contentType": "PlainText", "content": "..." }, ... ],
              "sessionAttributes": { ... },
              "agent_done": bool
            }
        """
        payload = {
            "user_input": user_input,
            "sessionAttributes": session_attributes or {},
            "metadata": metadata or {},
        }
        try:
            response = self.client.invoke(
                FunctionName=self.config.LEX_LAMBDA_FUNCTION_NAME,
                InvocationType="RequestResponse",
                Payload=json.dumps(payload),
            )
            body = response.get("Payload")
            if body is None:
                raise RuntimeError("Lambda invoke returned no payload")
            parsed = json.loads(body.read().decode("utf-8"))
            logger.info("Lambda bridge response received", extra={"keys": list(parsed.keys())})
            return parsed
        except ClientError as exc:
            logger.exception("Failed to invoke Lex bridge Lambda")
            raise exc

