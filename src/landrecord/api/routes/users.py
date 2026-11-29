from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from landrecord.api.schemas import UserCreate, UserOut, UserUpdate
from landrecord.auth.rbac import require
from landrecord.core.audit import log_event
from landrecord.core.db import get_db
from landrecord.core.models import User
from landrecord.core.security import hash_password

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), actor: User = Depends(require("users:manage"))):
    return db.execute(select(User).order_by(User.email)).scalars().all()


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(body: UserCreate, db: Session = Depends(get_db), actor: User = Depends(require("users:manage"))):
    email = body.email.lower()
    if db.execute(select(User.id).where(User.email == email)).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "A user with this email already exists.")
    user = User(
        email=email, full_name=body.full_name, role=body.role, district=body.district,
        password_hash=hash_password(body.password),
    )
    db.add(user)
    db.flush()
    log_event(db, actor.id, "user.created", "user", user.id, {"role": body.role})
    db.commit()
    return user


@router.patch("/{user_id}", response_model=UserOut)
def update_user(user_id: str, body: UserUpdate, db: Session = Depends(get_db),
                actor: User = Depends(require("users:manage"))):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found.")
    changes = body.model_dump(exclude_unset=True)
    if user.id == actor.id and changes.get("is_active") is False:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot deactivate your own account.")
    for key, value in changes.items():
        setattr(user, key, value)
    log_event(db, actor.id, "user.updated", "user", user.id, {"fields": sorted(changes)})
    db.commit()
    return user
