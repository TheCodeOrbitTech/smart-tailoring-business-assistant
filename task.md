# Smart Tailoring Business Assistant — Task Tracker

## Phase 1: Project Bootstrap
- [x] Create project directory structure
- [x] Add `README.md`, `main.py`, `requirements.txt`, `.env.example`, `.gitignore`

## Phase 2: Core Agents

### OrderAgent (`agents/order_agent.py`)
- [x] Implement `Order` dataclass / model
- [x] Implement `OrderAgent` with full CRUD operations
- [x] Add input validation (`OrderValidationError`, `OrderNotFoundError`)
- [x] Persist data to `data/orders.json`
- [x] Write unit tests in `tests/test_order_agent.py`
- [x] Export classes in `agents/__init__.py`

### MeasurementAgent (`agents/measurement_agent.py`)
- [x] Implement `Measurement` dataclass / model
- [x] Implement `MeasurementAgent` with add / get / update / delete operations
- [x] Add validation (`MeasurementValidationError`, `MeasurementNotFoundError`)
- [x] Persist data to `data/measurements.json`
- [x] Write unit tests in `tests/test_measurement_agent.py`
- [x] Export classes in `agents/__init__.py`

### CostAgent (`agents/cost_agent.py`)
- [x] Implement `Invoice` model
- [x] Implement `CostAgent` with cost estimation and invoice generation
- [x] Add validation (`CostValidationError`, `InvoiceNotFoundError`)
- [x] Persist data to `data/invoices.json`
- [x] Write unit tests in `tests/test_cost_agent.py`
- [x] Export classes in `agents/__init__.py`

### ReminderAgent (`agents/reminder_agent.py`)
- [x] Implement `Reminder` model
- [x] Implement `ReminderAgent` with pending / overdue / upcoming tracking
- [x] Add validation (`ReminderValidationError`, `ReminderNotFoundError`)
- [x] Integrate with `data/orders.json` and `data/reminders.json`
- [x] Write unit tests in `tests/test_reminder_agent.py`
- [x] Export classes in `agents/__init__.py`

### ProfitAgent (`agents/profit_agent.py`)
- [x] Implement `Expense` and `ProfitReport` models
- [x] Implement `ProfitAgent` with income / expense / profit analysis
- [x] Add validation (`ProfitValidationError`, `ExpenseNotFoundError`, `ProfitReportNotFoundError`)
- [x] Persist data to `data/expenses.json` and `data/profits.json`
- [x] Write unit tests in `tests/test_profit_agent.py`
- [x] Export classes in `agents/__init__.py`

### DesignAgent (`agents/design_agent.py`)
- [x] Implement `DesignContext` dataclass
- [x] Implement `DesignAgent` powered by Google Gemini API
- [x] Add methods: `suggest_blouse_design`, `suggest_dress_style`, `suggest_fabric`,
      `suggest_color_combinations`, `suggest_outfit_ideas`,
      `generate_complete_design_recommendation`
- [x] Secure API key loading via `python-dotenv`
- [x] Add custom exceptions (`DesignAgentError`, `DesignAgentAPIError`, `DesignAgentConfigError`)
- [x] Write unit tests with mocked Gemini in `tests/test_design_agent.py`
- [x] Export classes in `agents/__init__.py`

## Phase 3: Coordinator Agent

### CoordinatorAgent (`agents/coordinator_agent.py`)
- [x] Implement `CoordinatorAgent` class
- [x] Load Gemini API key securely via `python-dotenv`
- [x] Implement `classify_intent(query)` — Gemini-powered intent classification
- [x] Implement `route_request(agent_name, query)` — delegate to target agent
- [x] Implement `process_user_query(query)` — end-to-end pipeline method
- [x] Support all six agents: Order, Measurement, Cost, Reminder, Profit, Design
- [x] Add custom exceptions:
      `CoordinatorAgentError`, `CoordinatorAgentConfigError`,
      `CoordinatorAgentAPIError`, `UnknownIntentError`
- [x] Lazy agent instantiation (dependency injection for testability)
- [x] Write mocked unit tests in `tests/test_coordinator_agent.py`
- [x] Update `agents/__init__.py` to export all coordinator symbols

## Phase 4: Frontend Streamlit Dashboard
- [x] Create login integration using AuthenticationManager
- [x] Restrict access using roles (Admin and Staff)
- [x] Develop Business Overview Dashboard page with metrics and charts
- [x] Develop Order CRUD controls page
- [x] Develop Measurement profiling page
- [x] Develop stitching Calculator & Invoicing page
- [x] Develop AI Design Recommendation assistant page
- [x] Develop Profit Analytics & Expense Tracker page (Admin-only restricted)
- [x] Develop Delivery Reminders control page
- [x] Create frontend verification tests (`tests/test_frontend.py`)

## Phase 5: MCP Server
- [x] Implement MCP server in `mcp_server/server.py` using FastMCP
- [x] Expose core agent capabilities as MCP tools
- [x] Implement unit tests in `tests/test_mcp_server.py`
- [x] Update `walkthrough.md` with MCP documentation

## Phase 6: Final Audits, Refinement & Delivery
- [x] Verify integration structure and imports statically
- [x] Audit role-based authorization across all frontend views
- [x] Confirm secure loading of Gemini API key from environment
- [x] Generate premium UI dashboard mockup assets
- [x] Write comprehensive, accurate README.md documentation
- [x] Package delivery walkthrough and final operation guides
