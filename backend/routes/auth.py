from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from backend.auth import CurrentUser, create_access_token, validate_access_token

router = APIRouter(prefix="/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    role: str
    username: str


@router.post("/login", response_model=LoginResponse)
def login(request: LoginRequest):
    user = CurrentUser.authenticate(request.username, request.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    return LoginResponse(
        access_token=create_access_token(user),
        token_type="bearer",
        role=user.role,
        username=user.username,
    )


@router.get("/me", response_model=CurrentUser)
def me(authorization: str | None = Header(default=None)):
    user = validate_access_token(authorization)
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user
