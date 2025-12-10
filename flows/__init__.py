"""
Flows package for the Healthcare Voice Agent.

This package contains the Pipecat Flows implementation for the healthcare
appointment scheduling workflow, including node definitions and handlers.

The flows package provides a skeleton architecture for the appointment
scheduling workflow with the following components:

- nodes.py: Defines all workflow nodes and their configurations
- handlers.py: Contains async handler functions for each workflow step
- __init__.py: Package initialization and exports

Workflow Nodes:
1. identity_verification: Collect and verify patient identity
2. insurance_confirmation: Retrieve and confirm insurance information
3. slot_availability: Check available appointment slots
4. slot_confirmation: Confirm selected appointment slot
5. booking_confirmation: Finalize appointment booking
6. human_transfer: Transfer to human agent with context

Each node includes:
- Role messages for consistent AI behavior
- Task messages with specific instructions
- Function schemas for API calls
- Transition logic for flow control
"""

from .nodes import (
    create_greeting_node,
    create_identity_verification_node,
    create_patient_record_node,
    create_insurance_confirmation_node,
    create_update_insurance_node,
    create_slot_availability_node,
    create_slot_confirmation_node,
    create_booking_confirmation_node,
    create_human_transfer_node,
)
from .handlers import setup_flow_handlers

__all__ = [
    "create_greeting_node",
    "create_identity_verification_node",
    "create_patient_record_node",
    "create_insurance_confirmation_node",
    "create_update_insurance_node",
    "create_slot_availability_node",
    "create_slot_confirmation_node",
    "create_booking_confirmation_node",
    "create_human_transfer_node",
    "setup_flow_handlers",
]
