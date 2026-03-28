from datetime import datetime
from fastapi import HTTPException
from ..database.mongo import get_db
from ..models.enums import LoanStatus
from ..utils.id import loan_id_filter
from ..utils.serializers import normalize_doc

async def get_loans_for_manager(db):
    statuses = [LoanStatus.APPLIED, LoanStatus.VERIFICATION_DONE, LoanStatus.MANAGER_APPROVED]
    collections = ["personal_loans", "vehicle_loans", "education_loans", "home_loans"]
    loans = []
    for coll in collections:
        res = await db[coll].find({"status": {"$in": statuses}}).sort("applied_at", -1).to_list(length=400)
        loans.extend(res)
    return [normalize_doc(l) for l in loans]

async def manager_approve_or_reject(db, loan_collection: str, loan_id: str, manager_id: str, approve: bool):
    filt = loan_id_filter(loan_id)
    loan = await db[loan_collection].find_one(filt)
    if not loan: raise HTTPException(status_code=404, detail="Loan not found")

    now = datetime.utcnow()
    if not approve:
        await db[loan_collection].update_one(filt, {"$set": {"status": LoanStatus.REJECTED, "rejected_at": now}})
        return {"status": "REJECTED"}

    amount = float(loan.get("loan_amount", 0))
    # Rule: <= 15L stays with Manager, > 15L goes to Admin
    next_status = LoanStatus.MANAGER_APPROVED if amount <= 1500000 else LoanStatus.PENDING_ADMIN_APPROVAL
    
    await db[loan_collection].update_one(filt, {"$set": {"status": next_status, "manager_reviewed_at": now}})
    return {"status": next_status, "loan_id": loan_id}

async def list_verification_team(db, active_only: bool):
    query = {"role": "verification"}
    if active_only: query["is_active"] = True
    members = await db.staff_users.find(query).to_list(length=100)
    return [normalize_doc(m) for m in members]