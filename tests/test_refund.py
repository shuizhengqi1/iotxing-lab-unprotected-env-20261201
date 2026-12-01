from shop.orders import sample_orders
from shop.refund import RefundError, refund_order
import pytest


def test_refund_paid_order():
    paid = next(o for o in sample_orders() if o["status"] == "paid")
    out = refund_order(paid)
    assert out["status"] == "refunded"
    assert out["id"] == paid["id"]


def test_reject_already_refunded():
    refunded = next(o for o in sample_orders() if o["status"] == "refunded")
    with pytest.raises(RefundError, match="already refunded"):
        refund_order(refunded)
