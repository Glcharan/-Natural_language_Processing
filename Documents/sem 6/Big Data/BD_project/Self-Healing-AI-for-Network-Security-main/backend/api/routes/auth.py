"""
api/routes/auth.py  –  Authentication endpoints
"""
from datetime import timedelta
from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field
import httpx
from backend.core.security import hash_password, verify_password, create_access_token
from backend.core.config import settings
from backend.database.mongo import col_users
from backend.auth.dependencies import get_current_user, require_admin

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=8, max_length=128)
    email:    EmailStr
    # Role is intentionally NOT accepted from the request body.
    # Only an existing admin can promote a user via a separate endpoint.


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


@router.post("/register", status_code=201)
async def register(
    req: RegisterRequest,
    current_user: dict = Depends(require_admin),   # ← admin token required
):
    """Register a new user. Requires admin authentication."""
    existing = await col_users().find_one({"username": req.username})
    if existing:
        raise HTTPException(400, "Username already exists")

    email_exists = await col_users().find_one({"email": str(req.email)})
    if email_exists:
        raise HTTPException(400, "Email already registered")

    user_doc = {
        "username":        req.username,
        "email":           str(req.email),
        "hashed_password": hash_password(req.password),
        "role":            "viewer",   # always start as viewer
        "is_active":       True,
    }
    await col_users().insert_one(user_doc)
    return {"message": "User registered successfully", "username": req.username, "role": "viewer"}


class PromoteRequest(BaseModel):
    username: str
    role: str = Field(..., pattern="^(admin|analyst|viewer)$")


@router.patch("/promote")
async def promote_user(
    req: PromoteRequest,
    _: dict = Depends(require_admin),
):
    """Change a user's role. Requires admin authentication."""
    result = await col_users().update_one(
        {"username": req.username},
        {"$set": {"role": req.role}},
    )
    if result.matched_count == 0:
        raise HTTPException(404, "User not found")
    return {"message": f"User {req.username} role updated to {req.role}"}


@router.post("/login", response_model=TokenResponse)
async def login(form: OAuth2PasswordRequestForm = Depends()):
    # Allow login by username OR email
    user = await col_users().find_one({
        "$or": [{"username": form.username}, {"email": form.username}]
    })
    if not user or not verify_password(form.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
    # Check account is active
    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact an administrator.",
        )
    token = create_access_token(
        {"sub": user["username"], "role": user["role"]},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return {
        "access_token": token,
        "token_type":   "bearer",
        "user": {
            "username": user["username"],
            "email":    user.get("email", ""),
            "role":     user["role"],
        },
    }


# ── Google OAuth ──────────────────────────────────────────────────────────────

class GoogleLoginRequest(BaseModel):
    credential: str   # Google OAuth2 access_token sent from the frontend


@router.post("/google", response_model=TokenResponse)
async def google_login(req: GoogleLoginRequest):
    """
    Exchange a Google OAuth2 access_token for a CyberDefense JWT.
    The frontend sends the token received from useGoogleLogin (implicit flow).
    We call Google's userinfo endpoint to verify the token and retrieve the profile.
    """
    # 1. Verify token & fetch profile from Google
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            headers={"Authorization": f"Bearer {req.credential}"},
        )
    if resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Google token",
        )
    profile = resp.json()  # sub, email, name, picture, email_verified …

    google_email = profile.get("email", "")
    google_name  = profile.get("name", "")
    google_sub   = profile.get("sub", "")  # unique stable Google user ID

    if not google_email:
        raise HTTPException(400, "Google account did not provide an email address")

    # 2. Upsert user: look up by email, create on first visit
    username_candidate = (
        google_email.split("@")[0].replace(".", "_").lower()
        or f"user_{google_sub[:8]}"
    )

    existing = await col_users().find_one({"email": google_email})
    if existing:
        if not existing.get("is_active", True):
            raise HTTPException(403, "Account is deactivated. Contact an administrator.")
        db_user = existing
    else:
        # First-time Google sign-in → provision account with viewer role
        username = username_candidate
        suffix = 1
        while await col_users().find_one({"username": username}):
            username = f"{username_candidate}_{suffix}"
            suffix += 1

        db_user = {
            "username":        username,
            "email":           google_email,
            "display_name":    google_name,
            "hashed_password": "",          # no password – OAuth-only account
            "role":            "viewer",
            "is_active":       True,
            "oauth_provider":  "google",
            "google_sub":      google_sub,
        }
        await col_users().insert_one(db_user)

    # 3. Issue our own JWT
    token = create_access_token(
        {"sub": db_user["username"], "role": db_user["role"]},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return {
        "access_token": token,
        "token_type":   "bearer",
        "user": {
            "username": db_user["username"],
            "email":    db_user.get("email", ""),
            "role":     db_user["role"],
        },
    }


@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return {
        "username": current_user["username"],
        "email":    current_user.get("email", ""),
        "role":     current_user["role"],
    }


@router.get("/users")
async def list_users(_: dict = Depends(require_admin)):
    """List all users. Admin only."""
    cursor = col_users().find({}, {"_id": 0, "hashed_password": 0})
    return {"users": [doc async for doc in cursor]}


@router.patch("/users/{username}/deactivate")
async def deactivate_user(username: str, _: dict = Depends(require_admin)):
    """Deactivate a user account. Admin only."""
    result = await col_users().update_one(
        {"username": username},
        {"$set": {"is_active": False}},
    )
    if result.matched_count == 0:
        raise HTTPException(404, "User not found")
    return {"message": f"User {username} deactivated"}
