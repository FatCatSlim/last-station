# Last Station

Last Station is a Python terminal-based survival and infrastructure simulation. The operator monitors station systems, manages resources, maintains equipment, and coordinates expeditions.

Inspired by Metro 2033 and Frank Herbert's Dune, the project combines a fictional underground station with practical software engineering, infrastructure management, networking, and local AI.

**Status:** Engine V1 — active development. Core simulation, infrastructure, and expedition mechanics are implemented.

## Current Features

- Manual and automatic simulation cycles with NORMAL and RATION modes.
- Resource management with variable production and consumption.
- Infrastructure dependencies between power, water, and food systems.
- Generator and water-pump degradation.
- Random equipment incidents and farm lighting failures.
- Equipment repairs and breaker resets through a shared engineering crew.
- Resource recovery expeditions with variable rewards.
- Weighted expedition events with resource bonuses, losses, delays, and narrative discoveries.
- Persistent expedition progress and recovery after a Hub restart.
- Station monitoring, warnings, and cycle history.
- Persistent station state and offline access to last-known data.
- Local AI operations adviser powered by Ollama.

## Architecture

```text
RAVEN-01 — Operator Terminal
    |
    | HTTP / JSON
    |
RAVEN-HUB — FastAPI Server
    |
    └── Persistent Station State

RAVEN-01
    ├── Local Cache
    ├── Cycle History
    └── Ollama Adviser
```

**RAVEN-01** handles operator input, monitoring, and automatic cycle scheduling.

**RAVEN-HUB** controls simulation rules, validates actions, and maintains authoritative station state.

**Ollama** interprets Python-derived facts and provides operational advice. It cannot modify station state or control simulation mechanics.

Station state is stored in `old_pc_hub/hub_state.json` and loaded when the Hub starts.

## Technology Stack

- Python
- FastAPI
- Uvicorn
- Pydantic
- Requests
- JSON
- Ollama
- Git and GitHub

## Installation

### Requirements

- Windows and PowerShell for the current operator terminal.
- Python 3.11 or later.
- Git (optional if downloading the ZIP).
- Ollama for local AI advice.

### 1. Clone the repository

```powershell
git clone https://github.com/FatCatSlim/last-station.git
cd last-station
```

Alternatively, download and extract the repository ZIP.

### 2. Create a virtual environment

From the project root:

```powershell
python -m venv .venv
```

If PowerShell blocks script execution, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

This change applies only to the current PowerShell session.

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r .\requirements.txt
```

### 4. Configure the AI adviser

Install [Ollama](https://ollama.com/) and make sure it is running.

From the project root:

```powershell
ollama pull qwen3.5:9b
ollama create last-station-adviser -f .\Modelfile
```

To rebuild the adviser after modifying the Modelfile:

```powershell
ollama stop last-station-adviser
ollama create last-station-adviser -f .\Modelfile
```

## Running Last Station

Open two PowerShell terminals in the project root.

Activate the virtual environment in both terminals:

```powershell
.\.venv\Scripts\Activate.ps1
```

If script execution is blocked, apply the session execution policy from installation step 2.

### Terminal 1 — Start RAVEN-HUB

```powershell
cd .\old_pc_hub
uvicorn hub_api:app --reload
```

- Server: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/docs

### Terminal 2 — Start RAVEN-01

```powershell
python .\main_pc\simulation.py
```

The operator terminal connects to RAVEN-HUB and displays station status.

## Operator Controls

| Key | Action |
|---|---|
| `1` | Normal cycle |
| `2` | Ration cycle |
| `E` | Expedition |
| `R` | Engineering |
| `M` | Sector map |
| `L` | Cycle history |
| `A` | AI adviser |
| `T` | Toggle AUTO |
| `Q` | Quit |

Disable AUTO mode before using other operator controls.

## Future Vision

### Simulation

The project aims to create a living station with more realistic infrastructure behavior, automated operations, dynamic events, and meaningful operator decisions.

Routine operations should require minimal intervention. The operator monitors the station and responds when necessary.

### Infrastructure Lab

Last Station will also serve as a practical infrastructure and networking lab. Future development will explore:

- Linux server administration.
- Physical and virtual network infrastructure.
- Distributed systems and service communication.
- Network monitoring and troubleshooting.
- Cybersecurity and infrastructure resilience.
- Local AI integration.

The long-term goal is to connect the simulated environment with real infrastructure, combining gameplay with hands-on engineering experience.

These are planned development directions, not currently implemented features.