"""Runnable example for a creator document delivery request."""

import json
import sys

from creator_bundle_service import BundleRequest, InfraiClient, deliver_bundle, result_json


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: python src/run_bundle.py request.json")
    with open(sys.argv[1], encoding="utf-8") as request_file:
        raw = json.load(request_file)
    bundle = BundleRequest(
        creator_id=raw["creator_id"],
        input_documents=raw["input_documents"],
        subscriber_update=raw.get("subscriber_update"),
    )
    print(result_json(deliver_bundle(bundle, InfraiClient())))


if __name__ == "__main__":
    main()
