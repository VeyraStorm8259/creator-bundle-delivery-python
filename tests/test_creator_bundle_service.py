from creator_bundle_service import BundleRequest, should_queue_update


def test_bundle_with_subscriber_message_is_queued_after_merge():
    bundle = BundleRequest("creator-17", ["cover.pdf", "chapter.pdf"], "New edition is ready")

    assert should_queue_update(bundle) is True


def test_bundle_without_subscriber_message_stays_delivery_only():
    bundle = BundleRequest("creator-17", ["cover.pdf"], None)

    assert should_queue_update(bundle) is False
