from media_support import SupportRequest, SupportResult, open_support_chat


class FakeCapability:
    def __init__(self):
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(("create", kwargs))


class FakeRealtime:
    def __init__(self):
        self.channel = FakeCapability()
        self.calls = []
        self.token = FakeToken(self.calls)
        self.presence = FakePresence(self.calls)

    def publish(self, **kwargs):
        self.calls.append(("publish", kwargs))
        return {"ok": True, "data": {}}


class FakeToken:
    def __init__(self, calls):
        self.calls = calls

    def issue(self, **kwargs):
        self.calls.append(("token", kwargs))
        return {"ok": True, "data": {"token": "visitor-token"}}

class FakePresence:
    def __init__(self, calls):
        self.calls = calls

    def get(self, channel):
        self.calls.append(("presence", channel))
        return {"ok": True, "data": {}}


class FakeEmail:
    def __init__(self):
        self.calls = []

    def send(self, **kwargs):
        self.calls.append(kwargs)
        return {"ok": True, "data": {"message_id": "msg-9"}}


class FakeInfrai:
    def __init__(self):
        self.realtime = FakeRealtime()
        self.email = FakeEmail()


def test_one_chat_message_is_published_and_emailed_with_same_channel():
    client = FakeInfrai()
    result = open_support_chat(
        SupportRequest("v1", "c1", "owner@example.com", "Please check my delivery."), client
    )

    assert isinstance(result, SupportResult)
    assert result.channel == "creator:c1:visitor:v1"
    assert client.realtime.calls[1][1]["channel"] == result.channel
    assert client.email.calls[0]["to"] == "owner@example.com"
    assert client.email.calls[0]["body"].endswith("Please check my delivery.")
