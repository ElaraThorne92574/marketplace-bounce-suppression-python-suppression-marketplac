from src.marketplace_bounce import InfraiClient, OrderHandoff, handle_bounce


class RecordingClient(InfraiClient):
    def __init__(self, suppressed: bool):
        self.suppressed = suppressed
        self.added = []

    def check_suppression(self, email):
        return {"ok": True, "data": {"suppressed": self.suppressed}}

    def add_suppression(self, email):
        self.added.append(email)
        return {"ok": True, "data": {}}


def test_bounced_buyer_is_held_and_added_once():
    order = OrderHandoff("ORD-7", "seller@example.com", "buyer@example.com", "mug")
    client = RecordingClient(False)

    result = handle_bounce(order, client)

    assert result.action == "hold_buyer_updates"
    assert client.added == ["buyer@example.com"]


def test_existing_suppression_does_not_add_again():
    order = OrderHandoff("ORD-8", "seller@example.com", "buyer@example.com", "mug")
    client = RecordingClient(True)

    handle_bounce(order, client)

    assert client.added == []
