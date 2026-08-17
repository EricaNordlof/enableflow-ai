from app.services import chunk_text, workflows

def test_chunking():
    chunks = chunk_text("A" * 1200, chunk_size=500, overlap=100)
    assert len(chunks) == 3
    assert len(chunks[0]) == 500
    assert len(chunks[1]) == 500
    assert len(chunks[2]) == 400

def test_finance_review():
    result = workflows.run(
        "finance-invoice-review",
        {"invoice_total":13500,"purchase_order_total":12000},
    )
    assert result["status"] == "review"
    assert result["checks"]["variance"] == 1500.0

def test_finance_auto_approve():
    result = workflows.run(
        "finance-invoice-review",
        {"invoice_total":10200,"purchase_order_total":10000},
    )
    assert result["status"] == "auto-approve"
