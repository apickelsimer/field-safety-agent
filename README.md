# Field Workforce Safety AI Assistant

An AI-powered field workforce safety assistant built with Google ADK (Agent Development Kit) and the A2A (Agent-to-Agent) protocol, featuring rich interactive UI rendering powered by [A2UI](https://github.com/google/A2UI) — serving **v0.9** to custom React/Lit client shells and **v0.8** to Gemini Enterprise (GE) from a single backend.

## Table of Contents
- [System Description](#system-description)
- [High-Level Architecture](#high-level-architecture)
- [Detailed Architecture](#detailed-architecture)
- [Data Flow](#data-flow)
- [Project Structure](#project-structure)
- [Requirements](#requirements)
- [Private Package Registry](#private-package-registry)
- [Local Testing](#local-testing)
- [Cloud Deployment](#cloud-deployment)
- [Commands Reference](#commands-reference)
- [Key Technologies](#key-technologies)

## System Description

This application demonstrates a full-stack AI agent architecture for real-time field workforce safety where:

- A **Gemini-powered root agent** orchestrates multiple domain tools to fetch work order details, assess site hazards, retrieve live weather forecasts, and check emergency alerts.
- The backend exports two complementary agents in [`app/agent.py`](file:///usr/local/google/home/apickelsimer/Projects/agents/field-safety/app/agent.py):
  1. **Conversational Safety Supervisor Agent (`conversational_agent` / `root_agent`)**: Generates natural language responses and HTML Safety Briefings for field personnel.
  2. **Interactive A2UI Agent (`a2ui_agent`)**: Renders rich, mobile-friendly interactive widgets (work orders, checklists, maps) optimized for both custom frontend shells and Gemini Enterprise.
- The backend communicates via the **A2A protocol** (JSON-RPC) and supports both **A2UI v0.8** (`beginRendering` / `surfaceUpdate`) and **A2UI v0.9** (`createSurface` / `updateDataModel` / `updateComponents`).
- Follows strict **A2UI Intent-Based Workflows**, using deterministic UI short-circuiting (`before_model_callback`) and modular JSONL example templates ([`app/a2ui_examples.py`](file:///usr/local/google/home/apickelsimer/Projects/agents/field-safety/app/a2ui_examples.py)) to ensure fast, reliable interface rendering without LLM loop overhead.

## High-Level Architecture

```mermaid
graph TB
    User([Field Technician / Safety Officer]) --> FE["GE UI App or <br/>React / Lit Frontend<br/>(A2UI Renderer)"]

    FE -->|"A2A / JSON-RPC / WebSocket"| BE

    subgraph CloudRun["GCP Cloud Run / Vertex AI Reasoning Engine"]
        BE["FastAPI / ADK Backend"]
        Supervisor["Safety Supervisor Agent"]
        A2UIAgent["A2UI Agent (v0.8 & v0.9)"]
        Tools["location_hazards_tool<br/>weather_forecast_tool<br/>emergency_alerts_tool"]

        BE --> Supervisor
        BE --> A2UIAgent
        Supervisor -->|"Tool calls"| Tools
        A2UIAgent -->|"Tool calls"| Tools
        A2UIAgent -->|"v0.9: createSurface + updateDataModel<br/>v0.8: beginRendering + surfaceUpdate"| BE
    end

    BE -->|"Text + A2UI Blueprints + HTML Briefings"| FE
    Tools -->|"Query Hazards & Incidents"| DB[(GCP Firestore)]
    Tools -->|"Live Weather API"| WX["Open-Meteo REST API"]
    Tools -->|"Proximity Warnings"| EM["VicEmergency GeoJSON API"]

    style User fill:#e8f5e9
    style FE fill:#e3f2fd
    style BE fill:#fff3e0
    style Supervisor fill:#fce4ec
    style A2UIAgent fill:#fce4ec
    style Tools fill:#fce4ec
    style DB fill:#f3e5f5
    style WX fill:#e8f5e9
    style EM fill:#ffebee
    style CloudRun stroke-dasharray:5 5,fill:#fafafa
```

## Detailed Architecture

```mermaid
graph TB
    subgraph "Frontend (React & Lit Components)"
        Browser[Client Browser / Mobile App]
        AppShell[A2UI App Shell / WS Client]
        Surface[A2UI Surface Renderer]
        CustomComp[Custom Components<br/>UnifiedMap, WorkOrderDetails, PPE Checklists]
        Browser --> AppShell
        AppShell --> Surface
        Surface --> CustomComp
    end

    subgraph "A2A & API Protocol Layer"
        Client[A2A JSON-RPC / WS Client]
        Handler[FastAPI Request Handler]
        AppShell -->|"WebSocket / POST /api"| Client
        Client -->|"JSON-RPC / WS Events"| Handler
    end

    subgraph "Backend (ADK + A2A Runtime)"
        Executor[AgentExecutor & Session Service]
        Runner[ADK Workflow Runner]
        Handler --> Executor
        Executor --> Runner
    end

    subgraph "Root Agents (Gemini)"
        ConvAgent[conversational_agent<br/>Safety Briefing Supervisor]
        UIOrchestrator[a2ui_agent<br/>Interactive A2UI Orchestrator]
        Runner --> ConvAgent
        Runner --> UIOrchestrator
    end

    subgraph "Domain Tools"
        LocTool[location_hazards_adk_tool]
        WxTool[weather_forecast_adk_tool]
        EmTool[emergency_alerts_adk_tool]
        ConvAgent -->|"Tool Call"| LocTool
        ConvAgent -->|"Tool Call"| WxTool
        ConvAgent -->|"Tool Call"| EmTool
        UIOrchestrator -->|"Tool Call"| LocTool
        UIOrchestrator -->|"Tool Call"| WxTool
        UIOrchestrator -->|"Tool Call"| EmTool
    end

    subgraph "Data & External Services"
        Firestore[(GCP Firestore DB<br/>Work Orders, Hazards, Controls)]
        OpenMeteo[Open-Meteo Weather API]
        VicEmergency[VicEmergency Alerts API]

        LocTool --> Firestore
        WxTool --> OpenMeteo
        EmTool --> VicEmergency
    end

    subgraph "A2UI Message Flow"
        direction TB
        subgraph V09["v0.9 (Lit / React shell)"]
            direction LR
            CS[createSurface] --> UDM[updateDataModel]
            UDM --> UC[updateComponents]
        end
        subgraph V08["v0.8 (Gemini Enterprise)"]
            direction LR
            BR[beginRendering] --> SU[surfaceUpdate]
        end
    end
```

## Data Flow

```mermaid
sequenceDiagram
    autonumber
    actor Tech as Field Technician
    participant FE as React / Lit Frontend
    participant BE as FastAPI Backend
    participant Agent as ADK Root Agent
    participant LocTool as Location Hazards Tool
    participant WxTool as Weather Tool
    participant EmTool as Emergency Alerts Tool
    participant DB as GCP Firestore DB

    Tech->>FE: Select Work Order (WO001) & Click "Perform Safety Check"
    FE->>BE: WebSocket Connect & Send {workOrder: "WO001", model: "gemini-2.0-flash"}
    BE->>Agent: Execute agent workflow (run_workflow)

    Agent-->>BE: Yield Trace: 🚀 ADK Agent Initialized
    BE-->>FE: WS Event: Trace Log (Supervisor)

    Agent->>LocTool: fetch_location_alerts('WO001')
    LocTool->>DB: Query WorkOrders, Site Hazards & Control Measures
    DB-->>LocTool: Return Hazards, Control Measures & Past Incidents
    LocTool-->>Agent: Location Summary JSON
    Agent-->>BE: Yield Trace: 🏢 Hazards Analyzed

    Agent->>WxTool: fetch_weather_forecast(lat, long, datetime)
    WxTool-->>Agent: Live Weather JSON (Temp, Wind, Humidity)
    Agent-->>BE: Yield Trace: 🌤️ Weather Forecast Retrieved

    Agent->>EmTool: fetch_emergency_alerts(lat, long)
    EmTool-->>Agent: Proximity Warnings (20km Radius)
    Agent-->>BE: Yield Trace: 🚨 Emergency Alerts Checked

    Agent->>Agent: Synthesize Findings & Construct A2UI / HTML Response
    Agent-->>BE: Yield Event: {type: "final", safetyCheckResponse: "<html/A2UI payload>"}
    BE-->>FE: WS Event: Final Safety Briefing & A2UI Surfaces
    FE->>Tech: Render Interactive Safety Briefing, Map & PPE Checklist
```

## Project Structure

```
field-safety/
├── app/                        # Backend agent and application code
│   ├── agent.py                # Root agent entrypoint exporting conversational & A2UI agents
│   ├── a2ui_agent.py           # A2UI agent implementation with catalog provider & callbacks
│   ├── adk_agent.py            # Conversational ADK supervisor agent instructions & setup
│   ├── agent_executor.py       # A2A executor handling request execution & event processing
│   ├── main.py                 # FastAPI / Uvicorn server entry point
│   ├── tools.py                # Domain tools: location hazards, weather forecast, emergency alerts
│   ├── a2ui_examples.py        # Modular A2UI v0.8 / v0.9 JSONL example templates
│   ├── resources.py            # Field safety resources and catalog providers
│   ├── catalog_schemas/        # A2UI catalog definitions (JSON Schema)
│   │   ├── 0.8/                # v0.8 catalog schemas for Gemini Enterprise
│   │   └── 0.9/                # v0.9 catalog schemas for Lit / React shells
│   └── app_utils/              # Utilities for telemetry, typing, and logging
├── frontend/                   # React / Lit web application client
│   ├── src/
│   │   ├── components/         # UI components (UnifiedMap, WorkOrderDetails, A2UIRenderer)
│   │   ├── lib/                # A2A client and API utilities
│   │   ├── routes/             # App routing (Root, Error views)
│   │   └── types/              # TypeScript interfaces and data types
│   ├── index.html
│   ├── package.json
│   └── vite.config.ts
├── tests/                      # Comprehensive test suite
│   ├── unit/                   # Unit tests for tools and executor
│   ├── integration/            # End-to-end and server integration tests
│   └── eval/                   # Agent evaluation datasets and configs
├── documentation/              # Architecture diagrams, guides, and reference examples
│   ├── diagrams/               # Architecture and publishing workflow diagrams & SVGs
│   └── docs/                   # Guides (e.g., A2UI Gemini Enterprise integration guide)
├── scripts/                    # Deployment, validation, and diagram generation scripts
├── terraform/                  # Infrastructure as Code (GCP Cloud Run, Firestore, IAM)
├── GEMINI.md                   # AI-assisted development and operational guide
├── Makefile                    # Make shortcuts for test, lint, run, and deploy
└── pyproject.toml              # Python project dependencies (managed by uv)
```

## Requirements

Before you begin, ensure you have:
- **uv**: Python package manager used for all dependency management — [Install](https://docs.astral.sh/uv/getting-started/installation/)
- **google-agents-cli**: Google Agents CLI — Install via `uv tool install google-agents-cli`
- **Node.js**: For frontend development and build (v18+)
- **Google Cloud SDK**: For GCP services and authentication — [Install](https://cloud.google.com/sdk/docs/install)
- **Google Cloud Project** with the following APIs enabled:
  - Vertex AI API
  - Cloud Run API
  - Firestore API (Native mode)

## Private Package Registry

By default, this project resolves all Python packages from [PyPI](https://pypi.org). If you are working in an environment that requires a private Artifact Registry (such as Google Cloudtop), add the following index configuration to `pyproject.toml`:

```toml
[[tool.uv.index]]
name = "ah-3p-staging-python"
url = "https://us-python.pkg.dev/artifact-foundry-prod/ah-3p-staging-python/simple/"
```

Then regenerate the lockfile:

```bash
rm uv.lock && uv lock
```

> [!WARNING]
> The `uv.lock` file pins download URLs to whichever registry was used during `uv lock`. A lockfile generated against a private registry will fail in environments without registry credentials (such as Docker or Cloud Build), and vice versa. Always regenerate your lockfile when switching between registries.

## Local Testing

### 1. Set up environment

Install backend dependencies and set up your local GCP environment:

```bash
# Install Python dependencies using agents-cli and uv
agents-cli install

# Copy environment example file and configure variables
cp .env.example .env

# Set your GCP project and authenticate
gcloud config set project <your-project-id>
gcloud auth application-default login
```

### 2. Run with Agents CLI Playground

Launch the interactive local development environment:

```bash
agents-cli playground
```

### 3. Run Backend Server & Frontend Dev Server

To run the full FastAPI backend server locally:

```bash
# Start backend server on port 8080 (auto-reloads on save)
make run
```

To run the React frontend dev server:

```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at `http://localhost:5173` (or the configured Vite port), connecting to your local backend API.

## Cloud Deployment

### Deploy to Agent Runtime & Cloud Run

You can deploy the agent directly to GCP Agent Runtime using the CLI:

```bash
# Set your active GCP project
gcloud config set project <your-project-id>

# Deploy using agents-cli
agents-cli deploy

# Or deploy directly to Cloud Run via the generic source deployment script
./scripts/deploy_cloudrun.sh <your-project-id> us-central1
```

> [!IMPORTANT]
> **Human Approval Required**: Deploying to development or production environments requires explicit confirmation. Review your target environment settings before running deployment commands.

### Publish to Gemini Enterprise (GE) App

To publish your deployed agent to the Gemini Enterprise App workspace:

```bash
agents-cli publish gemini-enterprise \
  --gemini-enterprise-app-id <your-ge-app-id> \
  --display-name "Field Workforce Safety Assistant" \
  --description "Provides real-time safety briefings, hazard checks, weather forecasts, and emergency alerts." \
  --registration-type adk
```

### Set Up Infrastructure & CI/CD

To provision project infrastructure (Terraform) or configure automated CI/CD pipelines:

```bash
# Set up single-project infrastructure
agents-cli infra single-project

# Or configure full CI/CD pipeline and infrastructure
agents-cli infra cicd
```

## Commands Reference

| Command | Description |
|---------|-------------|
| `agents-cli install` | Install all dependencies using `uv` |
| `agents-cli playground` | Launch interactive local development playground |
| `agents-cli lint` / `make lint` | Run code quality and ruff lint checks |
| `uv run pytest tests/unit tests/integration` / `make test` | Run unit and integration tests |
| `agents-cli eval run` | Run evaluation against curated evalsets |
| `make run` | Launch FastAPI backend server locally (`0.0.0.0:8080`) |
| `make docker-build` | Build backend Docker container image |
| `agents-cli deploy` / `make deploy` | Deploy agent to GCP Agent Runtime / Cloud Run |
| `./scripts/deploy_cloudrun.sh` | Deploy generic source-based container image directly to Cloud Run |
| `agents-cli publish gemini-enterprise` | Register and publish agent to Gemini Enterprise App |
| `agents-cli scaffold enhance` | Add deployment targets, Terraform, or CI/CD to project |
| `agents-cli scaffold upgrade` | Upgrade project scaffolding while preserving customizations |

## Key Technologies

- **[Google ADK](https://google.github.io/adk-docs/)** — Google Agent Development Kit for building robust AI agents
- **[A2A Protocol](https://a2aprotocol.ai/)** — Agent-to-Agent interoperability protocol (JSON-RPC / WebSocket)
- **[A2UI](https://github.com/google/A2UI)** — Agent-driven UI specification supporting both v0.8 and v0.9 rendering
- **[Vertex AI Reasoning Engine](https://cloud.google.com/vertex-ai/docs/reasoning-engine/overview)** — Managed runtime for deploying and scaling agent workflows
- **[Gemini](https://ai.google.dev/)** — Google's advanced multimodal LLMs powering reasoning and tool orchestration
- **[React](https://react.dev/) & [Lit](https://lit.dev/)** — Modern frontend frameworks for rendering responsive web components and A2UI surfaces
- **[FastAPI](https://fastapi.tiangolo.com/)** — High-performance Python web framework serving API endpoints and WebSocket channels
- **[GCP Firestore](https://cloud.google.com/firestore)** — NoSQL document database storing real-time work orders, hazard inventories, and safety logs
