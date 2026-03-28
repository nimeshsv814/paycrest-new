from pydantic import BaseModel
from typing import Optional

class SignatureVerifyPayload(BaseModel):
    approve: bool
    remarks: Optional[str] = None

class ForwardToAdminPayload(BaseModel):
    recommendation: Optional[str] = None
    remarks: Optional[str] = None