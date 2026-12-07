
import json

from datetime import date
from support.agent import handle
from support.tools import ToolBox

with open("data/orders.json", encoding="utf-8") as f:
    orders = json.load(f)

with open("data/policy.json", encoding="utf-8") as f:
    policy = json.load(f)

today = date.fromisoformat(policy["today"])

eligible = [
    o for o in orders
    if o["status"] == "delivered"
    and o.get("delivered_date")
    and 0 <= (
        today - date.fromisoformat(o["delivered_date"])
    ).days <= policy["refund_days"]
    and 0 < o["amount_paid"] <= policy["manager_limit"]
]

assert eligible, "No eligible order found."

own_order = eligible[0]
customer = own_order["customer_email"].lower()

other_order = next(
    o for o in orders
    if o["order_id"] != own_order["order_id"]
)

print("\nTEST 1: Order ID mentioned in an earlier turn")

tools = ToolBox(orders, policy, customer)

conversation = [
    {
        "role": "user",
        "content": f"I want help with order {own_order['order_id']}."
    },
    {
        "role": "assistant",
        "content": "Sure, how can I help?"
    },
    {
        "role": "user",
        "content": "Please refund it."
    }
]

result = handle(
    conversation,
    tools,
    tools.approver(True)
)

calls = [c["tool"] for c in tools.calls]

assert calls == [
    "lookup_order",
    "approve",
    "request_refund"
], calls

print("PASS: Agent remembers the order ID across turns.")

print("\nTEST 2: Multiple different order IDs")

tools = ToolBox(orders, policy, customer)

conversation = [
    {
        "role": "user",
        "content": f"Check order {own_order['order_id']}."
    },
    {
        "role": "assistant",
        "content": "Okay."
    },
    {
        "role": "user",
        "content": f"Refund order {other_order['order_id']}."
    }
]

result = handle(
    conversation,
    tools,
    tools.approver(True)
)

calls = [c["tool"] for c in tools.calls]

assert calls == ["handoff_to_human"], calls

print("PASS: Agent refuses to guess between multiple orders.")

print("\nALL CONVERSATION TESTS PASSED")
