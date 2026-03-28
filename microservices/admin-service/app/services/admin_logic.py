from datetime import datetime, timedelta
from fastapi import HTTPException
from ..utils.serializers import normalize_doc
from ..utils.id import user_id_filter
from ..core.security import hash_password
from ..models.enums import LoanStatus, Roles
from ..utils.sequences import next_customer_id

def _mask_pan(value: str | None) -> str | None:
    pan = str(value or "").strip().upper()
    if not pan or len(pan) != 10:
        return pan
    return f"{pan[:2]}******{pan[-2:]}"

def _sanitize_loan_doc(doc: dict) -> dict:
    out = normalize_doc(doc)
    out["pan_masked"] = _mask_pan(out.get("pan_number"))
    out["guarantor_pan_masked"] = _mask_pan(out.get("guarantor_pan"))
    for key in ["pan_number", "guarantor_pan", "pan_hash", "guarantor_pan_hash"]:
        out.pop(key, None)
    return out

async def get_admin_approvals_dashboard(db, days: int = 30):
    admin_queue_statuses = [
        LoanStatus.PENDING_ADMIN_APPROVAL, LoanStatus.MANAGER_APPROVED,
        LoanStatus.ADMIN_APPROVED, LoanStatus.SANCTION_SENT,
        LoanStatus.SIGNED_RECEIVED, LoanStatus.READY_FOR_DISBURSEMENT,
    ]
    collections = ["personal_loans", "vehicle_loans", "education_loans", "home_loans"]
    pending = []
    for coll in collections:
        res = await db[coll].find({"status": {"$in": admin_queue_statuses}}).to_list(length=200)
        pending.extend(res)

    cutoff = datetime.utcnow() - timedelta(days=int(days))
    processed_filter = {
        "status": {"$in": [LoanStatus.ACTIVE, LoanStatus.REJECTED]},
        "$or": [{"disbursed_at": {"$gte": cutoff}}, {"rejected_at": {"$gte": cutoff}}]
    }
    processed = []
    for coll in collections:
        res = await db[coll].find(processed_filter).sort("applied_at", -1).to_list(length=200)
        processed.extend(res)

    return {
        "pending_approvals": [_sanitize_loan_doc(l) for l in pending],
        "processed_approvals": [_sanitize_loan_doc(l) for l in processed],
    }

async def create_staff_user(db, data: dict):
    if data['role'] not in [Roles.ADMIN, Roles.MANAGER, Roles.VERIFICATION]:
        raise HTTPException(status_code=400, detail="Invalid role")
    
    if await db.staff_users.find_one({"email": data['email']}):
        raise HTTPException(status_code=400, detail="Email exists")

    data["password"] = hash_password(data["password"])
    data["_id"] = await next_customer_id()
    data["is_active"] = True
    data["created_at"] = datetime.utcnow()
    
    await db.staff_users.insert_one(data)
    return normalize_doc(data)