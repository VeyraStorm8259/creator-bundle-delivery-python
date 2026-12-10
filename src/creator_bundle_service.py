"""Merge a creator's document bundle and queue the delivery update."""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import asdict, dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

base_url = "https://api.infrai.cc"


@dataclass(frozen=True)
class BundleRequest:
    creator_id: str
    input_documents: list[Any]
    subscriber_update: str | None = None


@dataclass(frozen=True)
class BundleResult:
    creator_id: str
    merge_data: Any
    queued: bool


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str | None = None, service_url: str = base_url):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = service_url.rstrip("/")

    def _post(self, path: str, body: dict[str, Any], request_id: str) -> dict[str, Any]:
        request = Request(
            self.base_url + path,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "X-Request-Id": request_id,
            },
            method="POST",
        )
        for attempt in range(3):
            try:
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode("utf-8"))
            except URLError as error:
                raise RuntimeError(f"transport error: {error.reason}") from error

            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                if status == 429 and attempt < 2:
                    time.sleep(float(error.get("retry_after", 2**attempt)))
                    continue
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            if status >= 500 and attempt < 2:
                time.sleep(2**attempt)
                continue
            return envelope["data"]
        raise RuntimeError("request retry budget exhausted")

    def merge(self, inputs: list[Any], request_id: str) -> Any:
        return self._post("/v1/pdf/merge", {"inputs": inputs}, request_id)

    def publish(self, queue: str, payload: dict[str, Any], request_id: str) -> Any:
        return self._post("/v1/queue/publish", {"queue": queue, "payload": payload}, request_id)


def should_queue_update(bundle: BundleRequest) -> bool:
    return bool(bundle.subscriber_update and bundle.input_documents)


def deliver_bundle(bundle: BundleRequest, client: InfraiClient, queue: str = "creator-bundle-updates") -> BundleResult:
    request_id = str(uuid.uuid4())
    merge_data = client.merge(bundle.input_documents, request_id)
    queued = False
    if should_queue_update(bundle):
        client.publish(
            queue,
            {"creator_id": bundle.creator_id, "message": bundle.subscriber_update, "merge": merge_data},
            request_id,
        )
        queued = True
    return BundleResult(bundle.creator_id, merge_data, queued)


def result_json(result: BundleResult) -> str:
    return json.dumps(asdict(result), indent=2, sort_keys=True)
