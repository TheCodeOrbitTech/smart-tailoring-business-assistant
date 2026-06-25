# System Architecture Guide

Welcome to the **Smart Tailoring Business Assistant** architecture guide. This document outlines how agents, tools, databases, and the front-end coordinate to serve users.

---

## 1. System Topology

```mermaid
graph TD
    User([Tailoring Shop Owner / Customer]) <--> Frontend[Web Dashboard / CLI Interface]
    Frontend <--> Backend[FastAPI Application Gateway]
    
    subgraph Multi-Agent Network
        Backend <--> Coordinator[Coordinator Agent]
        Coordinator <--> MeasurementAgent[Measurement Agent]
        Coordinator <--> InventoryAgent[Inventory Agent]
        Coordinator <--> PatternAgent[Design & Pattern Agent]
    end
    
    subgraph Tooling & Integrations
        MeasurementAgent <--> MeasurementParser[Measurement Parser Skill]
        InventoryAgent <--> Db[(SQLite / Database)]
        PatternAgent <--> MCP[MCP Server Tools]
    end
```

---

## 2. Component Directory Breakdown

- **`agents/`**: Houses agent definitions and cognitive loops. The **Coordinator Agent** acts as the central router, parsing incoming requests and activating downstream specialized agents (e.g., `MeasurementAgent`, `InventoryAgent`).
- **`skills/`**: Reusable modules, algorithms, and prompt definitions. These act as raw capabilities (or tools) that agents can call. Examples: `measurement_parser.py` extracts dimensions from sentences, while `scheduler.py` registers tailor bookings.
- **`mcp_server/`**: Implementations of the **Model Context Protocol (MCP)**, allowing external agents or client environments to inspect the tailoring status, access tools, and view data repositories through standardized schemas.
- **`frontend/`**: The dashboard interface constructed using HTML, JavaScript, and custom styling to offer live monitoring of order queues, agent reasoning outputs, and visual inventory levels.
- **`data/`**: The localized filesystem store. Houses SQLite databases (`tailoring_assistant.db`), CSV exports, or temporary session assets.
- **`docs/`**: Comprehensive guides, setup materials, user manuals, and API endpoints documentation.
- **`tests/`**: Automated verification test suites leveraging `pytest`. Checks agent routing, skill math accuracy, and database transactions.
- **`assets/`**: Graphic resources, design assets, and logos utilized across the web UI or documentation.

---

## 3. Communication Sequences

### Order Placement Example
1. The User writes in the chatbot: *"I want to book a suit stitching for John. His chest is 42 inches and waist is 36 inches."*
2. **CoordinatorAgent** breaks the request down into two subtasks:
   - Extract measurements and log customer info.
   - Check if suit fabrics (e.g., wool) are in stock.
3. **CoordinatorAgent** calls the **MeasurementAgent**, passing the query. The Measurement Agent runs the `measurement_parser` skill, validating chest: 42, waist: 36, and returns a verified data payload.
4. **CoordinatorAgent** calls **InventoryAgent** to check fabric. The Inventory Agent queries the local database or via the MCP server, confirming fabric status.
5. The result is returned to the user, confirming the order and booking.
