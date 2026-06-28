# Smart Tailoring Business Assistant — Development Walkthrough

This document records the system architecture, implementations, and manual verification steps for each component of the Smart Tailoring Business Assistant.

---

## 🏛️ System Overview

The system is structured as a decoupled multi-agent network where each agent handles a specific business domain. The **CoordinatorAgent** functions as the natural language interface, routing user queries to the appropriate agent. The **Streamlit Frontend** is the user dashboard, and the **MCP Server** serves as an API interface for external LLMs.

---

## 🔐 Security & Role-Based Access Control

The project uses `AuthenticationManager` (backed by **bcrypt** password hashing) to seed and manage user access via `data/users.json`. 

### Access Control Rules:
* **Admin** Role: Granted full access to all pages. Specifically, they can access the `Profit Analytics` page to record business expenses and calculate monthly net profits.
* **Staff** Role: Permitted to access orders, customer sizing profiles, cost calculations, AI design recommendations, and delivery reminders. However, they are blocked from accessing `Profit Analytics` (a permission warning is rendered and page rendering halts).

### Default Logins:
* Admin: `admin` / `admin123`
* Staff: `staff` / `staff123`

---

## 🛠️ Verification & Test Suite

The project includes a robust automated test suite containing unit tests and integration tests.

### Running Pytest
To execute all tests (which run in full isolation using mock databases and mock Gemini API calls):
```bash
pytest tests/ -v
```

### Verified Test Cases:
1. **test_auth.py**: Asserts that `AuthenticationManager` correctly registers, validates, hashes passwords, and authenticates roles.
2. **test_basic.py**: Asserts that the RegEx parser in `skills/measurement_parser.py` extracts size dimensions accurately.
3. **test_order_agent.py**: Verifies full CRUD operation database transactions and status checks.
4. **test_measurement_agent.py**: Verifies sizing records CRUD, validations, and lookup features.
5. **test_cost_agent.py**: Tests price estimation math and invoice serial generation.
6. **test_reminder_agent.py**: Tests target dates tracking, identifying overdue, and upcoming orders.
7. **test_profit_agent.py**: Tests expense logs, total income calculation from orders, and monthly financial summaries.
8. **test_design_agent.py**: Tests Google Gemini fashion consultation suggestions under standard contexts.
9. **test_coordinator_agent.py**: Verifies the intent classification routing.
10. **test_mcp_server.py**: Asserts that FastMCP tools correctly invoke the backend agent capabilities.
11. **test_integration.py**: End-to-end multi-agent workflow tests.

---

## 🌐 FastAPI REST API Verification

The FastAPI server provides REST endpoints for AI chat orchestration.

### Launching the REST API:
```bash
python main.py --mode api
```
Access the interactive documentation at `http://localhost:8000/docs`.

### Key Endpoints:
* `GET /`: Root check returning server status.
* `GET /health`: Health monitor returning list of supported agents.
* `POST /api/chat`: Accepts a natural language query payload (`{"message": "..."}`) and routes it dynamically through `CoordinatorAgent`.

---

## ⚡ MCP Server Verification

The Model Context Protocol server exposes agent operations as standard tools for external AI clients.

### Launching the MCP Server:
```bash
python main.py --mode mcp
```
Or standalone:
```bash
python mcp_server/server.py
```

Exposed FastMCP tools include:
* `save_order(...)`
* `get_order(...)`
* `save_measurements(...)`
* `get_measurements(...)`
* `estimate_cost(...)`
* `generate_invoice(...)`
* `check_delivery_status(...)`
* `calculate_profit(...)`
* `suggest_design(...)`

---

## 📊 Streamlit Frontend Verification

The UI is built with multi-page Streamlit pages.

### Launching the Dashboard:
```bash
python main.py
# Or directly:
streamlit run frontend/app.py
```

### Premium UI Mockup & Screenshots:
A set of high-fidelity, professional application screenshots has been generated to showcase the user experience of the Smart Tailoring Business Assistant. These are saved under the [assets/screenshots/](file:///c:/Users/DELL/OneDrive/Dokumen/smart%20tailoring%20business%20assistant/assets/screenshots) folder:

1. **Dashboard** ([dashboard.png](file:///c:/Users/DELL/OneDrive/Dokumen/smart%20tailoring%20business%20assistant/assets/screenshots/dashboard.png)): Displays primary tailoring business KPIs, order status distribution (donut chart), monthly revenue overview (bar chart), recent orders table, and delivery reminder panel.
2. **Order Management** ([order_management.png](file:///c:/Users/DELL/OneDrive/Dokumen/smart%20tailoring%20business%20assistant/assets/screenshots/order_management.png)): A modern Kanban-style board tracking orders across categories (Pending, In Progress, Ready for Delivery, Completed) with detailed order cards, priority tags, and sizing specs.
3. **Profit Report** ([profit_report.png](file:///c:/Users/DELL/OneDrive/Dokumen/smart%20tailoring%20business%20assistant/assets/screenshots/profit_report.png)): Net profit analytics showing monthly revenue vs expense line charts, expense breakdown donut charts, top performing garment type ranking, and monthly profit summary margins.
4. **Design Recommendation** ([design_recommendation.png](file:///c:/Users/DELL/OneDrive/Dokumen/smart%20tailoring%20business%20assistant/assets/screenshots/design_recommendation.png)): Shows active interaction with the AI Fashion Agent, conversational chat dialogue, AI pick confidence metrics, fabric selections, and client profile tuning parameters.
