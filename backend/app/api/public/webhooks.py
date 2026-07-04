import json
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.rate_limit import limiter
from app.integrations import razorpay_client
from app.services import fee_service

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/razorpay")
@limiter.limit("60/minute")
async def razorpay_webhook(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    x_razorpay_signature: str = Header(..., alias="X-Razorpay-Signature"),
):
    body = await request.body()
    if not razorpay_client.verify_webhook_signature(body, x_razorpay_signature):
        raise HTTPException(status_code=400, detail="Invalid webhook signature")

    payload = json.loads(body)
    event = payload.get("event")
    if event == "payment.captured":
        payment_entity = payload["payload"]["payment"]["entity"]
        order_id = payment_entity.get("order_id")
        payment_id = payment_entity.get("id")
        if order_id and payment_id:
            await fee_service.confirm_payment_webhook(db, order_id, payment_id)

    return {"status": "ok"}
