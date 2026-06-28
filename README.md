# ✂️ Smart Tailoring Business Assistant

![Smart Tailoring Business Assistant Banner](assets/project_banner.png)

An advanced, multi-agent AI system designed to streamline operations, manage customer measurement profiling, calculate stitching costs, generate invoices, track financials, and provide AI-powered tailoring & design recommendations.

---

## 📌 Problem Statement

Traditional bespoke tailoring businesses grapple with high operational overhead and scheduling inefficiencies. Tailors manually log complex physical measurements, track multi-fabric requirements across various registers, draft pattern designs, and manage delivery timelines. A single communication breakdown or misrecorded value can result in ruined material and unsatisfied customers. 

**Smart Tailoring Business Assistant** solves these inefficiencies by deploying a network of specialized AI agents. The system automates measurement extraction, tracks order states, coordinates financial analytics, manages delivery reminders, and handles design queries through standard natural language interfaces and an interactive dashboard.

---

## 🚀 Key Features

* **Orchestration Agent (Coordinator)**: Analyzes incoming store queries, chat messages, or natural language requests, using Google Gemini to classify intent and route requests to specialized sub-agents.
* **Order Management (Order Agent)**: Full CRUD operations for order records with automated serial order ID generation (e.g., `ORD-001`) and status tracking (`Pending`, `In Progress`, `Completed`, `Cancelled`).
* **Measurement Profiling (Measurement Agent)**: Stores and retrieves detailed customer body measurements (bust, waist, hip, shoulder width, sleeve length, neck size) with automated validation and fit notes.
* **Measurement Parser Skill**: RegEx-based parser extracting numerical dimensions and units case-insensitively from free-text descriptions (supporting connectors like "of", "is", and colons).
* **Cost Estimation & Invoicing (Cost Agent)**: Formula-driven calculator estimating fees based on garment type, fabric type, embroidery level, and customization tier. Generates and persists printable invoices (e.g., `INV-001`).
* **Financial & Expense Tracking (Profit Agent)**: Log expenses under standard categories, calculate total income from completed orders, track net profit/loss, and generate monthly financial reports.
* **Delivery Alerts (Reminder Agent)**: Auto-generates delivery notifications for active orders nearing their target date (within 3 days) or overdue. Supports manual status updates and manual reminders.
* **AI Fashion Consultant (Design Agent)**: Powered by Google Gemini (`gemini-1.5-flash`), providing personalized, context-aware design suggestions, blouse styles, fabrics, color combinations, and outfit combinations.
* **Model Context Protocol (MCP) Server**: FastMCP server exposing core agent capabilities as standardized tool-calling endpoints for external AI models.
* **Multi-Page Web Dashboard**: Streamlit interface containing custom metrics, interactive forms, financial breakdown charts, and secure role-based access control.

---

## 🔒 Security & Authentication

The application features a secure `AuthenticationManager` using **bcrypt** password hashing to manage user login sessions and permission control. Two roles are pre-seeded in the database:
1. **Admin**: Access to all modules, including the restricted **Financial & Profit Analytics** page.
2. **Staff**: Access to order management, customer profiles, cost calculation, design recommendations, and delivery reminders.

---

## 🏛️ System Architecture

The following diagram illustrates the relationship between the dashboard, backend, multi-agent network, skills, and the JSON persistence layer:

![System Architecture Diagram](assets/architecture_diagram.png)

<details>
<summary>📊 View Mermaid Source</summary>

```mermaid
graph TD
    User([Shop Owner / Staff]) <--> Streamlit[Streamlit Web App]
    Streamlit <--> Auth[Authentication Manager]
    Streamlit <--> Agents[Core Agents]
    
    subgraph Core Agents & Skills
        Agents --> OrderAgent[Order Agent]
        Agents --> MeasurementAgent[Measurement Agent]
        Agents --> CostAgent[Cost Agent]
        Agents --> ReminderAgent[Reminder Agent]
        Agents --> ProfitAgent[Profit Agent]
        Agents --> DesignAgent[Design Agent]
        
        MeasurementAgent --> Parser[Measurement Parser Skill]
    end
    
    subgraph Data Layer
        OrderAgent --> OrdersDB[(orders.json)]
        MeasurementAgent --> MeasurementsDB[(measurements.json)]
        CostAgent --> InvoicesDB[(invoices.json)]
        ReminderAgent --> RemindersDB[(reminders.json)]
        ProfitAgent --> ExpensesDB[(expenses.json)]
        ProfitAgent --> ProfitsDB[(profits.json)]
        Auth --> UsersDB[(users.json)]
    end
    
    subgraph External & CLI Interfaces
        CLI[Interactive CLI] <--> Coordinator[Coordinator Agent]
        API[FastAPI REST API] <--> Coordinator
        Coordinator <--> Agents
        Coordinator <--> Gemini[Google Gemini AI]
        DesignAgent <--> Gemini
        
        MCP[MCP Server] <--> Agents
    end
```

</details>

---

## 🤖 Agent Routing Workflow

Natural language inputs processed in CLI or API mode are routed using the Google Gemini classifier inside the `CoordinatorAgent`:

![Agent Routing Workflow Diagram](assets/workflow_diagram.png)

<details>
<summary>📊 View Sequence Diagram Source</summary>

```mermaid
sequenceDiagram
    participant User as User / Client
    participant Coord as Coordinator Agent
    participant Gemini as Google Gemini AI
    participant SubAgent as Target Sub-Agent

    User ->> Coord: Sends Natural Language Query
    Coord ->> Gemini: Classify Intent (Query)
    Note over Gemini: Analyzes query and maps to<br/>one of the supported agents
    Gemini -->> Coord: Returns Agent Name (e.g., MeasurementAgent)
    alt Intent is Supported
        Coord ->> SubAgent: Routes Request (Query)
        SubAgent -->> Coord: Returns Structured Data/Response
        Coord -->> User: Returns success status and response payload
    else Intent is Unknown
        Coord -->> User: Returns unknown_intent status
    end
```

</details>

---

## 📷 Visual Assets

### Project Banner
![Project Banner](assets/project_banner.png)

### System Architecture
![Architecture Diagram](assets/architecture_diagram.png)

### Agent Routing Workflow
![Workflow Diagram](assets/workflow_diagram.png)

### Application Screenshots
Here are high-fidelity screenshots showcasing the Smart Tailoring Business Assistant interface:

#### 1. Main Dashboard
Displays total orders, active clients, monthly revenue overview, recent order listings, and delivery reminders.
![Dashboard Screenshot](assets/screenshots/dashboard.png)

#### 2. Order Management Board
A Kanban-style project tracking board for pending, active, ready, and completed stitching orders.
![Order Management Screenshot](assets/screenshots/order_management.png)

#### 3. Profit & Financial Analytics (Admin)
Detailed revenue vs expenses trendlines, cost structures, and monthly growth calculations.
![Profit Report Screenshot](assets/screenshots/profit_report.png)

#### 4. AI Design assistant
AI conversational assistant for customized style parameters, fabric recommendations, and fit types.
![Design Recommendation Screenshot](assets/screenshots/design_recommendation.png)

---

## 📁 Directory Structure

```text
smart-tailoring-business-assistant/
├── .env                     # Local environment settings (GEMINI_API_KEY, host, port)
├── .env.example             # Example environment variable template
├── .gitignore               # Standard git exclusions (databases, credentials, caches)
├── README.md                # Project details, setup guides, and architecture (this file)
├── requirements.txt         # Project package requirements list
├── main.py                  # CLI, REST API, MCP, and Streamlit startup hub
│
├── agents/                  # Cognitive loops, database agents, and AI routing
│   ├── __init__.py          # Module exports
│   ├── coordinator.py       # Legacy coordinator placeholder
│   ├── coordinator_agent.py # Intent-classifier routing using Gemini
│   ├── cost_agent.py        # Pricing formulas, invoice generation & lookup
│   ├── design_agent.py      # Fashion design recommendations powered by Gemini
│   ├── measurement_agent.py # Customer sizing profiles CRUD
│   ├── order_agent.py       # Sizing orders CRUD
│   ├── profit_agent.py      # Expenses recorder & financial report calculator
│   └── reminder_agent.py    # Overdue order tracker & scheduler alerts
│
├── skills/                  # Procedural logic and utility skills
│   ├── __init__.py          # Module exports
│   └── measurement_parser.py# RegEx-based physical dimension parser
│
├── mcp_server/              # Model Context Protocol support
│   ├── __init__.py          # Module exports
│   └── server.py            # FastMCP server wrapping agent tools
│
├── frontend/                # Streamlit Web App and Styling
│   ├── app.py               # Main login portal & global navigation layout
│   ├── auth.py              # AuthenticationManager with bcrypt
│   ├── index.html           # Legacy static layout
│   ├── style.css            # Legacy stylesheet
│   └── pages/               # Multi-page dashboard modules
│       ├── dashboard.py     # KPIs metric dashboard
│       ├── design_recommendations.py # AI fashion recommender interface
│       ├── invoices.py      # stitching calculator and bill logs
│       ├── measurements.py  # Sizing profiles logging & lookup
│       ├── orders.py        # Orders tracker CRUD
│       ├── profit_analytics.py # Financial logger & monthly profit reporter (Admin-only)
│       └── reminders.py     # Overdue and upcoming delivery alerts
│
├── data/                    # Local JSON persistence databases
│   ├── expenses.json        # Expense tracker log
│   ├── orders.json          # Tailoring order details DB
│   └── profits.json         # Past generated monthly reports
│
├── docs/                    # Architectural documents
│   └── architecture.md      # Topology details
│
└── tests/                   # Automated pytest suite
    ├── __init__.py          # Test configuration
    ├── test_auth.py         # AuthenticationManager tests
    ├── test_basic.py        # Parser tests
    ├── test_coordinator_agent.py # Intent classification mocks
    ├── test_cost_agent.py   # Pricing calculations
    ├── test_design_agent.py # AI fashion recommendation mocks
    ├── test_frontend.py     # Auth session seeding checks
    ├── test_integration.py  # End-to-end multi-agent workflow tests
    ├── test_mcp_server.py   # FastMCP server tool unit tests
    ├── test_measurement_agent.py # Measurements CRUD
    ├── test_order_agent.py       # Orders CRUD
    ├── test_profit_agent.py      # Expense & report calculations
    └── test_reminder_agent.py    # Alert timing tests
```

---

## 🛠️ Installation & Setup

### 1. Prerequisites
Ensure you have **Python 3.10+** installed on your system.

### 2. Set Up Virtual Environment
Create and activate an isolated development environment:
```bash
# Windows (PowerShell/CMD):
python -m venv .venv
.venv\Scripts\activate

# Linux/macOS:
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your Gemini API key:
```bash
# Windows (CMD):
copy .env.example .env

# Windows (PowerShell) / Linux / macOS:
cp .env.example .env
```
Ensure `.env` contains:
```env
GEMINI_API_KEY=your_actual_gemini_api_key
HOST=0.0.0.0
PORT=8000
LOG_LEVEL=INFO
DEBUG=true
```

---

## 🚀 Running the Assistant

You can launch the application in various modes using `main.py`:

### A. Streamlit Frontend Dashboard (Recommended)
This starts the visual multi-page dashboard:
```bash
python main.py
# Or directly:
streamlit run frontend/app.py
```
Open your browser and navigate to `http://localhost:8501`. Log in with:
* **Admin**: Username `admin` / Password `admin123`
* **Staff**: Username `staff` / Password `staff123`

### B. Verification Health Check
Validates imports, environment setups, and skills functionality:
```bash
python main.py --mode verify
```

### C. Interactive CLI Agent
Start an interactive natural language chat session (requires a valid `GEMINI_API_KEY`):
```bash
python main.py --mode cli
```

### D. FastAPI Backend Server
Starts a REST API server exposing intent routing:
```bash
python main.py --mode api
```
Access docs at `http://localhost:8000/docs`.

### E. Model Context Protocol (MCP) Server
Launches the FastMCP protocol server to connect other agent clients:
```bash
python main.py --mode mcp
# Or:
python mcp_server/server.py
```

---

## 🧪 Running Tests

Run the full pytest suite to verify agent logic, databases, cost models, and integration pathways:
```bash
pytest
```
*Design Agent and Coordinator Agent tests mock the Gemini API and do not consume API quotas.*
