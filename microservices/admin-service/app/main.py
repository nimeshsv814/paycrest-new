from fastapi import FastAPI, Depends
from .core.security import require_roles
from .models.enums import Roles
from .database.mongo import get_db
from .services import admin_logic
from .schemas import StaffCreate

app = FastAPI(title="Admin Microservice")

@app.get("/admin/dashboard")
async def dashboard(days: int = 30, user=Depends(require_roles(Roles.ADMIN)), db=Depends(get_db)):
    return await admin_logic.get_admin_approvals_dashboard(db, days)

@app.post("/admin/staff")
async def add_staff(payload: StaffCreate, user=Depends(require_roles(Roles.ADMIN)), db=Depends(get_db)):
    return await admin_logic.create_staff_user(db, payload.dict())

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)