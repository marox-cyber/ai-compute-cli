#!/usr/bin/env python3
"""
Integration test suite for compute-cli + mock_server
Run mock_server.py first, then: python test_cli.py
"""

import subprocess
import json
import sys
import time
import threading
import os

sys.path.insert(0, os.path.dirname(__file__))

PASS = "\033[92m✓\033[0m"
FAIL = "\033[91m✗\033[0m"
results = []


def run(args, token="sk-abc123"):
    cmd = [sys.executable, "compute_cli.py", "--token", token] + args
    out = subprocess.run(cmd, capture_output=True, text=True, cwd=os.path.dirname(__file__))
    try:
        return json.loads(out.stdout), out.returncode
    except Exception:
        return {"raw": out.stdout + out.stderr}, out.returncode


def test(name, passed, detail=""):
    icon = PASS if passed else FAIL
    print(f"  {icon} {name}" + (f" — {detail}" if detail else ""))
    results.append(passed)


def main():
    print("\n=== compute-cli integration tests ===\n")

    # Start mock server
    import mock_server
    from http.server import HTTPServer
    server = HTTPServer(("127.0.0.1", 18080), mock_server.Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    time.sleep(0.3)

    os.environ["COMPUTE_API_URL"] = "http://127.0.0.1:18080"

    print("1. Authentication")
    data, code = run(["query"], token="")
    test("Empty token rejected", code != 0)

    data, code = run(["query"], token="sk-invalid")
    test("Invalid token rejected", "error" in data or code != 0)

    print("\n2. Query resources")
    data, code = run(["query"])
    test("Query returns ok status", data.get("status") == "ok")
    test("Query returns resource list", isinstance(data.get("resources"), list))
    test("Resources have expected fields",
         all("gpu_type" in r and "vram_gb" in r for r in data.get("resources", [])))

    data, code = run(["query", "--gpu-type", "A100"])
    test("GPU type filter works",
         all(r["gpu_type"] == "A100" for r in data.get("resources", [])))

    data, code = run(["query", "--min-vram", "80"])
    test("Min VRAM filter works",
         all(r["vram_gb"] >= 80 for r in data.get("resources", [])))

    data, code = run(["query", "--limit", "2"])
    test("Limit filter works", len(data.get("resources", [])) <= 2)

    print("\n3. Request reservation")
    data, code = run(["request", "--gpu-type", "A100", "--vram", "40", "--hours", "2"])
    test("Request returns ok", data.get("status") == "ok")
    test("Reservation ID returned", "reservation_id" in data)
    reservation_id = data.get("reservation_id", "")

    data2, _ = run(["request", "--gpu-type", "NONEXISTENT", "--vram", "999", "--hours", "1"])
    test("Invalid request returns error", "error" in data2 or data2.get("status") != "ok")

    print("\n4. Status check")
    if reservation_id:
        data, code = run(["status", "--id", reservation_id])
        test("Status returns reservation", data.get("status") == "ok")
        test("Reservation is active",
             data.get("reservation", {}).get("status") == "active")

    data, code = run(["status", "--id", "res-invalid"])
    test("Invalid ID returns error", "error" in data or code != 0)

    print("\n5. List reservations")
    data, code = run(["list"])
    test("List returns ok", data.get("status") == "ok")
    test("List includes our reservation",
         any(r.get("reservation_id") == reservation_id
             for r in data.get("reservations", [])))

    print("\n6. Release reservation")
    if reservation_id:
        data, code = run(["release", "--id", reservation_id])
        test("Release returns ok", data.get("status") == "ok")

    data, code = run(["release", "--id", "res-invalid"])
    test("Invalid release returns error", "error" in data or code != 0)

    print("\n7. Raw output flag")
    data_raw, _ = run(["--raw", "query"])
    test("--raw returns valid JSON", isinstance(data_raw, dict))

    server.shutdown()

    passed = sum(results)
    total = len(results)
    print(f"\n{'='*38}")
    print(f"  Results: {passed}/{total} passed")
    if passed == total:
        print(f"  \033[92mAll tests passed!\033[0m")
    else:
        print(f"  \033[91m{total - passed} test(s) failed.\033[0m")
    print()
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
