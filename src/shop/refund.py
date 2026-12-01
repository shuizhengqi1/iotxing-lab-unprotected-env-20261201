"""Refund a paid order. Already refunded orders must be rejected."""

from __future__ import annotations


class RefundError(ValueError):
    pass


def refund_order(order: dict) -> dict:
    status = order.get("status")
    if status == "refunded":
        raise RefundError(f"order {order.get('id')} is already refunded")
    if status != "paid":
        raise RefundError(f"order {order.get('id')} status {status} cannot be refunded")
    updated = dict(order)
    updated["status"] = "refunded"
    return updated
