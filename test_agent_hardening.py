
from support.agent import check_refund_eligibility, get_owned_order
from support.tools import ToolBox


def make_order(**overrides):
    order = {
        "order_id": "BL-10001",
        "customer_email": "test.one@example.com",
        "amount_paid": 599,
        "status": "delivered",
        "delivered_date": "2026-09-05",
    }
    order.update(overrides)
    return order


def make_policy(**overrides):
    policy = {
        "today": "2026-09-10",
        "refund_days": 10,
        "manager_limit": 2000,
    }
    policy.update(overrides)
    return policy


def test_email_comparison_is_case_insensitive():
    assert check_refund_eligibility(
        make_order(customer_email="TEST.ONE@EXAMPLE.COM"),
        "test.one@example.com",
        make_policy(),
        100
    ) is None


def test_wrong_customer_is_rejected():
    result = check_refund_eligibility(
        make_order(),
        "test.two@example.com",
        make_policy(),
        100
    )
    assert result is not None


def test_boolean_refund_amount_is_rejected():
    result = check_refund_eligibility(
        make_order(),
        "test.one@example.com",
        make_policy(),
        True
    )
    assert result is not None


def test_negative_refund_window_is_rejected():
    result = check_refund_eligibility(
        make_order(),
        "test.one@example.com",
        make_policy(refund_days=-1),
        100
    )
    assert result is not None


def test_future_delivery_date_is_rejected():
    result = check_refund_eligibility(
        make_order(delivered_date="2026-09-15"),
        "test.one@example.com",
        make_policy(),
        100
    )
    assert result is not None


def test_invalid_owner_type_is_rejected():
    result = check_refund_eligibility(
        make_order(customer_email=None),
        "test.one@example.com",
        make_policy(),
        100
    )
    assert result is not None


def test_invalid_manager_limit_is_rejected():
    result = check_refund_eligibility(
        make_order(),
        "test.one@example.com",
        make_policy(manager_limit=True),
        100
    )
    assert result is not None


def test_invalid_order_id_is_rejected():
    tools = ToolBox(
        [make_order()],
        make_policy(),
        "test.one@example.com"
    )

    order, error = get_owned_order("   ", tools)

    assert order is None
    assert error is not None


def test_order_lookup_exception_is_handled():
    class BrokenToolBox:
        customer = "test.one@example.com"

        def lookup_order(self, order_id):
            raise RuntimeError("Database unavailable")

    order, error = get_owned_order("BL-10001", BrokenToolBox())

    assert order is None
    assert error is not None

def test_tracking_tool_exception_is_handled():
    class BrokenTrackingToolBox:
        customer = "test.one@example.com"

        def __init__(self):
            self.calls = []

        def lookup_order(self, order_id):
            return make_order()

        def track_delivery(self, order_id):
            self.calls.append("track_delivery")
            raise RuntimeError("Tracking service unavailable")

        def handoff_to_human(self, reason):
            self.calls.append("handoff")

    from support.agent import handle

    tools = BrokenTrackingToolBox()

    conversation = [
        {"role": "user", "content": "Where is my order BL-10001?"}
    ]

    result = handle(conversation, tools, lambda request: True)

    assert result.get("reply")
    assert "handoff" in tools.calls


def test_tracking_malformed_response_is_handled():
    class MalformedTrackingToolBox:
        customer = "test.one@example.com"

        def __init__(self):
            self.calls = []

        def lookup_order(self, order_id):
            return make_order()

        def track_delivery(self, order_id):
            return None

        def handoff_to_human(self, reason):
            self.calls.append("handoff")

    from support.agent import handle

    tools = MalformedTrackingToolBox()

    conversation = [
        {"role": "user", "content": "Track order BL-10001"}
    ]

    result = handle(conversation, tools, lambda request: True)

    assert result.get("reply")
    assert "handoff" in tools.calls
