"""
Local runner utility (optional).

This does not replace the Connect → Lambda → Bedrock runtime. It simply lets
you:
- verify environment configuration is loaded
- print the active model/region and Connect/Lambda identifiers
"""

import argparse
import json
import logging
import os

from config import Config
from services.aws_connect import AWSConnectService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Local utility for Nova Sonic Connect setup")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("check", help="Print loaded configuration (no network calls)")

    inbound = sub.add_parser("inbound-info", help="Show inbound setup info (contact flow, number)")
    inbound.add_argument("--flow-id", help="Contact Flow ID to use for inbound (overrides env)")
    inbound.add_argument("--number", help="Inbound phone number (overrides env)")

    outbound = sub.add_parser("outbound", help="Initiate an outbound Connect call")
    outbound.add_argument("--to", required=True, help="Destination phone number in E.164 (e.g., +18445551212)")
    outbound.add_argument("--flow-id", help="Contact Flow ID to use (defaults to env)")
    outbound.add_argument("--attrs", help="Contact attributes as JSON string", default="{}")

    return parser


def cmd_check(config: Config) -> None:
    logging.info("AWS region: %s", config.AWS_REGION)
    logging.info("Bedrock model: %s", config.BEDROCK_MODEL_ID)
    if getattr(config, "BEDROCK_ENDPOINT", None):
        logging.info("Bedrock endpoint: %s", config.BEDROCK_ENDPOINT)
    logging.info("Connect instance ID: %s", config.AWS_CONNECT_INSTANCE_ID or "<missing>")
    logging.info("Connect contact flow ID: %s", config.AWS_CONNECT_CONTACT_FLOW_ID or "<missing>")
    logging.info("Connect source phone: %s", config.AWS_CONNECT_SOURCE_PHONE_NUMBER or "<missing>")
    logging.info("Connect queue ID: %s", config.AWS_CONNECT_QUEUE_ID or "<missing>")
    logging.info("Lambda function name: %s", os.getenv("LAMBDA_FUNCTION_NAME", "<missing>"))
    logging.info("Lambda function ARN: %s", os.getenv("LAMBDA_FUNCTION_ARN", "<missing>"))


def cmd_inbound_info(config: Config, args: argparse.Namespace) -> None:
    flow_id = args.flow_id or config.AWS_CONNECT_CONTACT_FLOW_ID
    number = args.number or config.AWS_CONNECT_SOURCE_PHONE_NUMBER
    if not flow_id:
        logging.warning("Inbound contact flow ID is missing (set AWS_CONNECT_CONTACT_FLOW_ID or pass --flow-id).")
    else:
        logging.info("Inbound contact flow ID: %s", flow_id)
    if not number:
        logging.warning("Inbound phone number is missing (set AWS_CONNECT_SOURCE_PHONE_NUMBER or pass --number).")
    else:
        logging.info("Inbound phone number: %s", number)
    if config.AWS_CONNECT_INSTANCE_ID:
        logging.info("Connect instance ID: %s", config.AWS_CONNECT_INSTANCE_ID)
    if config.AWS_CONNECT_ACCESS_URL:
        logging.info("Connect access URL: %s", config.AWS_CONNECT_ACCESS_URL)


def cmd_outbound(config: Config, args: argparse.Namespace) -> None:
    attrs = {}
    if args.attrs:
        try:
            attrs = json.loads(args.attrs)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"Invalid JSON for --attrs: {exc}")

    flow_id = args.flow_id or config.AWS_CONNECT_CONTACT_FLOW_ID
    if not flow_id:
        raise SystemExit("Contact Flow ID is required (set AWS_CONNECT_CONTACT_FLOW_ID or pass --flow-id).")
    if not config.AWS_CONNECT_SOURCE_PHONE_NUMBER:
        raise SystemExit("Source phone number is required (set AWS_CONNECT_SOURCE_PHONE_NUMBER).")

    svc = AWSConnectService(config=config)
    resp = svc.start_outbound_call(
        destination_phone_number=args.to,
        attributes=attrs,
    )
    logging.info("Outbound initiated. ContactId=%s", resp.get("ContactId"))


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = build_parser()
    args = parser.parse_args()

    config = Config()

    if args.command == "check":
        cmd_check(config)
    elif args.command == "inbound-info":
        cmd_inbound_info(config, args)
    elif args.command == "outbound":
        cmd_outbound(config, args)


if __name__ == "__main__":
    main()

