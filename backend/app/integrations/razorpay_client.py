import hashlib
import hmac

import razorpay

from app.core.config import get_settings

settings = get_settings()
_client = None


def is_configured() -> bool:
    return bool(settings.razorpay_key_id and settings.razorpay_key_secret)


def get_client() -> razorpay.Client:
    global _client
    if not is_configured():
        raise ValueError("Razorpay is not configured")
    if _client is None:
        _client = razorpay.Client(
            auth=(settings.razorpay_key_id, settings.razorpay_key_secret)
        )
    return _client


def create_order(amount_paise: int, receipt: str) -> dict:
    client = get_client()
    return client.order.create(
        {"amount": amount_paise, "currency": "INR", "receipt": receipt, "payment_capture": 1}
    )


def verify_payment_signature(order_id: str, payment_id: str, signature: str) -> bool:
    if not settings.razorpay_key_secret:
        return False
    message = f"{order_id}|{payment_id}"
    expected = hmac.new(
        settings.razorpay_key_secret.encode(),
        message.encode(),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_webhook_signature(body: bytes, signature: str) -> bool:
    if not settings.razorpay_webhook_secret:
        return False
    expected = hmac.new(
        settings.razorpay_webhook_secret.encode(),
        body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
