"""
Handler implementations for Pipecat flow functions.

These handlers are intentionally lightweight placeholders that integrate with
AWS Connect where applicable and update in-memory state to keep the flow
moving. Replace the stubbed business logic with real back-end calls as
needed for your environment.
"""

import logging
from typing import Any, Dict, Optional

from services.aws_connect import AWSConnectService
from services.ai_services import ai_services
from services.lex_lambda_bridge import LexLambdaBridge

logger = logging.getLogger(__name__)

# Basic in-memory state store used for this prototype flow
flow_state: Dict[str, Any] = {}

# Initialize AWS Connect client once
connect_service = AWSConnectService()
# Initialize Lex-Lambda bridge for Bedrock (Nova 2 Sonic) handoff
lex_bridge = LexLambdaBridge()


def verify_patient_identity_handler(first_name: str, last_name: str, date_of_birth: str, **kwargs) -> Dict[str, Any]:
    logger.info("Verifying patient identity", extra={"first_name": first_name, "last_name": last_name, "dob": date_of_birth})
    flow_state["patient"] = {"first_name": first_name, "last_name": last_name, "date_of_birth": date_of_birth}
    return {"status": "verified", "patient_id": f"{first_name.lower()}-{last_name.lower()}-stub"}


def create_patient_record_handler(first_name: str, last_name: str, date_of_birth: str, phone_number: Optional[str] = None, **kwargs) -> Dict[str, Any]:
    logger.info("Creating patient record", extra={"first_name": first_name, "last_name": last_name, "dob": date_of_birth, "phone": phone_number})
    flow_state["patient"] = {"first_name": first_name, "last_name": last_name, "date_of_birth": date_of_birth, "phone_number": phone_number}
    return {"status": "created", "patient_id": f"{first_name.lower()}-{last_name.lower()}-new"}


def check_insurance_handler(
    primary_insurance_name: str,
    primary_insurance_subscriber_id: str,
    secondary_insurance_name: str = "",
    secondary_insurance_subscriber_id: str = "",
    **kwargs,
) -> Dict[str, Any]:
    logger.info(
        "Checking insurance",
        extra={
            "primary_name": primary_insurance_name,
            "primary_id": primary_insurance_subscriber_id,
            "secondary_name": secondary_insurance_name,
            "secondary_id": secondary_insurance_subscriber_id,
        },
    )
    flow_state["insurance_info"] = {
        "primaryInsuranceName": primary_insurance_name,
        "primaryInsuranceSubscriberID": primary_insurance_subscriber_id,
        "secondaryInsuranceName": secondary_insurance_name,
        "secondaryInsuranceSubscriberID": secondary_insurance_subscriber_id,
    }
    return {"status": "validated", "is_existing": True}


def update_patient_insurance_handler(
    primary_insurance_name: str,
    primary_insurance_subscriber_id: str,
    secondary_insurance_name: str = "",
    secondary_insurance_subscriber_id: str = "",
    **kwargs,
) -> Dict[str, Any]:
    logger.info(
        "Updating patient insurance",
        extra={
            "primary_name": primary_insurance_name,
            "primary_id": primary_insurance_subscriber_id,
            "secondary_name": secondary_insurance_name,
            "secondary_id": secondary_insurance_subscriber_id,
        },
    )
    flow_state["insurance_info"] = {
        "primaryInsuranceName": primary_insurance_name,
        "primaryInsuranceSubscriberID": primary_insurance_subscriber_id,
        "secondaryInsuranceName": secondary_insurance_name,
        "secondaryInsuranceSubscriberID": secondary_insurance_subscriber_id,
    }
    return {"status": "updated"}


def check_slot_availability_handler(appointment_date: str, appointment_time: str, appointment_end_date: str = "", appointment_end_time: str = "", **kwargs) -> Dict[str, Any]:
    logger.info("Checking slot availability", extra={"start_date": appointment_date, "start_time": appointment_time, "end_date": appointment_end_date, "end_time": appointment_end_time})
    available_slots = [
        {"date": appointment_date, "time": appointment_time},
        {"date": appointment_date, "time": "14:00"},
        {"date": appointment_date, "time": "16:00"},
    ]
    flow_state["available_slots"] = available_slots
    return {"status": "available", "slots": available_slots}


def confirm_slot_selection_handler(appointment_date: str, appointment_time: str, **kwargs) -> Dict[str, Any]:
    logger.info("Confirming slot selection", extra={"date": appointment_date, "time": appointment_time})
    flow_state["selected_slot"] = {"date": appointment_date, "time": appointment_time}
    return {"status": "confirmed", "slot": flow_state["selected_slot"]}


def book_appointment_handler(**kwargs) -> Dict[str, Any]:
    slot = flow_state.get("selected_slot") or {}
    patient = flow_state.get("patient") or {}
    logger.info("Booking appointment", extra={"slot": slot, "patient": patient})
    confirmation_id = f"{slot.get('date','unknown')}-{slot.get('time','unknown')}"
    flow_state["booking"] = {"confirmation_id": confirmation_id, "slot": slot, "patient": patient}
    return {"status": "booked", "confirmation_id": confirmation_id}


def transfer_to_human_handler(transfer_reason: str, contact_id: Optional[str] = None, **kwargs) -> Dict[str, Any]:
    logger.info("Transferring to human agent", extra={"reason": transfer_reason, "contact_id": contact_id})
    if contact_id:
        response = connect_service.transfer_to_queue(contact_id=contact_id)
        return {"status": "transferred", "connect_response": response}
    return {"status": "queued", "reason": transfer_reason}


def handle_off_topic_handler(user_query: str, **kwargs) -> Dict[str, Any]:
    logger.info("Handling off-topic query", extra={"query": user_query})
    return {"status": "off_topic", "message": "Transferred to human for further assistance."}


def save_appointment_reason_handler(appointment_reason: str, **kwargs) -> Dict[str, Any]:
    logger.info("Saving appointment reason", extra={"reason": appointment_reason})
    flow_state["appointment_reason"] = appointment_reason
    return {"status": "saved", "reason": appointment_reason}


def invoke_bedrock_via_lex_bridge_handler(user_input: str, **kwargs) -> Dict[str, Any]:
    """
    Use Lex + Lambda to reach Bedrock Nova 2 Sonic and return the response payload.
    """
    logger.info("Invoking Lex bridge for Bedrock", extra={"user_input": user_input})
    session_attributes = flow_state.get("lex_session_attributes", {})
    response = lex_bridge.invoke(user_input=user_input, session_attributes=session_attributes)
    # Persist updated session attributes for future turns
    if "sessionAttributes" in response:
        flow_state["lex_session_attributes"] = response["sessionAttributes"]
    return {
        "status": "ok",
        "messages": response.get("messages", []),
        "agent_done": response.get("agent_done", False),
    }


def end_call_handler(**kwargs) -> Dict[str, Any]:
    logger.info("Ending call")
    return {"status": "ended"}


def setup_flow_handlers() -> Dict[str, Any]:
    """
    Export handlers for easy registration.
    """
    return {
        "verify_patient_identity": verify_patient_identity_handler,
        "create_patient_record": create_patient_record_handler,
        "check_insurance": check_insurance_handler,
        "update_patient_insurance": update_patient_insurance_handler,
        "check_slot_availability": check_slot_availability_handler,
        "confirm_slot_selection": confirm_slot_selection_handler,
        "book_appointment": book_appointment_handler,
        "transfer_to_human": transfer_to_human_handler,
        "handle_off_topic_query": handle_off_topic_handler,
        "save_appointment_reason": save_appointment_reason_handler,
        "end_call": end_call_handler,
        "invoke_bedrock_via_lex_bridge": invoke_bedrock_via_lex_bridge_handler,
    }

