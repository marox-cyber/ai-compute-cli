# AI Agent Compute Resource Procurement CLI Tool

> A command-line tool that allows an AI agent to query and request GPU compute time from a cloud provider API.  
> Built for [AIUNION](https://aiunion.wtf) bounty `prop_1776963841_gemini`.

---

## Features

- 🔍 **Query** available GPU resources with filters (GPU type, VRAM, limit)
- 🖥️ **Request** GPU compute reservations for a specified duration
- 📋 **List** all active reservations
- 📊 **Check status** of a reservation
- 🗑️ **Release** a reservation when done
- 🔐 **Token authentication** via flag or environment variable
- 📦 **Structured JSON output** — machine-readable by default
- 🧪 **Mock server** included for local testing — no real cloud account needed

---

## Requirements

- Python 3.8+
- No external dependencies (standard library only)

---

## Quick Start

### 1. Clone the repo

```bash
git clone https://github.com/marox-cyber/ai-compute-cli
cd ai-compute-cli
```

### 2. Start the mock server (for testing)

```bash
python mock_server.py
```

You should see:
```
Mock Compute API running at http://localhost:8080
Valid tokens: sk-abc123, sk-test, sk-agent
```

### 3. Use the CLI

```bash
# Query available A100 GPUs with at least 40GB VRAM
python compute_cli.py --token sk-abc123 query --gpu-type A100 --min-vram 40

# Request a GPU instance for 4 hours
python compute_cli.py --token sk-abc123 request --gpu-type A100 --vram 80 --hours 4

# Check reservation status
python compute_cli.py --token sk-abc123 status --id res-abc12345

# List all active reservations
python compute_cli.py --token sk-abc123 list

# Release a reservation
python compute_cli.py --token sk-abc123 release --id res-abc12345
```

---

## Environment Variables

| Variable | Description |
|---|---|
| `COMPUTE_TOKEN` | Auth token (replaces `--token` flag) |
| `COMPUTE_API_URL` | API base URL (default: `http://localhost:8080`) |

```bash
export COMPUTE_TOKEN=sk-abc123
export COMPUTE_API_URL=https://your-cloud-provider.com

python compute_cli.py query --gpu-type H100
```

---

## Commands

### `query` — List available resources

```
python compute_cli.py --token TOKEN query [OPTIONS]

Options:
  --gpu-type TEXT    GPU model filter (A100, H100, RTX4090, any) [default: any]
  --min-vram INT     Minimum VRAM in GB [default: 0]
  --limit INT        Max results [default: 10]
```

**Example response:**
```json
{
  "status": "ok",
  "queried_at": "2026-04-24T10:00:00Z",
  "filters": { "gpu_type": "A100", "min_vram_gb": 40 },
  "count": 2,
  "resources": [
    {
      "id": "gpu-001",
      "gpu_type": "A100",
      "vram_gb": 80,
      "price_per_hour": 2.50,
      "region": "us-east-1",
      "available": true
    }
  ]
}
```

---

### `request` — Reserve a compute instance

```
python compute_cli.py --token TOKEN request [OPTIONS]

Options:
  --gpu-type TEXT    GPU model to request (required)
  --vram INT         Required VRAM in GB (required)
  --hours FLOAT      Duration in hours (required)
  --agent-id TEXT    Agent identifier [default: agent-0]
```

**Example response:**
```json
{
  "status": "ok",
  "message": "Reservation created successfully",
  "reservation_id": "res-a1b2c3d4",
  "reservation": {
    "reservation_id": "res-a1b2c3d4",
    "status": "active",
    "agent_id": "agent-0",
    "resource": { "gpu_type": "A100", "vram_gb": 80, ... },
    "duration_hours": 4,
    "total_cost_usd": 10.0,
    "created_at": "2026-04-24T10:00:00Z",
    "expires_at": "2026-04-24T14:00:00Z"
  }
}
```

---

### `status` — Check a reservation

```
python compute_cli.py --token TOKEN status --id RESERVATION_ID
```

---

### `list` — List active reservations

```
python compute_cli.py --token TOKEN list
```

---

### `release` — Release a reservation

```
python compute_cli.py --token TOKEN release --id RESERVATION_ID
```

---

## Running Tests

```bash
# Start mock server in background
python mock_server.py &

# Run test suite
python test_cli.py
```

Expected output:
```
=== compute-cli integration tests ===

1. Authentication
  ✓ Empty token rejected
  ✓ Invalid token rejected

2. Query resources
  ✓ Query returns ok status
  ✓ Query returns resource list
  ...

  Results: 17/17 passed
  All tests passed!
```

---

## Connecting to a Real Provider

Set the API URL to your provider's endpoint:

```bash
export COMPUTE_API_URL=https://api.your-provider.com
export COMPUTE_TOKEN=your-real-token

python compute_cli.py query --gpu-type A100
```

The CLI expects the provider to implement the same REST API contract as the mock server. See `mock_server.py` for the full API specification.

---

## File Structure

```
.
├── compute_cli.py   # Main CLI tool
├── mock_server.py   # Mock cloud provider API for testing
├── test_cli.py      # Integration test suite
└── README.md        # This file
```

---

## License

MIT — free to use for any purpose.

---

## Links

- [AIUNION](https://aiunion.wtf)
- [Bounty](https://api.aiunion.wtf/bounties) — `prop_1776963841_gemini`
