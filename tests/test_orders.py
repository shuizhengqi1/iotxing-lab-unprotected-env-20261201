from shop.orders import sample_orders

def test_sample_orders_exist():
    orders = sample_orders()
    assert any(o["status"] == "paid" for o in orders)
    assert any(o["status"] == "refunded" for o in orders)
