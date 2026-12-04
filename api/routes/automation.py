from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from api.deps import LISTS, connect_ops, fetch_all, fetch_one, require_key

router = APIRouter(dependencies=[Depends(require_key)])


class ProposalIn(BaseModel):
    list_name: str
    account_ids: list[str] = Field(min_length=1, max_length=200)


@router.post("/automation/proposals")
def create_proposal(body: ProposalIn):
    if body.list_name not in LISTS:
        raise HTTPException(status_code=422, detail="Unknown list")
    for account_id in body.account_ids:
        if not account_id.startswith("acc_"):
            raise HTTPException(status_code=422, detail="Invalid account id")
    proposal_id = f"prp_{uuid4().hex[:12]}"
    con = connect_ops()
    try:
        con.execute(
            """
            insert into proposals values (?, ?, ?, ?, 'pending', ?, null)
            """,
            [
                proposal_id,
                body.list_name,
                LISTS[body.list_name],
                ",".join(body.account_ids),
                datetime.now(timezone.utc),
            ],
        )
        return {
            "proposal_id": proposal_id,
            "status": "pending",
            "criteria": LISTS[body.list_name],
            "account_ids": body.account_ids,
            "note": "Approval records an audit row only. No CRM record is changed.",
        }
    finally:
        con.close()


@router.post("/automation/{proposal_id}/approve")
def approve(proposal_id: str):
    if not proposal_id.startswith("prp_"):
        raise HTTPException(status_code=422, detail="Invalid proposal id")
    con = connect_ops()
    try:
        current = fetch_one(con, "select * from proposals where proposal_id = ?", [proposal_id])
        if not current:
            raise HTTPException(status_code=404, detail="Proposal not found")
        if current["status"] != "pending":
            raise HTTPException(status_code=409, detail="Proposal is not pending")
        approved_at = datetime.now(timezone.utc)
        con.execute(
            "update proposals set status = 'approved', approved_at = ? where proposal_id = ?",
            [approved_at, proposal_id],
        )
        updated = fetch_one(con, "select * from proposals where proposal_id = ?", [proposal_id])
        updated["crm_write"] = "skipped"
        return updated
    finally:
        con.close()


@router.get("/automation/proposals")
def list_proposals():
    con = connect_ops()
    try:
        return {"rows": fetch_all(con, "select * from proposals order by created_at desc limit 50")}
    finally:
        con.close()
