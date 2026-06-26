"""
MCP Server implementation using FastMCP.
Exposes tailoring agent capabilities as standard MCP tools.

Run standalone:
    python -m mcp_server.server
    python mcp_server/server.py
"""
import logging
import json
import os
import sys
from typing import Dict, Any, Optional

# ---------------------------------------------------------------------------
# Path fix — ensure project root is on sys.path so agent imports work
# regardless of the working directory when this module is invoked.
# ---------------------------------------------------------------------------
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

# Load environment variables (for GEMINI_API_KEY etc.)
from dotenv import load_dotenv
load_dotenv()

from mcp.server.fastmcp import FastMCP

# Core Agents
from agents.order_agent import OrderAgent, OrderValidationError, OrderNotFoundError
from agents.measurement_agent import MeasurementAgent, MeasurementValidationError, MeasurementNotFoundError
from agents.cost_agent import CostAgent, CostValidationError, InvoiceNotFoundError
from agents.reminder_agent import ReminderAgent, ReminderValidationError, ReminderNotFoundError
from agents.profit_agent import ProfitAgent, ProfitValidationError
from agents.design_agent import DesignAgent, DesignContext, DesignAgentError

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("tailoring-mcp-server")

# Initialize MCP server
mcp = FastMCP("Smart Tailoring Assistant")

# Initialize Agents
order_agent = OrderAgent()
measurement_agent = MeasurementAgent()
cost_agent = CostAgent()
reminder_agent = ReminderAgent()
profit_agent = ProfitAgent()
# DesignAgent will be initialized dynamically or statically if API Key is configured
design_agent: Optional[DesignAgent] = None
try:
    design_agent = DesignAgent()
except Exception as e:
    logger.warning(f"Could not initialize DesignAgent (likely missing GEMINI_API_KEY): {e}")

def error_response(error_type: str, message: str) -> str:
    """Helper to return a structured error JSON response."""
    return json.dumps({
        "status": "error",
        "error_type": error_type,
        "message": message
    })

@mcp.tool()
def save_order(
    customer_name: str,
    phone_number: str,
    dress_type: str,
    order_date: str,
    delivery_date: str,
    estimated_cost: float,
    order_status: str = "Pending"
) -> str:
    """
    Save a new tailoring order.
    
    Args:
        customer_name: Name of the customer.
        phone_number: Contact phone number of the customer.
        dress_type: Type of the dress (e.g. Suit, Gown, Shirt).
        order_date: Date ordered (YYYY-MM-DD).
        delivery_date: Target delivery date (YYYY-MM-DD).
        estimated_cost: Estimated price/cost of tailoring.
        order_status: Initial status of the order. Defaults to "Pending".
    """
    try:
        new_order = order_agent.add_order(
            customer_name=customer_name,
            phone_number=phone_number,
            dress_type=dress_type,
            order_date=order_date,
            delivery_date=delivery_date,
            estimated_cost=estimated_cost,
            order_status=order_status
        )
        return json.dumps({
            "status": "success",
            "order": new_order.to_dict()
        })
    except OrderValidationError as e:
        return error_response("OrderValidationError", str(e))
    except Exception as e:
        return error_response("UnexpectedError", str(e))

@mcp.tool()
def get_order(order_id: str) -> str:
    """
    Retrieve an order's details by its ID.
    
    Args:
        order_id: The unique ID of the order (e.g., ORD-001).
    """
    try:
        order = order_agent.get_order_by_id(order_id)
        return json.dumps({
            "status": "success",
            "order": order.to_dict()
        })
    except OrderNotFoundError as e:
        return error_response("OrderNotFoundError", str(e))
    except Exception as e:
        return error_response("UnexpectedError", str(e))

@mcp.tool()
def save_measurements(
    customer_name: str,
    phone_number: str,
    bust: float,
    waist: float,
    hip: float,
    shoulder: float,
    sleeve_length: float,
    neck_size: float,
    notes: str = ""
) -> str:
    """
    Save customer body measurements.
    
    Args:
        customer_name: Customer name.
        phone_number: Unique customer phone number.
        bust: Bust measurement (in inches).
        waist: Waist measurement (in inches).
        hip: Hip measurement (in inches).
        shoulder: Shoulder width (in inches).
        sleeve_length: Sleeve length (in inches).
        neck_size: Neck size (in inches).
        notes: Optional custom notes or preferences.
    """
    try:
        measure = measurement_agent.add_measurement(
            customer_name=customer_name,
            phone_number=phone_number,
            bust=bust,
            waist=waist,
            hip=hip,
            shoulder=shoulder,
            sleeve_length=sleeve_length,
            neck_size=neck_size,
            notes=notes
        )
        return json.dumps({
            "status": "success",
            "measurements": measure.to_dict()
        })
    except MeasurementValidationError as e:
        return error_response("MeasurementValidationError", str(e))
    except Exception as e:
        return error_response("UnexpectedError", str(e))

@mcp.tool()
def get_measurements(phone_number: str) -> str:
    """
    Retrieve customer measurements using their phone number.
    
    Args:
        phone_number: Phone number associated with the customer measurements.
    """
    try:
        measure = measurement_agent.get_measurement_by_phone(phone_number)
        return json.dumps({
            "status": "success",
            "measurements": measure.to_dict()
        })
    except MeasurementNotFoundError as e:
        return error_response("MeasurementNotFoundError", str(e))
    except Exception as e:
        return error_response("UnexpectedError", str(e))

@mcp.tool()
def estimate_cost(
    dress_type: str,
    fabric_type: str,
    embroidery_level: str,
    customization_level: str
) -> str:
    """
    Estimate the cost of stitching/tailoring based on requirements.
    
    Args:
        dress_type: Type of dress (e.g. Shirt, Suit, Gown, Kurta).
        fabric_type: Fabric used (e.g. Cotton, Linen, Silk, Wool).
        embroidery_level: Level of embroidery (None, Light, Medium, Heavy).
        customization_level: Level of tailoring customization (Basic, Standard, Premium).
    """
    try:
        cost_details = cost_agent.calculate_cost(
            dress_type=dress_type,
            fabric_type=fabric_type,
            embroidery_level=embroidery_level,
            customization_level=customization_level
        )
        return json.dumps({
            "status": "success",
            "cost_estimation": cost_details
        })
    except CostValidationError as e:
        return error_response("CostValidationError", str(e))
    except Exception as e:
        return error_response("UnexpectedError", str(e))

@mcp.tool()
def generate_invoice(
    customer_name: str,
    dress_type: str,
    fabric_type: str,
    embroidery_level: str,
    customization_level: str
) -> str:
    """
    Generate and save an invoice for a customer.
    
    Args:
        customer_name: Customer's name.
        dress_type: Type of dress.
        fabric_type: Fabric used.
        embroidery_level: Level of embroidery.
        customization_level: Level of customization.
    """
    try:
        invoice = cost_agent.generate_invoice(
            customer_name=customer_name,
            dress_type=dress_type,
            fabric_type=fabric_type,
            embroidery_level=embroidery_level,
            customization_level=customization_level
        )
        return json.dumps({
            "status": "success",
            "invoice": invoice.to_dict()
        })
    except CostValidationError as e:
        return error_response("CostValidationError", str(e))
    except Exception as e:
        return error_response("UnexpectedError", str(e))

@mcp.tool()
def check_delivery_status(order_id: str) -> str:
    """
    Check the delivery status of an order.
    
    Args:
        order_id: The ID of the order to check.
    """
    try:
        order = order_agent.get_order_by_id(order_id)
        # Check if there is an existing reminder for it
        reminder_status = "No reminders sent"
        try:
            reminder = reminder_agent.generate_delivery_reminder(order_id)
            reminder_status = f"Reminder status: {reminder.reminder_status} (ID: {reminder.reminder_id})"
        except Exception:
            pass

        return json.dumps({
            "status": "success",
            "order_id": order_id,
            "customer_name": order.customer_name,
            "order_status": order.order_status,
            "delivery_date": order.delivery_date,
            "reminder_status": reminder_status
        })
    except OrderNotFoundError as e:
        return error_response("OrderNotFoundError", str(e))
    except Exception as e:
        return error_response("UnexpectedError", str(e))

@mcp.tool()
def calculate_profit(month: str) -> str:
    """
    Calculate business profit metrics for a given month.
    
    Args:
        month: The month in YYYY-MM format.
    """
    try:
        profit_metrics = profit_agent.calculate_monthly_profit(month)
        return json.dumps({
            "status": "success",
            "profit_report": profit_metrics
        })
    except ProfitValidationError as e:
        return error_response("ProfitValidationError", str(e))
    except Exception as e:
        return error_response("UnexpectedError", str(e))

@mcp.tool()
def suggest_design(
    suggestion_type: str,
    occasion: Optional[str] = None,
    body_type: Optional[str] = None,
    preference: Optional[str] = None,
    budget: Optional[str] = None,
    region: Optional[str] = None
) -> str:
    """
    Get AI-powered design or fabric suggestions.
    
    Args:
        suggestion_type: Type of suggestion ('blouse', 'dress', 'fabric', 'color', 'outfit', 'all').
        occasion: Target occasion (e.g. wedding, festival, casual).
        body_type: Body type context.
        preference: Style preferences.
        budget: Budget tier (low, mid, high).
        region: Regional context.
    """
    global design_agent
    if design_agent is None:
        try:
            design_agent = DesignAgent()
        except Exception as e:
            return error_response("DesignAgentConfigError", f"Design Agent not initialized: {e}")

    try:
        context = DesignContext(
            occasion=occasion,
            body_type=body_type,
            preference=preference,
            budget=budget,
            region=region
        )
        
        sig = suggestion_type.lower().strip()
        if sig == "blouse":
            res = design_agent.suggest_blouse_design(context)
            data = {"blouse_design": res}
        elif sig == "dress":
            res = design_agent.suggest_dress_style(context)
            data = {"dress_style": res}
        elif sig == "fabric":
            res = design_agent.suggest_fabric(context)
            data = {"fabric": res}
        elif sig == "color":
            res = design_agent.suggest_color_combinations(context)
            data = {"color_combinations": res}
        elif sig == "outfit":
            res = design_agent.suggest_outfit_ideas(occasion or "casual", context)
            data = {"outfit_ideas": res}
        elif sig == "all":
            res_dict = design_agent.generate_complete_design_recommendation(context)
            return json.dumps({
                "status": "success",
                "recommendation": res_dict
            })
        else:
            return error_response(
                "ValueError",
                f"Invalid suggestion_type '{suggestion_type}'. Valid types: blouse, dress, fabric, color, outfit, all"
            )

        return json.dumps({
            "status": "success",
            "recommendation": data
        })

    except DesignAgentError as e:
        return error_response("DesignAgentError", str(e))
    except Exception as e:
        return error_response("UnexpectedError", str(e))

if __name__ == "__main__":
    mcp.run()
