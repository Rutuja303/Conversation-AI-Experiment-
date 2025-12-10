"""
AWS Connect integration helpers for the Healthcare Voice Agent.

Provides lightweight wrappers around the AWS Connect API for initiating
outbound calls and transferring contacts to human agents.
"""

import logging
from typing import Any, Dict, Optional

import boto3
from botocore.exceptions import ClientError

from config import Config

logger = logging.getLogger(__name__)


class AWSConnectService:
    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.config.validate_connect_config()
        self.client = boto3.client("connect", region_name=self.config.AWS_REGION)

    def start_outbound_call(
        self,
        destination_phone_number: str,
        attributes: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Start an outbound voice contact via AWS Connect.
        """
        try:
            response = self.client.start_outbound_voice_contact(
                DestinationPhoneNumber=destination_phone_number,
                ContactFlowId=self.config.AWS_CONNECT_CONTACT_FLOW_ID,
                InstanceId=self.config.AWS_CONNECT_INSTANCE_ID,
                SourcePhoneNumber=self.config.AWS_CONNECT_SOURCE_PHONE_NUMBER,
                Attributes=attributes or {},
            )
            logger.info(
                "Started outbound contact via AWS Connect",
                extra={"destination": destination_phone_number, "contact_id": response.get("ContactId")},
            )
            return response
        except ClientError as exc:
            logger.exception("Failed to start outbound contact via AWS Connect")
            raise exc

    def transfer_to_queue(
        self, contact_id: str, queue_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Transfer an active contact to a queue (human agent handoff).
        """
        target_queue = queue_id or self.config.AWS_CONNECT_QUEUE_ID
        if not target_queue:
            raise ValueError("AWS Connect queue ID is required to transfer contact.")

        try:
            response = self.client.transfer_contact(
                ContactId=contact_id,
                InstanceId=self.config.AWS_CONNECT_INSTANCE_ID,
                QueueId=target_queue,
            )
            logger.info(
                "Transferred contact to human queue",
                extra={"contact_id": contact_id, "queue_id": target_queue},
            )
            return response
        except ClientError as exc:
            logger.exception("Failed to transfer contact via AWS Connect")
            raise exc

