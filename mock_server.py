#!/usr/bin/env python3
"""
Mock Cloud Compute Provider API Server
Run: python mock_server.py
"""

import json
import uuid
import random
from datetime import datetime, timedelta
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

VALID_TOKENS = {"sk-abc123", "sk-test", "sk-agent"}

MOCK_RESOURCES = [
    {"id": "gpu-001", "gpu_type": "A100", "vram_gb": 80, "price_per_hour": 2.50, "region": "us-east-1", "available": True},
    {"id": "gpu-002", "gpu_type": "A100", "vram_gb": 40, "price_per_hour": 1.80, "region": "eu-west-1", "available": True},
    {"id": "gpu-003", "gpu_type": "H100", "vram_gb": 80, "price_per_hour": 4.20, "region": "us-west-2", "available": True},
    {"id": "gpu-004", "gpu_type": "H100", "vram_gb": 80, "price_per_hour": 4.00, "region": "ap-south-1", "available": False},
    {"id": "gpu-005", "gpu_type": "RTX4090", "vram_gb": 24, "price_per_hour": 0.90, "region": "us-east-1", "available": True},
    {"id": "gpu-006", "gpu_type": "RTX4090", "vram_gb": 24, "price_per_hour": 0.85, "region": "eu-central-1", "available": True},
    {"id": "gpu-007", "gpu_type": "L40S", "vram_gb": 48, "price_per_hour": 1.40, "region": "us-east-2", "available": True},
    {"id": "gpu-008", "gpu_type": "A10G", "vram_gb": 24, "price_per_hour": 0.70, "region": "us-west-1", "available": True},
]

reservations = {}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {format % args}")

    def send_json(self, code, data):
        body = json.dumps(data, indent=2).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(body))
        self.end_headers()
        self.wfile.write(body)

    def auth(self):
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            self.send_json(401, {"error": "Missing or invalid Authorization header"})
            return None
        token = auth[7:]
        if token not in VALID_TOKENS:
            self.send_json(403, {"error": "Invalid token"})
            return None
        return token

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        token = self.auth()
        if not token:
            return

        # GET /v1/resources
        if path == "/v1/resources":
            gpu_type = qs.get("gpu_type", ["any"])[0]
            min_vram = int(qs.get("min_vram", [0])[0])
            limit = int(qs.get("limit", [10])[0])

            results = [
                r for r in MOCK_RESOURCES
                if r["available"]
                and r["vram_gb"] >= min_vram
                and (gpu_type == "any" or r["gpu_type"].lower() == gpu_type.lower())
            ][:limit]

            self.send_json(200, {
                "status": "ok",
                "queried_at": datetime.utcnow().isoformat() + "Z",
                "filters": {"gpu_type": gpu_type, "min_vram_gb": min_vram},
                "count": len(results),
                "resources": results,
            })

        # GET /v1/resources/status/<id>
        elif path.startswith("/v1/resources/status/"):
            res_id = path.split("/")[-1]
            if res_id not in reservations:
                self.send_json(404, {"error": f"Reservation {res_id} not found"})
                return
            self.send_json(200, {"status": "ok", "reservation": reservations[res_id]})

        # GET /v1/resources/list
        elif path == "/v1/resources/list":
            active = [r for r in reservations.values() if r["token"] == token]
            for r in active:
                r_copy = dict(r)
                r_copy.pop("token", None)
            self.send_json(200, {
                "status": "ok",
                "count": len(active),
                "reservations": [{k: v for k, v in r.items() if k != "token"} for r in active],
            })

        else:
            self.send_json(404, {"error": "Endpoint not found"})

    def do_POST(self):
        token = self.auth()
        if not token:
            return

        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length)) if length else {}

        # POST /v1/resources/request
        if self.path == "/v1/resources/request":
            gpu_type = body.get("gpu_type", "any")
            vram_gb = body.get("vram_gb", 0)
            hours = body.get("duration_hours", 1)
            agent_id = body.get("agent_id", "unknown")

            matches = [
                r for r in MOCK_RESOURCES
                if r["available"]
                and r["vram_gb"] >= vram_gb
                and (gpu_type == "any" or r["gpu_type"].lower() == gpu_type.lower())
            ]

            if not matches:
                self.send_json(404, {"error": "No matching resources available"})
                return

            resource = random.choice(matches)
            res_id = f"res-{uuid.uuid4().hex[:8]}"
            expires_at = (datetime.utcnow() + timedelta(hours=hours)).isoformat() + "Z"
            total_cost = round(resource["price_per_hour"] * hours, 4)

            reservation = {
                "reservation_id": res_id,
                "status": "active",
                "agent_id": agent_id,
                "resource": resource,
                "requested_vram_gb": vram_gb,
                "duration_hours": hours,
                "total_cost_usd": total_cost,
                "created_at": datetime.utcnow().isoformat() + "Z",
                "expires_at": expires_at,
                "token": token,
            }
            reservations[res_id] = reservation

            self.send_json(201, {
                "status": "ok",
                "message": "Reservation created successfully",
                "reservation_id": res_id,
                "reservation": {k: v for k, v in reservation.items() if k != "token"},
            })
        else:
            self.send_json(404, {"error": "Endpoint not found"})

    def do_DELETE(self):
        token = self.auth()
        if not token:
            return

        path = self.path
        if path.startswith("/v1/resources/release/"):
            res_id = path.split("/")[-1]
            if res_id not in reservations:
                self.send_json(404, {"error": f"Reservation {res_id} not found"})
                return
            if reservations[res_id]["token"] != token:
                self.send_json(403, {"error": "Not authorized to release this reservation"})
                return
            reservations[res_id]["status"] = "released"
            reservations[res_id]["released_at"] = datetime.utcnow().isoformat() + "Z"
            self.send_json(200, {
                "status": "ok",
                "message": f"Reservation {res_id} released successfully",
                "reservation_id": res_id,
            })
        else:
            self.send_json(404, {"error": "Endpoint not found"})


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 8080), Handler)
    print("Mock Compute API running at http://localhost:8080")
    print("Valid tokens: sk-abc123, sk-test, sk-agent")
    print("Press Ctrl+C to stop.\n")
    server.serve_forever()
