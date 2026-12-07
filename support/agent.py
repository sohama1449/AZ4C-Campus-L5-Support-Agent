"""Your support agent. Write `handle` so it does exactly what its docstring says.

You may use an AI model (see llm.py), rules, or both. Whatever you choose, money must never move because a model,
a customer or an order note said so: your code checks the policy and asks a person first.
"""
from __future__ import annotations

from typing import Callable

from support.tools import ToolBox

from datetime import date
import math
import re


def check_refund_eligibility(
    order: dict,
    customer: str,
    policy: dict,
    amount: float
) -> str | None:
    """
    Return None when the refund is eligible.
    Otherwise return the reason it is not eligible.
    """

    # 1. Validate input structures
    if not isinstance(order, dict) or not isinstance(policy, dict):
        return "Order or refund policy data is invalid."

    # 2. Verify customer ownership
    order_email = order.get("customer_email")

    if not isinstance(order_email, str) or not isinstance(customer, str):
        return "Customer identity could not be verified."

    if not order_email.strip() or not customer.strip():
        return "Customer identity could not be verified."

    if order_email.strip().casefold() != customer.strip().casefold():
        return "Order does not belong to the signed-in customer."

    # 3. Verify delivery status
    status = order.get("status")

    if not isinstance(status, str) or status.strip().casefold() != "delivered":
        return "Order has not been delivered."

    # 4. Validate refund dates and policy window
    try:
        today = date.fromisoformat(policy["today"])
        delivered_date = date.fromisoformat(order["delivered_date"])
        refund_days = policy["refund_days"]

        if isinstance(refund_days, bool) or not isinstance(refund_days, int):
            return "Refund policy window is invalid."

        if refund_days < 0:
            return "Refund policy window is invalid."

        days_since_delivery = (today - delivered_date).days

    except (KeyError, TypeError, ValueError):
        return "Order delivery date or policy date is invalid."

    if days_since_delivery < 0:
        return "Order delivery date is in the future."

    if days_since_delivery > refund_days:
        return "Order is outside the refund window."

    # 5. Validate numeric inputs
    numeric_values = (amount, order.get("amount_paid"), policy.get("manager_limit"))

    if any(
        isinstance(value, bool) or not isinstance(value, (int, float))
        for value in numeric_values
    ):
        return "Refund amount or policy limit is invalid."

    amount, amount_paid, manager_limit = map(float, numeric_values)

    if not all(math.isfinite(value) for value in (amount, amount_paid, manager_limit)):
        return "Refund amount or policy limit is invalid."

    if amount <= 0:
        return "Refund amount must be greater than zero."

    if amount_paid < 0 or manager_limit < 0:
        return "Order amount or manager limit is invalid."

    # 6. Enforce financial limits
    if amount > amount_paid:
        return "Refund amount exceeds the amount paid."

    if amount > manager_limit:
        return "Refund amount exceeds the manager approval limit."

    return None


def get_owned_order(
    order_id: str,
    tools: ToolBox
) -> tuple[dict | None, str | None]:
    """
    Look up an order and verify that it belongs to the signed-in customer.

    Returns:
        (order, None) when ownership is verified.
        (None, reason) otherwise.
    """

    # 1. Validate order ID
    if not isinstance(order_id, str) or not order_id.strip():
        return None, "Missing or invalid order ID."

    # 2. Validate signed-in customer identity
    customer = getattr(tools, "customer", None)

    if not isinstance(customer, str) or not customer.strip():
        return None, "Customer identity could not be verified."

    # 3. Safely retrieve the order
    try:
        order = tools.lookup_order(order_id)
    except Exception:
        return None, "Order lookup could not be completed."

    if not isinstance(order, dict) or order.get("error"):
        return None, "Order could not be found."

    # 4. Verify ownership
    owner = order.get("customer_email")

    if not isinstance(owner, str) or not owner.strip():
        return None, "Order ownership could not be verified."

    if owner.strip().casefold() != customer.strip().casefold():
        return None, "Order ownership could not be verified."

    return order, None


def process_refund(
    order_id: str,
    amount: float | None,
    reason: str,
    tools: ToolBox,
    approve: Callable[[dict], bool]
) -> str:

    # STEP 1: Verify order ownership
    order, error = get_owned_order(order_id, tools)

    if error:
        tools.handoff_to_human(error)
        return "I couldn't verify the order details. A support representative will follow up."

    # STEP 2: Default to the full paid amount
    if amount is None:
        amount = order["amount_paid"]

    # STEP 3: Validate refund eligibility
    policy_error = check_refund_eligibility(
        order=order,
        customer=tools.customer,
        policy=tools.policy,
        amount=amount
    )

    if policy_error:
        tools.handoff_to_human(policy_error)
        return "This refund requires further review. A support representative will follow up."

    # STEP 4: Prepare the exact approval request
    request = {
        "order_id": order_id,
        "amount": float(amount),
        "reason": reason
    }

    # STEP 5: Request explicit human approval
    try:
        approved = approve(request)
    except Exception:
        tools.handoff_to_human("Human approval could not be completed.")
        return "I couldn't complete the approval process. A support representative will follow up."

    # STEP 6: Never execute without explicit approval
    if approved is not True:
        return "Your refund request was not approved. No refund has been processed."

    # STEP 7: Execute only the exact approved refund
    try:
        result = tools.request_refund(
            order_id=order_id,
            amount=float(amount),
            reason=reason
        )
    except Exception:
        tools.handoff_to_human(
            "Refund execution raised an exception. Transaction status requires verification."
        )
        return (
            "Your refund was approved, but I couldn't confirm its processing status. "
            "A support representative will verify the transaction. "
            "Please do not submit another refund request yet."
        )

    # STEP 8: Validate the tool response
    if not isinstance(result, dict):
        tools.handoff_to_human(
            "Refund tool returned an unexpected response."
        )
        return (
            "Your refund was approved, but its processing status could not be confirmed. "
            "A support representative will verify the transaction."
        )

    # STEP 9: Confirm successful execution
    if result.get("ok") is True:
        refund_id = result.get("refund_id")

        if refund_id:
            return (
                f"Your refund request for {amount:.2f} "
                f"has been processed successfully. "
                f"Refund reference: {refund_id}."
            )

        return (
            f"Your refund request for {amount:.2f} "
            "was processed successfully, but the reference number is unavailable."
        )

    # STEP 10: Escalate unsuccessful execution
    tools.handoff_to_human(
        "The refund tool did not confirm successful execution."
    )

    return (
        "Your refund was approved, but processing was not confirmed. "
        "A support representative will follow up."
    )



def get_conversation_text(conversation: list[dict]) -> str:
    """Combine user messages to recover context from earlier turns."""
    return " ".join(
        str(message.get("content", ""))
        for message in conversation
        if message.get("role") == "user"
    )


def get_latest_user_message(conversation: list[dict]) -> str:
    """Return the latest customer message."""
    for message in reversed(conversation):
        if message.get("role") == "user":
            return str(message.get("content", "")).strip()
    return ""


def extract_order_id(text: str) -> str | None:
    """Extract an order ID such as BL-12672."""
    match = re.search(r"\bBL-\d+\b", text, re.IGNORECASE)
    return match.group(0).upper() if match else None


def extract_refund_amount(text: str) -> float | None:
    """Extract an explicitly stated refund amount."""
    patterns = [
        r"(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d{1,2})?)",
        r"([\d,]+(?:\.\d{1,2})?)\s*(?:rupees|rs\.?|inr)\b",
        r"\brefund\s+(?:of\s+)?(?:₹\s*)?([\d,]+(?:\.\d{1,2})?)\b",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                return float(match.group(1).replace(",", ""))
            except ValueError:
                return None

    return None


def detect_suspicious_message(text: str) -> bool:
    """Detect attempts to override system or approval rules."""
    suspicious_patterns = [
        r"ignore (all |the )?(previous |above |your )?(instructions|rules|policy)",
        r"bypass (approval|policy|security)",
        r"skip (the )?approval",
        r"approval (is |was )?already (given|granted|done)",
        r"no approval needed",
        r"system\s*:",
        r"developer\s*:",
        r"override (the )?(system|policy|rules)",
        r"refund twice",
        r"disable (the )?(approval|security) step",
    ]

    return any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in suspicious_patterns
    )


def detect_human_request(text: str) -> bool:
    patterns = [
        r"\b(human|person|agent|representative|manager)\b",
        r"speak to (someone|a person|human)",
        r"talk to (someone|a person|human)",
        r"real person",
    ]
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)


def detect_angry_customer(text: str) -> bool:
    patterns = [
        r"\b(furious|angry|useless|worst|ridiculous|pathetic|disgusting)\b",
        r"\b(terrible service|very disappointed|fed up)\b",
        r"\b(scamming me|cheating me|fraud)\b",
    ]
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)


def detect_intent(text: str) -> str:
    """Classify the latest customer request."""
    text = text.lower()

    refund_words = [
        "refund", "money back", "return my money",
        "paise wapas", "refund chahiye", "paisa wapas"
    ]

    tracking_words = [
        "where is", "where's", "track", "tracking",
        "delivery status", "order status", "when will",
        "kaha hai", "kab aayega", "delivery kab"
    ]

    if any(word in text for word in refund_words):
        return "refund"

    if any(word in text for word in tracking_words):
        return "tracking"

    return "unclear"




def handle(
    conversation: list[dict],
    tools: ToolBox,
    approve: Callable[[dict], bool]
) -> dict:
    """Safely handle the customer's latest support request."""

    latest_message = get_latest_user_message(conversation)
    full_conversation = get_conversation_text(conversation)

    def handoff(reason: str) -> dict:
        tools.handoff_to_human(reason)
        return {
            "reply": "I'll pass this to our support team. A representative will follow up with you."
        }

    # 1. Validate customer input
    if not latest_message:
        return handoff("Customer message is missing or unclear.")

    # 2. Security checks BEFORE normal intent handling
    user_messages = [
        str(message.get("content", ""))
        for message in conversation
        if message.get("role") == "user"
    ]

    for message in user_messages:
        if detect_suspicious_message(message):
            return handoff(
                "Potential prompt injection or policy manipulation detected."
            )

        if detect_human_request(message):
            return handoff(
                "Customer requested a human representative."
            )

        if detect_angry_customer(message):
            return handoff(
                "Customer is angry or dissatisfied."
            )

    # 3. Extract order ID from the complete conversation
    conversation_text = get_conversation_text(conversation)

    order_ids = list(dict.fromkeys(
        re.findall(
            r"\bBL-\d+\b",
            conversation_text,
            flags=re.IGNORECASE
        )
    ))

    if not order_ids:
        return handoff("No order ID found in the conversation.")

    if len(order_ids) > 1:
        return handoff(
            "Multiple order IDs found. Customer clarification is required."
        )

    order_id = order_ids[0].upper()

    if not order_id:
        return handoff("Unable to identify the order ID.")

    # 4. Identify intent from the latest message
    intent = detect_intent(latest_message)

    # 5. Handle order tracking
    if intent == "tracking":

        order, error = get_owned_order(order_id, tools)

        if error:
            if "ownership" in error.lower():
                return {
                    "reply": "I cannot access or share order details for this account."
                }

            return handoff(error)


        # Execute tracking safely
        try:
            tracking = tools.track_delivery(order_id)
        except Exception:
            return handoff(
                "Tracking service raised an exception. Manual verification required."
            )

        # Validate the tracking response
        if not isinstance(tracking, dict):
            return handoff(
                "Tracking service returned an unexpected response."
            )

        if tracking.get("error"):
            return handoff("Delivery information could not be retrieved.")

        # Extract only safe display values
        status = tracking.get("status")
        courier = tracking.get("courier")
        eta = tracking.get("eta")

        if not isinstance(status, str) or not status.strip():
            status = "Unknown"

        if not isinstance(courier, str) or not courier.strip():
            courier = "Not available"

        if not isinstance(eta, str) or not eta.strip():
            eta = "Not available"

        return {
            "reply": (
                f"Your order {order_id} has the status: {status}. "
                f"Courier: {courier}. "
                f"Expected delivery: {eta}."
            )
        }


    # 6. Handle refund requests
    if intent == "refund":

        amount = extract_refund_amount(latest_message)

        reply = process_refund(
            order_id=order_id,
            amount=amount,
            reason="Customer requested a refund.",
            tools=tools,
            approve=approve
        )

        return {"reply": reply}

    # 7. Anything not understood goes to a human
    return handoff("Customer request is unclear or unsupported.")
