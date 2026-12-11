from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request failed ({code})")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiHttp:
    def __init__(self, key: str, base_url: str = "https://api.infrai.cc/v1", opener: Callable[..., Any] = urlopen):
        self.key = key
        self.base_url = base_url.rstrip("/")
        if self.base_url.endswith("/v1"):
            self.base_url = self.base_url[:-3]
        self.opener = opener

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request = Request(
            f"{self.base_url}{path}",
            data=payload,
            method=method,
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
        )
        for attempt in range(3):
            try:
                with self.opener(request, timeout=15) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode("utf-8"))
            except URLError as error:
                raise RuntimeError(f"Infrai transport error: {error.reason}") from error
            if status == 429 and attempt < 2:
                retry_after = response.headers.get("Retry-After", "1") if "response" in locals() else "1"
                time.sleep(min(float(retry_after), 8.0) * (2**attempt))
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope
        raise RuntimeError("Infrai request retry budget exhausted")


class _Channel:
    def __init__(self, http: InfraiHttp):
        self.http = http

    def create(self, *, channel: str, type: str, vendor: str) -> dict[str, Any]:
        return self.http.request("POST", "/v1/realtime/channel/create", {"channel": channel, "type": type, "vendor": vendor})


class _Realtime:
    def __init__(self, http: InfraiHttp):
        self.http = http
        self.channel = _Channel(http)
        self.token = _Token(http)
        self.presence = _Presence(http)

    def publish(self, *, channel: str, event: str, data: dict[str, Any], account_id: str) -> dict[str, Any]:
        return self.http.request("POST", "/v1/realtime/publish", {"channel": channel, "event": event, "data": data, "account_id": account_id})

class _Token:
    def __init__(self, http: InfraiHttp):
        self.http = http

    def issue(self, *, client_id: str, channels: list[str], capabilities: list[str], ttl_seconds: int) -> dict[str, Any]:
        return self.http.request("POST", "/v1/realtime/token/issue", {"client_id": client_id, "channels": channels, "capabilities": capabilities, "ttl_seconds": ttl_seconds})


class _Presence:
    def __init__(self, http: InfraiHttp):
        self.http = http

    def get(self, channel: str) -> dict[str, Any]:
        return self.http.request("GET", f"/v1/realtime/presence/get/{channel}")


class _Email:
    def __init__(self, http: InfraiHttp):
        self.http = http

    def send(self, *, to: str, subject: str, body: str) -> dict[str, Any]:
        return self.http.request("POST", "/v1/email/send", {"to": to, "subject": subject, "body": body})


class _Infrai:
    def __init__(self, http: InfraiHttp):
        self.realtime = _Realtime(http)
        self.email = _Email(http)


@dataclass(frozen=True)
class SupportRequest:
    visitor_id: str
    creator_id: str
    creator_email: str
    message: str


@dataclass(frozen=True)
class SupportResult:
    channel: str
    client_token: str
    message_id: str


def open_support_chat(request: SupportRequest, infrai: _Infrai) -> SupportResult:
    channel = f"creator:{request.creator_id}:visitor:{request.visitor_id}"
    infrai.realtime.channel.create(channel=channel, type="presence", vendor="tencent_im")
    token_envelope = infrai.realtime.token.issue(
        client_id=request.visitor_id,
        channels=[channel],
        capabilities=["publish", "subscribe"],
        ttl_seconds=3600,
    )
    infrai.realtime.publish(
        channel=channel,
        event="visitor.message",
        data={"visitor_id": request.visitor_id, "message": request.message},
        account_id=request.creator_id,
    )
    infrai.realtime.presence.get(channel)
    email = infrai.email.send(
        to=request.creator_email,
        subject="New support chat message",
        body=f"Visitor {request.visitor_id} wrote: {request.message}",
    )
    return SupportResult(channel, token_envelope["data"]["token"], email["data"]["message_id"])


def configured_infrai() -> _Infrai:
    key = os.environ["INFRAI_API_KEY"]
    return _Infrai(InfraiHttp(key, os.getenv("INFRAI_BASE_URL", "https://api.infrai.cc/v1")))


def main() -> None:
    recipient = os.environ.get("SUPPORT_CREATOR_EMAIL")
    if not recipient:
        raise SystemExit("Set SUPPORT_CREATOR_EMAIL to the creator's email address before running the demo")
    result = open_support_chat(
        SupportRequest("visitor-42", "creator-7", recipient, "My upload is ready for delivery."),
        configured_infrai(),
    )
    print(json.dumps({"channel": result.channel, "message_id": result.message_id}))


if __name__ == "__main__":
    main()
