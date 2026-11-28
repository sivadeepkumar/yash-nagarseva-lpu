"""Push-notification device registration for the mobile app."""
from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .models import DeviceToken


class DeviceBody(BaseModel):
    token: str
    platform: str = "android"
    lang: str = "en"
    remove: bool = False   # true on logout: stop pushes to this phone


def register(db: Session, owner_type: str, owner_id: int, body: DeviceBody) -> None:
    token = (body.token or "").strip()
    if not (20 <= len(token) <= 400):
        raise HTTPException(400, "Invalid device token.")
    if body.remove:
        db.execute(delete(DeviceToken).where(DeviceToken.token == token, DeviceToken.owner_type == owner_type,
                                             DeviceToken.owner_id == owner_id))
        db.commit()
        return
    d = db.scalar(select(DeviceToken).where(DeviceToken.token == token))
    if not d:  # one phone = one owner: a token moves to whoever logged in last
        d = DeviceToken(token=token)
        db.add(d)
    d.owner_type, d.owner_id = owner_type, owner_id
    d.platform = body.platform if body.platform in ("android", "ios") else "android"
    d.lang = body.lang if body.lang in ("en", "hi", "te") else "en"
    db.commit()
