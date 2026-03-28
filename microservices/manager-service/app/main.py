from fastapi import FastAPI, Depends
from .core.security import require_roles
from .models.enums import Roles, LoanCollection
from .database.mongo import get_db
from .services import manager_logic

app = FastAPI(title="Manager Microservice")

@app.get("/manager/loans")
async def loans(user=Depends(require_roles(Roles.MANAGER)), db=Depends(get_db)):
    return await manager_logic.get_loans_for_manager(db)

@app.put("/manager/approve/{loan_collection}/{loan_id}")
async def approve(loan_collection: LoanCollection, loan_id: str, user=Depends(require_roles(Roles.MANAGER)), db=Depends(get_db)):
    return await manager_logic.manager_approve_or_reject(db, loan_collection.value, loan_id, user["_id"], True)

@app.get("/manager/verification-team")
async def team(active_only: bool = True, user=Depends(require_roles(Roles.MANAGER)), db=Depends(get_db)):
    return await manager_logic.list_verification_team(db, active_only)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)