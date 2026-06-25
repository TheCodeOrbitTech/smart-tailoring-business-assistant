# Smart Tailoring Business Assistant

An advanced, multi-agent AI system designed to streamline operations, manage customer measurement profiling, track fabric inventory, and automate styling recommendations for modern tailoring businesses.

---

## 📌 Problem Statement

Traditional bespoke tailoring businesses grapple with high operational overhead and scheduling inefficiencies. Tailors manually log complex physical measurements, track multi-fabric inventories across multiple registers, draft pattern designs, and manage booking pipelines. A single communication breakdown or misrecorded value can result in ruined material and unsatisfied customers. 

**Smart Tailoring Business Assistant** solves these inefficiencies by deploying specialized AI agents configured with Model Context Protocol (MCP) servers. The system automates measurement extraction, tracks inventory states, coordinates fabric requirements, and handles customer appointments through standard natural language interfaces.

---

## 🚀 Key Features

* **Orchestration Agent (Coordinator)**: Analyzes incoming customer calls, chat messages, or store queries, delegating work to specialized sub-agents.
* **Measurement Profiling (Measurement Agent)**: Parses raw speech-to-text transcripts or customer comments using standard parser algorithms to extract precise sizing information.
* **Smart Inventory Monitoring (Inventory Agent)**: Performs live checks on fabric rolls (silk, cotton, wool), buttons, and lining material, flagging replenishment tasks.
* **Style & Fit Recommender (Design Agent)**: Suggests complementary designs (collars, cuffs, matching linings) based on user selections and fashion trends.
* **Model Context Protocol (MCP) Server**: Provides standardized tool-calling interfaces, enabling external LLM systems to read shop statistics and verify order queues.
* **Interactive Dashboard**: Visual dashboard built using custom responsive CSS and glassmorphism styling for storefront monitoring.

---

## 📁 Folder Structure

The project maintains a modular, decoupled architecture:

```text
smart-tailoring-business-assistant/
├── .env.example             # Example environment variables configuration
├── .gitignore               # Standard Python gitignore rules
├── README.md                # General project guide and documentation
├── requirements.txt         # Project dependencies list
├── main.py                  # CLI and FastAPI Web Server entry point
│
├── agents/                  # Multi-agent coordination and LLM pipelines
│   ├── __init__.py          # Package initialization
│   └── coordinator.py       # Coordinator agent routing logic
│
├── skills/                  # Core algorithms, utility helpers, and agent tools
│   ├── __init__.py          # Package initialization
│   └── measurement_parser.py# Extractor for physical measurement values
│
├── mcp_server/              # Model Context Protocol (MCP) server hooks
│   ├── __init__.py          # Package initialization
│   └── server.py            # FastMCP tooling wrapper
│
├── frontend/                # Custom Web Dashboard UI
│   ├── index.html           # Main user interface template
│   └── style.css            # Custom CSS style system (Dark/Gold glassmorphism)
│
├── data/                    # SQLite database databases and storage resources
│   └── .gitkeep             # Directory placeholder
│
├── docs/                    # Technical plans and architectural schemas
│   └── architecture.md      # Structural diagram and workflows
│
├── tests/                   # Automation unit testing suite
│   ├── __init__.py          # Package initialization
│   └── test_basic.py        # Verification assertions
│
└── assets/                  # Images, design assets, and marketing materials
    └── .gitkeep             # Directory placeholder
```

---

## 🛠️ Installation & Setup Steps

Follow these steps to launch the application locally:

### 1. Prerequisites
Ensure you have **Python 3.10+** installed on your system.

### 2. Clone and Setup Environment
Navigate to your workspace directory and verify configuration templates:
```bash
# Verify the files are in place
ls -la
```

### 3. Create a Virtual Environment
Initialize a clean environment to avoid package version collisions:
```bash
# On Windows (PowerShell/CMD):
python -m venv .venv
.venv\Scripts\activate

# On Linux/macOS:
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Install Dependencies
Install all core libraries, agents, and tooling dependencies:
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Setup Local Settings
Copy the environment template and insert your API keys:
```bash
cp .env.example .env
```
Open the `.env` file and configure `GEMINI_API_KEY`, `OPENAI_API_KEY`, etc.

### 6. Verify with Test Suite
Ensure the parser and agent scaffolding is functional:
```bash
pytest tests/
```

### 7. Run the Application
You can run the application in multiple modes via `main.py`:

* **Interactive CLI Session**:
  ```bash
  python main.py --mode cli
  ```
* **FastAPI Backend REST Server**:
  ```bash
  python main.py --mode api
  ```
* **Model Context Protocol (MCP) Server**:
  ```bash
  python -m mcp_server.server
  ```

To view the frontend workspace, simply open `frontend/index.html` in your browser.

---

## 🔮 Future Scope

1. **Voice-to-Measurement Extraction**: Integrate direct audio streaming tools so tailors can dictate measurements hands-free during customer fittings.
2. **Generative CAD Drafting**: Link the Design Agent with diffusion models to output customized style pattern sketches directly to tailoring plotting machines.
3. **Advanced Scheduling Optimization**: Embed heuristics to schedule custom fittings based on tailor availability, order urgency, and shop capacity.
4. **Suppliers Network Integration**: Automatically trigger order requisitions to external textile suppliers when fabric rolls fall below the minimum threshold.
