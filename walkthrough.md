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

### Premium UI Mockup:
A visual mockup of the dashboard metrics and financial charts has been generated and saved under:
`file:///C:/Users/DELL/.gemini/antigravity/brain/9ec5d214-4136-47d9-8898-91a981af834a/dashboard_mockup_1782447043071.png`

Please make sure to copy this image to the `assets/` directory if you wish to check it in as a reference.
