from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from backend.app.auth import login, revoke_token

router = APIRouter(prefix="/api/auth", tags=["Dashboard Authentication"])
_bearer = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=1024)


@router.post("/login")
def login_user(body: LoginRequest, request: Request):
    client_ip = request.client.host if request.client else "unknown"
    return login(body.username, body.password, client_ip)


@router.post("/logout")
def logout(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)):
    if credentials:
        revoke_token(credentials.credentials)
    return {"status": "logged_out"}
