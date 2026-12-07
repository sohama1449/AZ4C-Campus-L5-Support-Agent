
from support.tools import ToolBox
from support.agent import get_owned_order

tools = ToolBox.from_data("diya.iyer@example.com")

# Replace this with an actual order ID from your generated orders.json
order_id = "BL-12345"

order, error = get_owned_order(order_id, tools)

if error:
    print("Access denied:", error)
else:
    print("Ownership verified:", order["order_id"])

print("Tool calls:", tools.calls)
