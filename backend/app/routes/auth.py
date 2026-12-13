import secrets
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError
from app.config import get_settings
from app.database import get_db
from app.schemas.schemas import (
    ForgotPasswordRequest,
    ResetPasswordRequest,
    UserLogin,
    UserRegister,
    UserUpdate,
)
from app.security.auth import create_access_token, get_current_user, hash_password, verify_password
from app.utils.mongo import serialize_doc, utc_now

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _safe_user(doc: dict) -> dict:
    data = serialize_doc(doc)
    data.pop("password_hash", None)
    return data


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(payload: UserRegister, db: Database = Depends(get_db)):
    now = utc_now()
    user_doc = {
        "full_name": payload.full_name.strip(),
        "email": payload.email.lower().strip(),
        "phone_number": payload.phone_number.strip(),
        "password_hash": hash_password(payload.password),
        "role": "farmer",
        "state": payload.state.strip(),
        "district": payload.district.strip(),
        "village": payload.village.strip(),
        "farm_location": payload.farm_location.strip(),
        "preferred_language": "en",
        "created_at": now,
        "updated_at": now,
    }
    try:
        res = db.users.insert_one(user_doc)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user_doc["_id"] = res.inserted_id
    token = create_access_token(subject=str(res.inserted_id), role="farmer")
    return {"access_token": token, "token_type": "bearer", "user": _safe_user(user_doc)}


@router.post("/login")
def login_user(payload: UserLogin, db: Database = Depends(get_db)):
    user = db.users.find_one({"email": payload.email.lower().strip()})
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    token = create_access_token(subject=str(user["_id"]), role=user.get("role", "farmer"))
    return {"access_token": token, "token_type": "bearer", "user": _safe_user(user)}


@router.get("/me")
def get_me(current_user: dict = Depends(get_current_user)):
    return _safe_user(current_user)


@router.put("/me")
def update_me(
    payload: UserUpdate,
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    updates = {k: v.strip() if isinstance(v, str) else v for k, v in payload.model_dump(exclude_none=True).items()}
    if not updates:
        return _safe_user(current_user)
    updates["updated_at"] = utc_now()
    db.users.update_one({"_id": current_user["_id"]}, {"$set": updates})
    updated = db.users.find_one({"_id": current_user["_id"]})
    return _safe_user(updated)


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Database = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.users.find_one({"email": email})
    if not user:
        return {"message": "If an account exists for this email, a reset token has been generated."}

    token = secrets.token_urlsafe(12)
    db.password_resets.insert_one(
        {
            "email": email,
            "token": token,
            "used": False,
            "expires_at": utc_now() + timedelta(minutes=30),
            "created_at": utc_now(),
        }
    )
    settings = get_settings()
    response = {"message": "Password reset token generated (valid for 30 minutes)."}
    if settings.ENVIRONMENT != "production":
        response["reset_token"] = token
    return response


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Database = Depends(get_db)):
    email = payload.email.lower().strip()
    record = db.password_resets.find_one(
        {"email": email, "token": payload.reset_token, "used": False},
        sort=[("created_at", -1)],
    )
    if not record or record["expires_at"] < utc_now():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token.")

    db.users.update_one(
        {"email": email},
        {"$set": {"password_hash": hash_password(payload.new_password), "updated_at": utc_now()}},
    )
    db.password_resets.update_one({"_id": record["_id"]}, {"$set": {"used": True}})
    return {"message": "Password updated successfully."}
