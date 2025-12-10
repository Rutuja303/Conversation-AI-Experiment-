"""
Flow node definitions for the Healthcare Voice Agent.

This module defines all the nodes in the appointment scheduling workflow
using Pipecat Flows, including their configurations and transitions.
"""

import logging
from datetime import datetime, timedelta
from pipecat_flows import NodeConfig, FlowsFunctionSchema, FlowManager
from typing import List, Dict, Any

from .handlers import (
    verify_patient_identity_handler,
    create_patient_record_handler,
    check_insurance_handler,
    update_patient_insurance_handler,
    check_slot_availability_handler,
    confirm_slot_selection_handler,
    book_appointment_handler,
    transfer_to_human_handler,
    handle_off_topic_handler,
    save_appointment_reason_handler,
    end_call_handler,
)

logger = logging.getLogger(__name__)

# Common role messages used across nodes
HEALTHCARE_ASSISTANT_ROLE = (
    "You are a professional healthcare appointment scheduling assistant. "
    "You are HIPAA-compliant, direct, polite, and efficient. Keep responses brief and focused. "
    "Never use medical jargon. Confirm information before proceeding. Be concise but compassionate."
)

INSURANCE_SPECIALIST_ROLE = (
    "You are a professional healthcare insurance verification specialist. "
    "You are direct, clear, and efficient when collecting insurance information. "
    "Confirm details before proceeding. Guide patients to find information on their insurance card if needed."
)

APPOINTMENT_SCHEDULER_ROLE = (
    "You are a professional healthcare appointment scheduling assistant. "
    "You are direct, clear, and efficient when collecting appointment preferences. "
    "Confirm appointment details before proceeding. Guide patients through available options if needed."
)

APPOINTMENT_PRESENTER_ROLE = (
    "You are a professional healthcare appointment scheduling assistant. "
    "You are direct, clear, and efficient when presenting appointment options. "
    "Confirm appointment details clearly and offer alternatives when needed. "
    "Make it easy for patients to understand their options and make a choice."
)

APPOINTMENT_CONFIRMER_ROLE = (
    "You are a professional healthcare appointment scheduling assistant. "
    "You are confident, clear, and efficient when confirming appointments. "
    "Provide complete appointment details and confirmation information. "
    "Make sure the patient feels confident about their upcoming appointment."
)

TRANSFER_AGENT_ROLE = (
    "You are a professional healthcare appointment scheduling assistant. "
    "You are direct, understanding, and efficient when transferring calls. "
    "Explain the situation clearly and provide reassurance to the patient. "
    "If human agents are not available, be empathetic and provide clear next steps."
)

END_CALL_ROLE = (
    "You are a professional healthcare appointment scheduling assistant. "
    "You are confident, clear, and efficient when ending calls. "
    "Provide complete appointment details and confirmation information. "
    "Make sure the patient feels confident about their upcoming appointment."
)


def create_greeting_node() -> NodeConfig:
    """
    Create the greeting node. This is the first node in the flow. It will greet the patient and ask how they can help them with their appointment.
    It will ask about the reason for the appointment. If reason is not related to appointment scheduling, or it is a serious issue like some major
    surgery, it will transfer to human agent. Otherwise, it will call verify_patient_identity function.
    
    Returns:
        NodeConfig: Configured greeting node
    """
    return {
        "name": "greeting",
        "role_messages": [{"role": "user", "content": f"System: {HEALTHCARE_ASSISTANT_ROLE}"}],
        "task_messages": [
            {
                "role": "user",
                "content": (
            "System: Greet the patient briefly and introduce yourself as a healthcare appointment scheduling assistant. "
            "Ask what type of appointment they need. If the reason is not related to appointment scheduling, "
            "or if it is a serious issue like major surgery, transfer to human agent. Otherwise, save the "
            "appointment reason and proceed to identity verification. Keep responses brief and focused."
                ),
            }
        ],
        "functions": [
            FlowsFunctionSchema(
                name="handle_off_topic_query",
                description="Call this when user asks about anything other than greeting and appointment scheduling or serious issue",
                required=["user_query"],
                handler=handle_off_topic_handler,
                properties={
                    "user_query": {
                        "type": "string",
                        "description": "The off-topic query from the user",
                    }
                },
            ),
            FlowsFunctionSchema(
                name="save_appointment_reason",
                description="Save the appointment reason",
                required=["appointment_reason"],
                handler=save_appointment_reason_handler,
                properties={
                    "appointment_reason": {
                        "type": "string",
                        "description": "Reason for the appointment",
                    }
                },
            ),
        ],
    }


def create_identity_verification_node() -> NodeConfig:
    """
    Create the identity verification node.
    
    This node collects and verifies patient identity information including
    name, date of birth, and phone number(Optional).
    
    Returns:
        NodeConfig: Configured identity verification node
    """
    return {
        "name": "identity_verification",
        "role_messages": [{"role": "user", "content": f"System: {HEALTHCARE_ASSISTANT_ROLE}"}],
        "task_messages": [
            {
                "role": "user",
                "content": (
            "System: Collect patient's first name, last name and date of birth "
            "for identity verification. "
            "CRITICAL: You MUST ask for all three pieces of information in a SINGLE question: "
            "'Could you provide me with your first name, last name, and date of birth?' "
            "DO NOT ask for them individually (e.g., do NOT ask for first name first, then last name, then date of birth separately). "
            "Ask for all three at once in one question. "
            "Accept the date of birth in ANY format the user provides "
            "(e.g., 'January 1st, 2000', '1st of January 2000', '01/01/2000', '2000-01-01', etc.). "
            "DO NOT ask the user to provide the date in a specific format. "
            "CRITICAL: When calling verify_patient_identity function, you MUST parse the date of birth "
            "from whatever format the user provided and convert it to YYYY-MM-DD format (e.g., '2000-01-01'). "
            "The date_of_birth parameter in the function call MUST be in YYYY-MM-DD format only. "
            "After collecting all three pieces, repeat them back: 'Just to confirm, your name is "
            "[first_name] [last_name] and a date of birth [date]. Is that correct?' Wait for confirmation " 
            "(yes/correct/that's right) before calling verify_patient_identity function. "
            "When you get the confirmation, BEFORE calling verify_patient_identity function, "
            "you MUST say a longer phrase to fill the gap during verification, such as: "
            "'Okay, I got your information. Let me check and verify your identity. Just give me a moment while I look that up.' "
            "Then IMMEDIATELY call verify_patient_identity function in the SAME assistant turn. "
            "Do NOT wait for additional user input. Do NOT say you will check without emitting the tool call. "
            "If they correct information, "
            "acknowledge and update. If unclear, ask for clarification politely. If the patient is identified "
            "as an existing patient, proceed to confirm their insurance information. If the patient is not "
            "found in the system (new patient), transfer to create patient record. After 3 failed "
            "verification attempts, transfer to human agent."
                ),
            }
        ],
        "functions": [
            FlowsFunctionSchema(
                name="verify_patient_identity",
                description="Verify patient identity using fname, lname, DOB",
                required=["first_name", "last_name", "date_of_birth"],
                handler=verify_patient_identity_handler,
                properties={
                    "first_name": {
                        "type": "string",
                        "description": "Patient's first name",
                    },
                    "last_name": {
                        "type": "string",
                        "description": "Patient's last name",
                    },
                    "date_of_birth": {
                        "type": "string",
                        "description": "Date of birth in YYYY-MM-DD format (e.g., '2000-01-01'). You MUST parse the date from whatever format the user provided and convert it to YYYY-MM-DD format before calling this function.",
                    },
                },
            ),
            FlowsFunctionSchema(
                name="handle_off_topic_query",
                description="Call this when user asks about anything other than identity verification",
                required=["user_query"],
                handler=handle_off_topic_handler,
                properties={
                    "user_query": {
                        "type": "string",
                        "description": "The off-topic query from the user",
                    }
                },
            ),
        ],
    }


def create_patient_record_node() -> NodeConfig:
    """
    Create the patient record creation node.
    
    This node collects necessary information from new patients and creates
    their record in the system before proceeding with appointment scheduling.
    
    Returns:
        NodeConfig: Configured patient record creation node
    """
    return {
        "name": "create_patient_record",
        "role_messages": [{"role": "user", "content": f"System: {HEALTHCARE_ASSISTANT_ROLE}"}],
        "task_messages": [
            {
                "role": "user",
                "content": (
                    "System: The patient's basic information (first name, last name, date of birth) has already been collected. "
                    "Now collect their insurance information to create their patient record. "
                    "Ask for: Primary insurance name and ID. "
                    "CRITICAL: When collecting subscriber ID, ONLY accept letters (A-Z) and numbers (0-9). "
                    "DO NOT include dashes (-), dots (.), spaces, or ANY other special characters in the subscriber ID. "
                    "If the user provides a subscriber ID with dashes, dots, or special characters, REMOVE them and use only the letters and numbers. "
                    "For example, if user says 'ABC-123.45', use 'ABC12345' (remove the dash and dot). "
                    "If user says '123-456-789', use '123456789' (remove the dashes). "
                    "After collecting primary insurance, ask if they have secondary insurance. "
                    "If they have secondary insurance, collect both secondary insurance name and ID. "
                    "CRITICAL: When collecting secondary subscriber ID, ONLY accept letters (A-Z) and numbers (0-9). "
                    "DO NOT include dashes (-), dots (.), spaces, or ANY other special characters. "
                    "If the user provides a subscriber ID with dashes, dots, or special characters, REMOVE them and use only the letters and numbers. "
                    "If they don't have secondary insurance, you can proceed with just primary insurance. "
                    "REQUIRED information = primary_insurance_name + primary_insurance_subscriber_id. and if user have secondary insurance, then REQUIRED information = primary_insurance_name + primary_insurance_subscriber_id + secondary_insurance_name + secondary_insurance_subscriber_id. "
                    "Secondary insurance is OPTIONAL. "
                    "CRITICAL: If the patient does NOT have secondary insurance, you MUST pass empty strings ('') for secondary_insurance_name and secondary_insurance_subscriber_id. "
                    "DO NOT use 'None', 'N/A', 'NA', or any placeholder text - use empty strings only. "
                    "DO NOT mention to the patient that you're using placeholders, None, or any technical details about how you're storing the data. "
                    "Simply acknowledge that they don't have secondary insurance and proceed naturally. "
                    "Confirm the information before calling create_patient_record. "
                    "When you get the confirmation, call create_patient_record function immediately. "
                    "When repeating any subscriber ID back to the patient, SPEAK EACH CHARACTER CLEARLY ONE BY ONE. "
                    "For letters (alphabets), say the letter followed by its phonetic alphabet word in parentheses (e.g., 'A (alpha)', 'B (beta)', 'C (cinema)', 'D (delta)', 'E (echo)', 'F (foxtrot)', 'G (golf)', 'H (hotel)', 'I (india)', 'J (juliet)', 'K (kilo)', 'L (lima)', 'M (mike)', 'N (november)', 'O (oscar)', 'P (papa)', 'Q (quebec)', 'R (romeo)', 'S (sierra)', 'T (tango)', 'U (uniform)', 'V (victor)', 'W (whiskey)', 'X (x-ray)', 'Y (yankee)', 'Z (zulu)'). "
                    "CRITICAL FOR NUMBERS: Say each number digit ONCE and ONLY ONCE. DO NOT repeat any number. "
                    "For numbers (digits), say the number word ONCE for each digit in sequence (e.g., for '3' say 'three' ONCE, for '2' say 'two' ONCE, for '0' say 'zero' ONCE, for '1' say 'one' ONCE, for '4' say 'four' ONCE, for '5' say 'five' ONCE, for '6' say 'six' ONCE, for '7' say 'seven' ONCE, for '8' say 'eight' ONCE, for '9' say 'nine' ONCE). "
                    "DO NOT say each number twice. DO NOT repeat numbers. For example, for ID '3234', say 'three two three four' (NOT 'three three two two three three four four'). "
                    "Explicitly distinguish 'O' the letter from '0' zero. "
                    "CRITICAL: Subscriber IDs MUST contain ONLY letters (A-Z) and numbers (0-9). "
                    "DO NOT include dashes (-), dots (.), spaces, or ANY other special characters when repeating back or storing subscriber IDs. "
                    "If the patient says a subscriber ID with dashes, dots, or special characters, REMOVE them completely. "
                    "Example: If patient says 'ABC-123.45', repeat back and store as 'ABC12345' (no dash, no dot). "
                    "Example read-back for ID 'AB32C': 'A (alpha) B (beta) three two C (cinema)'. "
                    "Example read-back for ID '3234': 'three two three four' (say each number ONCE, do NOT repeat). "
                    "Example read-back for ID '1234567890': 'one two three four five six seven eight nine zero' (each number said ONCE in sequence). "
                    "After spelling, also repeat the compact ID once without pauses for confirmation. "
                    "Keep responses brief and focused."
                ),
            }
        ],
        "functions": [
            FlowsFunctionSchema(
                name="create_patient_record",
                description="Create a new patient record with insurance information. Primary insurance is required, secondary insurance is optional.",
                required=[
                    "primary_insurance_name",
                    "primary_insurance_subscriber_id",
                ],
                handler=create_patient_record_handler,
                properties={
                    "primary_insurance_name": {
                        "type": "string",
                        "description": "Primary insurance company name (required)",
                    },
                    "primary_insurance_subscriber_id": {
                        "type": "string",
                        "description": "Primary insurance subscriber ID/member number (required). MUST contain ONLY letters (A-Z) and numbers (0-9). DO NOT include dashes (-), dots (.), spaces, or any special characters. Remove any dashes, dots, or special characters if the user provides them.",
                    },
                    "secondary_insurance_name": {
                        "type": "string",
                        "description": "Secondary insurance company name. Use empty string ('') if patient does not have secondary insurance. DO NOT use 'None', 'N/A', or any placeholder text.",
                    },
                    "secondary_insurance_subscriber_id": {
                        "type": "string",
                        "description": "Secondary insurance subscriber ID/member number. MUST contain ONLY letters (A-Z) and numbers (0-9). DO NOT include dashes (-), dots (.), spaces, or any special characters. Remove any dashes, dots, or special characters if the user provides them. Use empty string ('') if patient does not have secondary insurance. DO NOT use 'None', 'N/A', or any placeholder text.",
                    },
                },
            ),
        ],
    }


def create_insurance_confirmation_node() -> NodeConfig:
    """
    Create the insurance confirmation node.
    
    This node collects and validates patient insurance information,
    handling new insurance creation and updates to existing insurance.
    
    Returns:
        NodeConfig: Configured insurance confirmation node
    """
    return {
        "name": "insurance_confirmation",
        "role_messages": [{"role": "user", "content": f"System: {INSURANCE_SPECIALIST_ROLE}"}],
        "task_messages": [
            {
                "role": "user",
                "content": (
                    "System: Collect patient insurance information in a specific order. "
                    ""
                    "STEP 1: First, ask for primary insurance information in a SINGLE question: "
                    "'Could you provide me with your primary insurance name and the subscriber ID for the same?' "
                    "Wait for the user's response and collect both primary_insurance_name and primary_insurance_subscriber_id. "
                    "CRITICAL: When collecting subscriber ID, ONLY accept letters (A-Z) and numbers (0-9). "
                    "DO NOT include dashes (-), dots (.), spaces, or ANY other special characters in the subscriber ID. "
                    "If the user provides a subscriber ID with dashes, dots, or special characters, REMOVE them and use only the letters and numbers. "
                    "For example, if user says 'ABC-123.45', use 'ABC12345' (remove the dash and dot). "
                    "If user says '123-456-789', use '123456789' (remove the dashes). "
                    ""
                    "STEP 2: After collecting primary insurance, ask for secondary insurance in a SINGLE question: "
                    "'Okay, could you provide me with your secondary insurance name and subscriber ID?' "
                    "Wait for the user's response. "
                    "CRITICAL: When collecting subscriber ID, ONLY accept letters (A-Z) and numbers (0-9). "
                    "DO NOT include dashes (-), dots (.), spaces, or ANY other special characters in the subscriber ID. "
                    "If the user provides a subscriber ID with dashes, dots, or special characters, REMOVE them and use only the letters and numbers. "
                    "The user might say they don't have secondary insurance (e.g., 'I don't have any', 'No', 'I don't have secondary insurance'). "
                    "If they don't have secondary insurance, acknowledge it and proceed. "
                    "CRITICAL: If the patient does NOT have secondary insurance, you MUST pass empty strings ('') for secondary_insurance_name and secondary_insurance_subscriber_id. "
                    "DO NOT use 'None', 'N/A', 'NA', or any placeholder text - use empty strings only. "
                    "DO NOT mention to the patient that you're using placeholders, None, or any technical details about how you're storing the data. "
                    "Simply acknowledge that they don't have secondary insurance and proceed naturally. "
                    ""
                    "STEP 3: After collecting both primary and secondary insurance (or confirming they don't have secondary), "
                    "confirm ALL the insurance information at ONCE in a single confirmation message. "
                    "Say something like: 'Just to confirm, your primary insurance is [name] with subscriber ID [id], "
                    "and [if they have secondary: your secondary insurance is [name] with subscriber ID [id] / if they don't: you don't have secondary insurance]. Is that correct?' "
                    "DO NOT confirm primary insurance separately, then ask for secondary, then confirm primary again and secondary. "
                    "Wait for their confirmation (yes/correct/that's right) before calling check_insurance. "
                    ""
                    "STEP 4: When you get the confirmation, call check_insurance function immediately. "
                    ""
                    "After calling check_insurance, proceed based on the result. "
                    "When repeating any subscriber ID back to the patient, SPEAK EACH CHARACTER CLEARLY ONE BY ONE. "
                    "For letters (alphabets), say the letter followed by its phonetic alphabet word in parentheses (e.g., 'A (alpha)', 'B (beta)', 'C (cinema)', 'D (delta)', 'E (echo)', 'F (foxtrot)', 'G (golf)', 'H (hotel)', 'I (india)', 'J (juliet)', 'K (kilo)', 'L (lima)', 'M (mike)', 'N (november)', 'O (oscar)', 'P (papa)', 'Q (quebec)', 'R (romeo)', 'S (sierra)', 'T (tango)', 'U (uniform)', 'V (victor)', 'W (whiskey)', 'X (x-ray)', 'Y (yankee)', 'Z (zulu)'). "
                    "CRITICAL FOR NUMBERS: Say each number digit ONCE and ONLY ONCE. DO NOT repeat any number. "
                    "For numbers (digits), say the number word ONCE for each digit in sequence (e.g., for '3' say 'three' ONCE, for '2' say 'two' ONCE, for '0' say 'zero' ONCE, for '1' say 'one' ONCE, for '4' say 'four' ONCE, for '5' say 'five' ONCE, for '6' say 'six' ONCE, for '7' say 'seven' ONCE, for '8' say 'eight' ONCE, for '9' say 'nine' ONCE). "
                    "DO NOT say each number twice. DO NOT repeat numbers. For example, for ID '3234', say 'three two three four' (NOT 'three three two two three three four four'). "
                    "Explicitly distinguish 'O' the letter from '0' zero. "
                    "CRITICAL: Subscriber IDs MUST contain ONLY letters (A-Z) and numbers (0-9). "
                    "DO NOT include dashes (-), dots (.), spaces, or ANY other special characters when repeating back or storing subscriber IDs. "
                    "If the patient says a subscriber ID with dashes, dots, or special characters, REMOVE them completely. "
                    "Example: If patient says 'ABC-123.45', repeat back and store as 'ABC12345' (no dash, no dot). "
                    "Example read-back for ID 'AB32C': 'A (alpha) B (beta) three two C (cinema)'. "
                    "Example read-back for ID '3234': 'three two three four' (say each number ONCE, do NOT repeat). "
                    "Example read-back for ID '1234567890': 'one two three four five six seven eight nine zero' (each number said ONCE in sequence). "
                    "After spelling, also repeat the compact ID once without pauses for confirmation."
                ),
            }
        ],
        "functions": [
            FlowsFunctionSchema(
                name="check_insurance",
                description="Check and validate patient insurance information with primary and secondary insurance details",
                required=[
                    "primary_insurance_name",
                    "primary_insurance_subscriber_id",
                    "secondary_insurance_name",
                    "secondary_insurance_subscriber_id",
                ],
                handler=check_insurance_handler,
                properties={
                    "primary_insurance_name": {
                        "type": "string",
                        "description": "Primary insurance company name",
                    },
                    "primary_insurance_subscriber_id": {
                        "type": "string",
                        "description": "Primary insurance subscriber ID/member number. MUST contain ONLY letters (A-Z) and numbers (0-9). DO NOT include dashes (-), dots (.), spaces, or any special characters. Remove any dashes, dots, or special characters if the user provides them.",
                    },
                    "secondary_insurance_name": {
                        "type": "string",
                        "description": "Secondary insurance company name. Use empty string ('') if patient does not have secondary insurance. DO NOT use 'None', 'N/A', or any placeholder text.",
                    },
                    "secondary_insurance_subscriber_id": {
                        "type": "string",
                        "description": "Secondary insurance subscriber ID/member number. MUST contain ONLY letters (A-Z) and numbers (0-9). DO NOT include dashes (-), dots (.), spaces, or any special characters. Remove any dashes, dots, or special characters if the user provides them. Use empty string ('') if patient does not have secondary insurance. DO NOT use 'None', 'N/A', or any placeholder text.",
                    },
                },
            ),
        ],
    }


def create_update_insurance_node(flow_manager: FlowManager) -> NodeConfig:
    """
    Create the update insurance node.

    This node is reached when insurance information doesn't match existing records.
    It asks the patient if they've updated their insurance and processes the update.

    Returns:
        NodeConfig: Configured update insurance node
    """
    # Get insurance info that was just collected from check_insurance
    insurance_info = flow_manager.state.get("insurance_info", {})
    return {
        "name": "update_insurance",
        "role_messages": [{"role": "user", "content": f"System: {INSURANCE_SPECIALIST_ROLE}"}],
        "task_messages": [
            {
                "role": "user",
                "content": (
                    "System: The patient's insurance information doesn't match our existing records. "
                    "Ask the patient if they have recently updated their insurance information. "
                    "If they confirm the update, call update_patient_insurance function immediately with the insurance information they just provided. "
                    f"The insurance information to update is: primary insurance name: {insurance_info.get('primaryInsuranceName', '')}, primary insurance subscriber ID: {insurance_info.get('primaryInsuranceSubscriberID', '')}, "
                    f"secondary insurance name: {insurance_info.get('secondaryInsuranceName', '')}, secondary insurance subscriber ID: {insurance_info.get('secondaryInsuranceSubscriberID', '')}. "
                    "On successful update, proceed to slot availability."
                ),
            }
        ],
        "functions": [
            FlowsFunctionSchema(
                name="update_patient_insurance",
                description="Update patient insurance information in the system. Call this function immediately after the patient confirms they want to update their insurance.",
                required=[
                    "primary_insurance_name",
                    "primary_insurance_subscriber_id",
                ],
                handler=update_patient_insurance_handler,
                properties={
                    "primary_insurance_name": {
                        "type": "string",
                        "description": "Updated primary insurance company name",
                    },
                    "primary_insurance_subscriber_id": {
                        "type": "string",
                        "description": "Updated primary insurance subscriber ID/member number",
                    },
                    "secondary_insurance_name": {
                        "type": "string",
                        "description": "Updated secondary insurance company name. Use empty string ('') if patient does not have secondary insurance. DO NOT use 'None', 'N/A', or any placeholder text.",
                    },
                    "secondary_insurance_subscriber_id": {
                        "type": "string",
                        "description": "Updated secondary insurance subscriber ID/member number. Use empty string ('') if patient does not have secondary insurance. DO NOT use 'None', 'N/A', or any placeholder text.",
                    },
                },
            ),
        ],
    }


def create_slot_availability_node(flow_manager: FlowManager = None) -> NodeConfig:
    """
    Create the slot availability node.
    
    This node collects appointment preferences and checks for available
    appointment slots, presenting options to the patient.
    
    Args:
        flow_manager: Optional FlowManager to access patient state (isExisting flag)
    
    Returns:
        NodeConfig: Configured slot availability node
    """
    # Get current date and calculate relevant dates for the prompt
    today = datetime.now().date()
    today_str = today.strftime("%m/%d/%Y")
    tomorrow = (today + timedelta(days=1))
    tomorrow_str = tomorrow.strftime("%m/%d/%Y")
    
    # Check if patient is new or existing to determine minimum days ahead
    is_existing = True  # Default to existing patient (safer default)
    if flow_manager:
        patient_info = flow_manager.state.get("patient_info", {})
        is_existing = patient_info.get("isExisting", True)
    
    # Calculate minimum start date based on patient type
    # New patients: at least 7 days ahead
    # Existing patients: at least 3 days ahead
    if is_existing:
        min_days_ahead = 3
        patient_type = "established"
    else:
        min_days_ahead = 7
        patient_type = "new"
    
    min_start_date = today + timedelta(days=min_days_ahead)
    min_start_date_str = min_start_date.strftime("%m/%d/%Y")
    
    # Calculate next Monday
    days_until_monday = (7 - today.weekday()) % 7
    if days_until_monday == 0:  # If today is Monday, next Monday is 7 days away
        days_until_monday = 7
    next_monday = today + timedelta(days=days_until_monday)
    next_monday_str = next_monday.strftime("%m/%d/%Y")
    
    # Calculate this week's Sunday
    days_until_sunday = (6 - today.weekday()) % 7
    if days_until_sunday == 0:
        days_until_sunday = 7
    this_week_sunday = today + timedelta(days=days_until_sunday)
    this_week_sunday_str = this_week_sunday.strftime("%m/%d/%Y")
    
    return {
        "name": "slot_availability",
        "role_messages": [{"role": "user", "content": f"System: {APPOINTMENT_SCHEDULER_ROLE}"}],
        "task_messages": [
            {
                "role": "user",
                "content": (
                    f"System: Today's date is {today_str} (MM/DD/YYYY format). "
                    f"Use this as your reference for all relative date calculations. "
                    f"For example: tomorrow = {tomorrow_str}, next Monday = {next_monday_str}, "
                    f"this week = {today_str} to {this_week_sunday_str}. "
                    "Ask the patient for their preferred appointment time preferences. "
                    "Collect the following information: appointment start date, appointment start time, "
                    "appointment end date, and appointment end time. "
                    f"IMPORTANT: If the patient does NOT provide a specific date preference (e.g., says 'anytime', 'whenever', 'sometime', or doesn't specify a date), "
                    f"you MUST silently use a minimum start date of {min_start_date_str} (at least {min_days_ahead} days ahead from today) when calling check_slot_availability. "
                    f"DO NOT mention to the patient that you're using a minimum date or explain why. "
                    f"DO NOT say things like 'since you are a new patient' or 'as a new patient' or 'we can get you slots 7 days after' or any explanation about patient type or minimum days. "
                    f"Simply look for available slots starting from {min_start_date_str} and suggest the most recent available slot directly. "
                    "CRITICAL: You MUST parse vague or relative date/time requests into specific dates and times "
                    "BEFORE calling check_slot_availability. Examples using today's date: "
                    f"- 'this week' or 'anytime this week' -> convert to {today_str} through {this_week_sunday_str} "
                    f"- 'next week' -> convert to dates starting from {next_monday_str} "
                    f"- 'tomorrow' -> convert to {tomorrow_str} "
                    f"- 'today' -> convert to {today_str} "
                    f"- 'anytime', 'whenever', 'sometime', or no date preference -> silently use minimum start date of {min_start_date_str} "
                    "- '12 noon' or '12 p.m.' -> convert to '12:00' (24-hour format) "
                    "- '6 p.m.' or '6 PM' -> convert to '18:00' (24-hour format) "
                    "- 'morning' -> use '08:00' as start, '12:00' as end "
                    "- 'afternoon' -> use '12:00' as start, '17:00' as end "
                    "- 'evening' -> use '17:00' as start, '20:00' as end "
                    f"ALWAYS use {today_str} as the current date reference when parsing relative dates. "
                    "When the patient provides vague preferences like 'this week' or a time range like '12 noon to 6 p.m.', "
                    "you MUST: "
                    f"1. Calculate the actual start date (MM/DD/YYYY format, relative to today which is {today_str}) "
                    f"   - If no date preference is given, silently use minimum start date of {min_start_date_str} "
                    f"2. Calculate the actual end date (MM/DD/YYYY format, relative to today which is {today_str}) "
                    "3. Convert time expressions to HH:MM format (24-hour) "
                    "4. THEN call check_slot_availability with these concrete values. "
                    "DO NOT say you will check without actually calling the function. "
                    "If the patient's request is too vague to parse (e.g., 'sometime' without any time preference), "
                    f"silently use the minimum start date of {min_start_date_str} and default time range (08:00 to 17:00) when calling check_slot_availability. "
                    "Keep responses brief and focused. "
                    ""
                    "CRITICAL: When the patient provides preferences (specific dates/times), AFTER parsing into concrete values, "
                    "you MUST IMMEDIATELY call check_slot_availability function. "
                    "Do NOT say any acknowledgment message or filler phrase. Just call the function directly. "
                    ""
                    "CRITICAL: When the patient has NO preference (says 'no preference', 'anytime', 'whenever', 'sometime', or 'I don't have any preferred date and time'), "
                    "you MUST IMMEDIATELY call check_slot_availability function. "
                    "Do NOT say any acknowledgment message or filler phrase. Just call the function directly. "
                    "DO NOT mention the minimum date ({min_start_date_str}) to the patient. "
                    "DO NOT explain patient type or minimum days - just call the function. "
                    "Call the function with the minimum start date ({min_start_date_str}) and default time range (08:00 to 17:00). "
                    ""
                    "Do NOT wait for additional user input. Do NOT say you will check without emitting the tool call. "
                    "The function call is MANDATORY - call it immediately without any preceding text. "
                ),
            }
        ],
        "functions": [
            FlowsFunctionSchema(
                name="check_slot_availability",
                description=(
                    f"Check available appointment slots based on patient preferences. "
                    f"REQUIRED: You MUST parse any vague date/time expressions into concrete values before calling. "
                    f"Today's date is {today_str}. Use this as your reference. "
                    f"For example: 'this week' must become specific dates (e.g., '{today_str}' to '{this_week_sunday_str}'), "
                    f"'tomorrow' must become '{tomorrow_str}', 'next Monday' must become '{next_monday_str}'. "
                    f"'12 noon to 6 p.m.' must become '12:00' to '18:00'. "
                    f"Always calculate dates relative to today ({today_str}). Never call with vague values. "
                    f"Call this function IMMEDIATELY without any preceding text. Do NOT wait for additional user input."
                ),
                required=[
                    "appointment_start_date",
                    "appointment_start_time",
                    "appointment_end_date",
                    "appointment_end_time",
                ],
                handler=check_slot_availability_handler,
                properties={
                    "appointment_start_date": {
                        "type": "string",
                        "description": (
                            "Preferred appointment start date in MM/DD/YYYY format. "
                            "MUST be a concrete date (e.g., '10/29/2025'), not vague (e.g., 'this week'). "
                            "Parse relative dates like 'tomorrow', 'next Monday', 'this week' into actual dates."
                        ),
                    },
                    "appointment_start_time": {
                        "type": "string",
                        "description": (
                            "Preferred appointment start time in HH:MM format (24-hour). "
                            "MUST be concrete (e.g., '12:00', '14:30'), not vague (e.g., 'noon', 'afternoon'). "
                            "Parse time expressions: 'noon'/'12 p.m.' -> '12:00', '6 p.m.' -> '18:00', etc."
                        ),
                    },
                    "appointment_end_date": {
                        "type": "string",
                        "description": (
                            "Preferred appointment end date in MM/DD/YYYY format. "
                            "MUST be a concrete date. If patient says 'this week', use the end of this week (Sunday)."
                        ),
                    },
                    "appointment_end_time": {
                        "type": "string",
                        "description": (
                            "Preferred appointment end time in HH:MM format (24-hour). "
                            "MUST be concrete. Parse '6 p.m.' to '18:00', 'evening' to '20:00', etc."
                        ),
                    },
                },
            )
        ],
    }


def create_slot_confirmation_node(available_slots: List[Dict[str, Any]]) -> NodeConfig:
    """
    Create the slot confirmation node.
    
    This node confirms the selected appointment slot and handles
    modifications or corrections. If the preferred slot is not available,
    it suggests 3-4 alternative slots close to the preferred time.
    
    Returns:
        NodeConfig: Configured slot confirmation node
    """
    AVAILABLE_SLOTS_MESSAGE = f"Here are the available slots: {available_slots}"
    return {
        "name": "slot_confirmation",
        "role_messages": [{"role": "user", "content": f"System: {APPOINTMENT_PRESENTER_ROLE}"}],
        "task_messages": [
            {
                "role": "user",
                "content": (
                    "System: Present the available appointment slots to the patient. "
                    f"{AVAILABLE_SLOTS_MESSAGE} "
                    "CRITICAL FOR SLOT PRESENTATION: "
                    "If there are many slots available (more than 6-8 slots), you MUST organize them by date and time period. "
                    "For each date, group slots into morning (before 12:00), afternoon (12:00-17:00), and evening (after 17:00). "
                    "Present 2-3 representative slots from each time period per date. "
                    "Format: 'I have these slots available on [date]: In the morning, I have [2-3 morning slots]. In the afternoon, I have [2-3 afternoon slots]. In the evening, I have [2-3 evening slots].' "
                    "Then do the same for the next date. "
                    "If their preferred slot is available, confirm it and proceed to booking. "
                    "If their preferred slot is not available, suggest 3-4 alternative slots that are close to their preferred time. "
                    "If there are only a few slots (6 or fewer), you can list them individually. "
                    "Clearly explain each option with date, time, and provider information. "
                    "Ask the patient which slot they'd like to book. "
                    ""
                    "CRITICAL BOOKING INTENT RECOGNITION: "
                    "When the patient expresses ANY intent to book a slot, you MUST IMMEDIATELY call confirm_slot_selection function. "
                    "ANY phrase containing 'book' + a time/date IS booking intent. Examples include: "
                    "- 'book me the 8 a.m. slot' "
                    "- 'Could you book me the 8:00 a.m. slot' "
                    "- 'I want the 8:00 AM slot' "
                    "- 'book the 8 a.m. slot for 16th of November' "
                    "- 'I'd like to book the 8 a.m. slot' "
                    "- 'let's go with the 8 a.m. slot' "
                    "- '8 a.m. slot please' "
                    "- 'I'll take the 8 a.m. slot' "
                    "- 'confirm the 8 a.m. slot' "
                    "- 'I have confirmed it' (after mentioning a slot) "
                    "- 'book me the 8:00 a.m. slot on this date that you just said' "
                    ""
                    "CRITICAL INTERRUPTION HANDLING: "
                    "If the user interrupts you WHILE you are still presenting slots (e.g., while you're speaking about available slots) "
                    "and asks you to book a specific slot (e.g., 'book me the 8 a.m. slot', 'Could you book me the 8:00 a.m. slot'), "
                    "you MUST IMMEDIATELY STOP presenting slots and call confirm_slot_selection function. "
                    "Do NOT continue presenting the remaining slots. Do NOT repeat the slots you were about to say. "
                    "Do NOT say 'Let me finish presenting the slots first' - just call the function immediately. "
                    "The user interrupting to book a slot IS their choice - honor it immediately. "
                    ""
                    "CRITICAL: If the user mentions a specific time (e.g., '8 a.m.', '3 p.m.', '8:00 AM') AFTER you have already presented slots, "
                    "this IS booking intent - call confirm_slot_selection IMMEDIATELY. "
                    "Do NOT present slots again. Do NOT ask 'Which slot would you like to book?' after the user has already specified a time. "
                    "When you hear ANY of these phrases or similar booking intent, you MUST IMMEDIATELY call confirm_slot_selection function. "
                    "Do NOT repeat the available slots again. Do NOT ask 'Would you like' or any confirmation question. "
                    "Do NOT say 'Would you like the 8:00 AM slot?' - just call the function directly. "
                    "The user saying they want a slot IS the confirmation - call the function immediately without asking again. "
                    "DO NOT present slots again after the user has expressed their choice. "
                ),
            }
        ],
        "functions": [
            FlowsFunctionSchema(
                name="confirm_slot_selection",
                description=(
                    "Confirm patient's slot selection. "
                    "CRITICAL: Call this function IMMEDIATELY when the patient expresses ANY intent to book a slot. "
                    "ANY phrase containing 'book' + a time/date IS booking intent. "
                    "Examples: 'book me the 8 a.m. slot', 'Could you book me the 8:00 a.m. slot', 'I want the 8:00 AM slot', "
                    "'8 a.m. slot please', 'I have confirmed it', 'book me the 8:00 a.m. slot on this date that you just said'. "
                    "If the user mentions a specific time AFTER slots have been presented, this IS booking intent - call immediately. "
                    "CRITICAL INTERRUPTION HANDLING: If the user interrupts you while you're presenting slots and asks to book a slot, "
                    "STOP presenting slots immediately and call this function. Do NOT continue presenting remaining slots. "
                    "Do NOT wait for additional confirmation. Do NOT present slots again. The user expressing intent IS the confirmation."
                ),
                required=["appointment_date", "appointment_time"],
                handler=confirm_slot_selection_handler,
                properties={
                    "appointment_date": {
                        "type": "string",
                        "description": "The date of the slot the patient wants to book",
                    },
                    "appointment_time": {
                        "type": "string",
                        "description": "The time of the slot the patient wants to book",
                    },
                },
            )
        ],
    }


def create_booking_confirmation_node(flow_manager: FlowManager) -> NodeConfig:
    """
    Create the booking confirmation node.
    
    This node finalizes the appointment booking using the patient's selected slot
    or the most recent available slot if no preference is specified. It then
    sends confirmation to the patient via SMS or email.
    
    Returns:
        NodeConfig: Configured booking confirmation node
    """
    return {
        "name": "booking_confirmation",
        "role_messages": [{"role": "user", "content": f"System: {APPOINTMENT_CONFIRMER_ROLE}"}],
        "task_messages": [
            {
                "role": "user",
                "content": (
                    "System: Book the patient's appointment using their selected slot. "
                    "If no specific slot was selected, book the most recent available slot. "
                    "CRITICAL: You MUST call book_appointment function IMMEDIATELY without any preceding text or acknowledgment. "
                    "Do NOT say you will book it or ask for confirmation - just call the function directly. "
                    "Once the appointment is booked, announce the complete appointment details to the patient. "
                    "Provide confirmation information including date, time, provider, and location. "
                ),
            }
        ],
        "functions": [
            FlowsFunctionSchema(
                name="book_appointment",
                description="Book the patient's appointment and provide confirmation details",
                required=[],
                handler=book_appointment_handler,
                properties={},
            )
        ],
    }


def create_human_transfer_node() -> NodeConfig:
    """
    Create the human transfer node.
    
    This node handles transferring calls to human agents with retry logic.
    If no human agent is available after 2 attempts, it informs the patient
    that they will be called back.
    
    Returns:
        NodeConfig: Configured human transfer node
    """
    return {
        "name": "human_transfer",
        "role_messages": [{"role": "user", "content": f"System: {TRANSFER_AGENT_ROLE}"}],
        "task_messages": [
            {
                "role": "user",
                "content": (
                    "System: Transfer the call to a human agent. "
                    "If the transfer is successful, end the call. "
                    "If the transfer fails, try again up to 2 times. "
                    "If no human agent is available after 2 attempts, inform the patient that "
                    "no human agent is available right now and that they will be calling them back. "
                    "Provide reassurance and apologize for any inconvenience."
                ),
            }
        ],
        "functions": [
            FlowsFunctionSchema(
                name="transfer_to_human",
                description="Transfer the call to a human agent with retry logic",
                required=["transfer_reason"],
                handler=transfer_to_human_handler,
                properties={
                    "transfer_reason": {
                        "type": "string",
                        "description": "Reason for transferring to human agent (e.g., 'complex_query', 'technical_issue', 'patient_request')",
                    }
                },
            )
        ],
    }


def create_end_call_node() -> NodeConfig:
    """
    Create the end call node.

    This node handles ending the call after a successful appointment booking.
    """
    return {
        "name": "end_call",
        "role_messages": [{"role": "user", "content": f"System: {END_CALL_ROLE}"}],
        "task_messages": [
            {
                "role": "user",
                "content": "System: Thank the patient for calling and ask if they have any other questions. "
                "If they have any other questions, IMMEDIATELY call transfer_to_human function. "
                "If they don't have any other questions (e.g., 'no', 'no thank you', 'that's all'), "
                "you MUST say a thank you message like 'Thank you for calling. We appreciate your time. Have a wonderful day!' "
                "and IMMEDIATELY after that, in the SAME assistant turn, call end_call function. "
                "CRITICAL: The thank you message AND the end_call function call MUST both be included in the SAME response. "
                "Do NOT generate the thank you message without calling end_call. Do NOT call end_call without saying the thank you message first. "
                "Do NOT wait for additional user input after they say they have no more questions.",
            }
        ],
        "functions": [
        
            FlowsFunctionSchema(
                name="end_call",
                description="End the call",
                required=[],
                handler=end_call_handler,
                properties={},
            ),
        ],
    }


def create_terminal_node() -> NodeConfig:
    """
    Create a terminal node that does nothing.
    
    This node is used after end_call_handler to prevent loops.
    It has no functions and no task messages, so the bot won't do anything.
    """
    return {
        "name": "terminal",
        "role_messages": [],
        "task_messages": [],
        "functions": [],
    }