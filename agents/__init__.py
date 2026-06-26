"""
Agents module containing definition of individual tailoring assistant agents.

CoordinatorAgent is imported lazily to avoid requiring GEMINI_API_KEY at
import time, which would break all tests and pages that don't need it.
All other agents are imported eagerly since they have no external dependencies
at import time.
"""

from agents.order_agent import Order, OrderAgent, OrderValidationError, OrderNotFoundError
from agents.measurement_agent import (
    Measurement,
    MeasurementAgent,
    MeasurementValidationError,
    MeasurementNotFoundError,
)
from agents.cost_agent import (
    Invoice,
    CostAgent,
    CostValidationError,
    InvoiceNotFoundError,
)
from agents.reminder_agent import (
    Reminder,
    ReminderAgent,
    ReminderValidationError,
    ReminderNotFoundError,
)
from agents.profit_agent import (
    Expense,
    ProfitReport,
    ProfitAgent,
    ProfitValidationError,
    ExpenseNotFoundError,
    ProfitReportNotFoundError,
)
from agents.design_agent import (
    DesignAgent,
    DesignContext,
    DesignAgentError,
    DesignAgentAPIError,
    DesignAgentConfigError,
)

# CoordinatorAgent and related symbols are imported here for convenience but
# are NOT instantiated at module load time. Importing the class itself is safe;
# instantiation requires GEMINI_API_KEY.
from agents.coordinator_agent import (
    CoordinatorAgent,
    CoordinatorAgentError,
    CoordinatorAgentConfigError,
    CoordinatorAgentAPIError,
    UnknownIntentError,
    SUPPORTED_AGENTS,
)

__all__ = [
    # Coordinator
    "CoordinatorAgent",
    "CoordinatorAgentError",
    "CoordinatorAgentConfigError",
    "CoordinatorAgentAPIError",
    "UnknownIntentError",
    "SUPPORTED_AGENTS",
    # Orders
    "Order",
    "OrderAgent",
    "OrderValidationError",
    "OrderNotFoundError",
    # Measurements
    "Measurement",
    "MeasurementAgent",
    "MeasurementValidationError",
    "MeasurementNotFoundError",
    # Cost / Invoices
    "Invoice",
    "CostAgent",
    "CostValidationError",
    "InvoiceNotFoundError",
    # Reminders
    "Reminder",
    "ReminderAgent",
    "ReminderValidationError",
    "ReminderNotFoundError",
    # Profit
    "Expense",
    "ProfitReport",
    "ProfitAgent",
    "ProfitValidationError",
    "ExpenseNotFoundError",
    "ProfitReportNotFoundError",
    # Design
    "DesignAgent",
    "DesignContext",
    "DesignAgentError",
    "DesignAgentAPIError",
    "DesignAgentConfigError",
]
