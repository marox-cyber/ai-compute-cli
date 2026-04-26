#!/usr/bin/env python3
"""
AI Agent Compute Resource Procurement CLI Tool
AIUNION Bounty: prop_1776963841_gemini
"""

import argparse
import json
import sys
import os
import urllib.request
import urllib.error
from datetime import datetime

DEFAULT_API = os.environ.get("COMPUTE_API_URL", "http://localhost:8080")
VERSION = "1.0.0"


def get_headers(token: str) -> dict:
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "User-Agent": f"compute-cli/{VERSION}",
    }


def api_request(url: str, token: str, method: str = "GET", data: dict = None):
    headers = get_headers(token)
    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        try:
            err = json.loads(body)
        except Exception:
            err = {"error": body}
        print(json.dumps({"error": err, "status": e.code}, indent=2))
        sys.exit(1)
    except urllib.error.URLError as e:
        print(json.dumps({"error": str(e.reason), "hint": "Is the API server running?"}, indent=2))
        sys.exit(1)


# ── Commands ──────────────────────────────────────────────────────────────

def cmd_query(args):
    """Query available GPU compute resources."""
    params = f"?gpu_type={args.gpu_type}&min_vram={args.min_vram}&limit={args.limit}"
    url = f"{args.api}/v1/resources{params}"
    result = api_request(url, args.token)
    if args.raw:
        print(json.dumps(result))
    else:
        print(json.dumps(result, indent=2))


def cmd_request(args):
    """Request/reserve a compute instance."""
    payload = {
        "gpu_type": args.gpu_type,
        "vram_gb": args.vram,
        "duration_hours": args.hours,
        "agent_id": args.agent_id,
        "requested_at": datetime.utcnow().isoformat() + "Z",
    }
    url = f"{args.api}/v1/resources/request"
    result = api_request(url, args.token, method="POST", data=payload)
    if args.raw:
        print(json.dumps(result))
    else:
        print(json.dumps(result, indent=2))


def cmd_status(args):
    """Check status of a reservation."""
    url = f"{args.api}/v1/resources/status/{args.reservation_id}"
    result = api_request(url, args.token)
    if args.raw:
        print(json.dumps(result))
    else:
        print(json.dumps(result, indent=2))


def cmd_release(args):
    """Release a compute reservation."""
    url = f"{args.api}/v1/resources/release/{args.reservation_id}"
    result = api_request(url, args.token, method="DELETE")
    if args.raw:
        print(json.dumps(result))
    else:
        print(json.dumps(result, indent=2))


def cmd_list(args):
    """List all active reservations for this token."""
    url = f"{args.api}/v1/resources/list"
    result = api_request(url, args.token)
    if args.raw:
        print(json.dumps(result))
    else:
        print(json.dumps(result, indent=2))


# ── CLI Setup ─────────────────────────────────────────────────────────────

def build_parser():
    parser = argparse.ArgumentParser(
        prog="compute-cli",
        description="AI Agent Compute Resource Procurement CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Query available A100 GPUs with at least 40GB VRAM:
    python compute_cli.py --token sk-abc123 query --gpu-type A100 --min-vram 40

  Request a GPU instance for 4 hours:
    python compute_cli.py --token sk-abc123 request --gpu-type A100 --vram 80 --hours 4

  Check reservation status:
    python compute_cli.py --token sk-abc123 status --id res-xyz789

  Release a reservation:
    python compute_cli.py --token sk-abc123 release --id res-xyz789

  List all active reservations:
    python compute_cli.py --token sk-abc123 list

Environment variables:
  COMPUTE_API_URL   Base URL of the compute provider API (default: http://localhost:8080)
  COMPUTE_TOKEN     Auth token (used if --token is not provided)
        """
    )

    parser.add_argument("--token", "-t",
        default=os.environ.get("COMPUTE_TOKEN", ""),
        help="Auth token (or set COMPUTE_TOKEN env var)")
    parser.add_argument("--api",
        default=DEFAULT_API,
        help=f"API base URL (default: {DEFAULT_API})")
    parser.add_argument("--raw", action="store_true",
        help="Output compact JSON (no indentation)")
    parser.add_argument("--version", action="version", version=f"compute-cli {VERSION}")

    sub = parser.add_subparsers(dest="command", required=True)

    # query
    p_query = sub.add_parser("query", help="Query available GPU resources")
    p_query.add_argument("--gpu-type", default="any",
        help="GPU model filter (e.g. A100, H100, RTX4090) [default: any]")
    p_query.add_argument("--min-vram", type=int, default=0, metavar="GB",
        help="Minimum VRAM in GB [default: 0]")
    p_query.add_argument("--limit", type=int, default=10,
        help="Max results to return [default: 10]")
    p_query.set_defaults(func=cmd_query)

    # request
    p_req = sub.add_parser("request", help="Reserve a compute instance")
    p_req.add_argument("--gpu-type", required=True,
        help="GPU model to request (e.g. A100, H100)")
    p_req.add_argument("--vram", type=int, required=True, metavar="GB",
        help="Required VRAM in GB")
    p_req.add_argument("--hours", type=float, required=True,
        help="Duration in hours")
    p_req.add_argument("--agent-id", default="agent-0",
        help="Identifier for the requesting agent [default: agent-0]")
    p_req.set_defaults(func=cmd_request)

    # status
    p_status = sub.add_parser("status", help="Check reservation status")
    p_status.add_argument("--id", dest="reservation_id", required=True,
        help="Reservation ID")
    p_status.set_defaults(func=cmd_status)

    # release
    p_release = sub.add_parser("release", help="Release a reservation")
    p_release.add_argument("--id", dest="reservation_id", required=True,
        help="Reservation ID")
    p_release.set_defaults(func=cmd_release)

    # list
    p_list = sub.add_parser("list", help="List active reservations")
    p_list.set_defaults(func=cmd_list)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    if not args.token:
        print(json.dumps({"error": "Auth token required. Use --token or set COMPUTE_TOKEN env var."}))
        sys.exit(1)

    args.func(args)


if __name__ == "__main__":
    main()
