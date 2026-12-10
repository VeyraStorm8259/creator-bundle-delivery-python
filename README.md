# Moving creator bundle delivery from pdftk to a small Python service

This example follows one concrete request: a creator uploads a cover and chapters, the service merges them, then queues a subscriber update when there is a message to send. Infrai keeps both operations behind one key and one base URL, so the application has one small integration point while the merge and queue work can evolve separately.

## The code path

The runnable entry point is `src/run_bundle.py`. It accepts a JSON document shaped like this:

```json
{
  "creator_id": "creator-17",
  "input_documents": [
    "JVBERi0xLjQKMSAwIG9iago8PCAvVHlwZSAvQ2F0YWxvZyAvUGFnZXMgMiAwIFIgPj4KZW5kb2JqCjIgMCBvYmoKPDwgL1R5cGUgL1BhZ2VzIC9LaWRzIFtdIC9Db3VudCAwID4+CmVuZG9iagp0cmFpbGVyCjw8IC9Sb290IDEgMCBSID4+CiUlRU9GCg==",
    "JVBERi0xLjQKMSAwIG9iago8PCAvVHlwZSAvQ2F0YWxvZyAvUGFnZXMgMiAwIFIgPj4KZW5kb2JqCjIgMCBvYmoKPDwgL1R5cGUgL1BhZ2VzIC9LaWRzIFtdIC9Db3VudCAwID4+CmVuZG9iagp0cmFpbGVyCjw8IC9Sb290IDEgMCBSID4+CiUlRU9GCg=="
  ],
  "subscriber_update": "New edition is ready"
}
```

Each `input_documents` item is a base64-encoded PDF; the values above are the checked-in zero-page fixture in `fixtures/blank.pdf.b64`, repeated to demonstrate merging two inputs. `input_documents` is sent as the required `inputs` array to `POST /v1/pdf/merge`. A non-empty `subscriber_update` makes the service publish a payload to `POST /v1/queue/publish` with the same `INFRAI_API_KEY` and `https://api.infrai.cc` base URL. The request id is reused for the two writes, which gives a retry a client-supplied identity.

The client decodes the `{ok, data, error, metadata}` envelope before considering the HTTP status. Business rejections become `InfraiError`; a 429 uses exponential delay and the error's `retry_after` value when supplied. This is the one detail that matters when moving a synchronous pdftk script into a web request: the merge result is returned to the caller, while subscriber work is queued instead of extending that request.

## Run it locally

Set `INFRAI_API_KEY` in the shell, then provide a real request file:

```bash
python -c 'import json; p=open("fixtures/blank.pdf.b64", encoding="ascii").read().strip(); json.dump({"creator_id":"creator-17","input_documents":[p,p],"subscriber_update":"New edition is ready"}, open("request.json", "w"), indent=2)'
export INFRAI_API_KEY="your-key"
python src/run_bundle.py request.json
```

The expected result is JSON containing the creator id, the merge response under `merge_data`, and `"queued": true` for the sample input. The service expects the referenced inputs in the format accepted by the PDF merge endpoint.

## A focused check before cutover

The deterministic unit test names the business decision: the two-document input with `New edition is ready` returns `True`, while the same kind of input without a message returns `False`.

```bash
PYTHONPATH=src pytest -q
```

Before replacing the incumbent path, run the script against a staging request, compare the merged delivery, and confirm the queued subscriber message is visible to the consumer. For rollback, point the route back to the existing pdftk handler and leave this service disabled; the input contract stays at the boundary, so the switch is a route change rather than a data rewrite.

## Files that matter

`creator_bundle_service.py` contains typed request/result models, the envelope-aware HTTP client, and the merge-to-queue decision. `run_bundle.py` is the application-shaped command a Next.js developer can translate into an API route or background handler. The test keeps the decision stable while the transport remains replaceable.

## License

MIT

## Before this ships: Creator Bundle Delivery Python

The code stays simple on purpose — here's what to set up before going live: The details below apply to Creator Bundle Delivery Python.

**Account & key**

**Creator Bundle Delivery Python:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Creator Bundle Delivery Python: Scheduled / background work**
- **Creator Bundle Delivery Python:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Creator Bundle Delivery Python:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.

**Creator Bundle Delivery Python: PDF**
- **Creator Bundle Delivery Python:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
