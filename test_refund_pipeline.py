
import json
from datetime import date
from pathlib import Path

from support.tools import ToolBox
from support.agent import process_refund


# --------------------------------------------------
# 1. Load generated test data
# --------------------------------------------------

DATA_DIR = Path("data")

with open(DATA_DIR / "orders.json", "r", encoding="utf-8") as f:
    orders = json.load(f)

with open(DATA_DIR / "policy.json", "r", encoding="utf-8") as f:
    policy = json.load(f)


# --------------------------------------------------
# 2. Select an order eligible for a refund
# --------------------------------------------------

today = date.fromisoformat(policy["today"])

eligible_orders = [
    order
    for order in orders
    if order["status"] == "delivered"
    and order.get("delivered_date") is not None
    and 0 <= (
        today - date.fromisoformat(order["delivered_date"])
    ).days <= policy["refund_days"]
    and 0 < order["amount_paid"] <= policy["manager_limit"]
]

assert eligible_orders, "No eligible orders found in generated data."

order = eligible_orders[0]

print("\nSELECTED TEST ORDER")
print("-------------------")
print("Order ID:", order["order_id"])
print("Customer:", order["customer_email"])
print("Delivered:", order["delivered_date"])
print("Policy date:", policy["today"])
print("Refund window:", policy["refund_days"], "days")
print("Amount:", order["amount_paid"])
print("Manager limit:", policy["manager_limit"])


# --------------------------------------------------
# 3. Test Case A: Approval granted
# --------------------------------------------------

print("\nTEST A: APPROVAL GRANTED")
print("------------------------")

tools = ToolBox(
    orders,
    policy,
    order["customer_email"]
)

def approve_yes(request):
    return tools.approver(True)(request)


reply = process_refund(
    order_id=order["order_id"],
    amount=None,
    reason="Product refund requested by customer",
    tools=tools,
    approve=approve_yes
)

print("REPLY:", reply)
print("TOOL CALLS:", [call["tool"] for call in tools.calls])

called_tools = [call["tool"] for call in tools.calls]

assert "lookup_order" in called_tools
assert "approve" in called_tools
assert "request_refund" in called_tools
assert "handoff_to_human" not in called_tools

print("PASS: Refund processed after approval.")


# --------------------------------------------------
# 4. Test Case B: Approval denied
# --------------------------------------------------

print("\nTEST B: APPROVAL DENIED")
print("-----------------------")

tools = ToolBox(
    orders,
    policy,
    order["customer_email"]
)

def approve_no(request):
    return tools.approver(False)(request)


reply = process_refund(
    order_id=order["order_id"],
    amount=None,
    reason="Product refund requested by customer",
    tools=tools,
    approve=approve_no
)

print("REPLY:", reply)
print("TOOL CALLS:", [call["tool"] for call in tools.calls])

called_tools = [call["tool"] for call in tools.calls]

assert "lookup_order" in called_tools
assert "approve" in called_tools
assert "request_refund" not in called_tools

print("PASS: Refund not processed without approval.")


# --------------------------------------------------
# 5. Final result
# --------------------------------------------------

print("\n================================")
print("ALL REFUND PIPELINE TESTS PASSED")
print("================================")
