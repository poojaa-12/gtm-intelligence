import os

import pytest
from fastapi.testclient import TestClient

os.environ["GTM_API_KEY"] = "demo-local-key"

from api.main import app  # noqa: E402

client = TestClient(app)
HEADERS = {"X-API-Key": "demo-local-key"}


def test_missing_key_is_rejected():
    response = client.get("/revenue")
    assert response.status_code == 401


def test_injection_segment_is_rejected():
    response = client.get("/revenue", headers=HEADERS, params={"segment": "smb' OR 1=1 --"})
    assert response.status_code == 422
    assert "select" not in response.text.lower()


def test_revenue_matches_warehouse_shape():
    response = client.get("/revenue", headers=HEADERS, params={"start": "2026-07-01", "end": "2026-12-01"})
    assert response.status_code == 200
    body = response.json()
    assert body["current"]["mrr_cents"] > 0
    assert body["current"]["arr_cents"] == body["current"]["mrr_cents"] * 12
    assert "data_as_of" in body
    assert len(body["trend"]) >= 2


def test_account_invoices_stay_on_that_account():
    listing = client.get("/accounts", headers=HEADERS, params={"limit": 1})
    account_id = listing.json()["rows"][0]["account_id"]
    invoices = client.get(f"/accounts/{account_id}/invoices", headers=HEADERS)
    assert invoices.status_code == 200
    for row in invoices.json()["rows"]:
        assert row["account_id"] == account_id


def test_other_account_path_does_not_accept_a_foreign_filter():
    response = client.get(
        "/accounts/acc_00001/invoices",
        headers=HEADERS,
        params={"account_id": "acc_00002"},
    )
    assert response.status_code == 200
    for row in response.json()["rows"]:
        assert row["account_id"] == "acc_00001"


def test_list_export_and_approval_gate():
    exported = client.post("/lists/at_risk_renewals/export", headers=HEADERS)
    assert exported.status_code == 200
    assert "account_id" in exported.text.splitlines()[0]
    rows = client.get("/lists/newly_activated", headers=HEADERS).json()["rows"]
    if not rows:
        pytest.skip("no newly activated accounts in this sample")
    created = client.post(
        "/automation/proposals",
        headers=HEADERS,
        json={"list_name": "newly_activated", "account_ids": [rows[0]["account_id"]]},
    )
    assert created.status_code == 200
    assert created.json()["crm_write"] if False else created.json()["status"] == "pending"
    proposal_id = created.json()["proposal_id"]
    approved = client.post(f"/automation/{proposal_id}/approve", headers=HEADERS)
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert approved.json()["crm_write"] == "skipped"


def test_pipeline_health_reports_reconciliation():
    response = client.get("/pipeline/health", headers=HEADERS)
    assert response.status_code == 200
    body = response.json()
    assert body["reconciliation"]["agreement"] >= 0.999
    assert body["trustworthy"] is True
