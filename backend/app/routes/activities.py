from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo.database import Database
from app.database import get_db
from app.schemas.schemas import ActivityCreate, ActivityUpdate
from app.security.auth import require_roles
from app.utils.mongo import parse_object_id, serialize_doc, utc_now

router = APIRouter(prefix="/api/activities", tags=["Farm Activities"])


@router.get("")
def list_activities(
    activity_type: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    query: dict = {"user_id": current_user["_id"]}
    if activity_type:
        query["activity_type"] = activity_type
    total = db.farm_activities.count_documents(query)
    docs = list(db.farm_activities.find(query).sort("activity_date", -1).skip(skip).limit(limit))
    return {"items": [serialize_doc(d) for d in docs], "total": total}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_activity(
    payload: ActivityCreate,
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    now = utc_now()
    doc = {
        **payload.model_dump(),
        "user_id": current_user["_id"],
        "created_at": now,
        "updated_at": now,
    }
    if payload.farm_id:
        farm_oid = parse_object_id(payload.farm_id, "farm_id")
        if not db.farms.find_one({"_id": farm_oid, "user_id": current_user["_id"]}):
            raise HTTPException(status_code=404, detail="Associated farm not found.")
        doc["farm_id"] = farm_oid

    res = db.farm_activities.insert_one(doc)
    doc["_id"] = res.inserted_id
    return serialize_doc(doc)


@router.put("/{activity_id}")
def update_activity(
    activity_id: str,
    payload: ActivityUpdate,
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    oid = parse_object_id(activity_id, "activity_id")
    updates = payload.model_dump(exclude_none=True)
    updates["updated_at"] = utc_now()
    updated = db.farm_activities.find_one_and_update(
        {"_id": oid, "user_id": current_user["_id"]},
        {"$set": updates},
        return_document=True,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Farm activity not found.")
    return serialize_doc(updated)


@router.delete("/{activity_id}")
def delete_activity(
    activity_id: str,
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    oid = parse_object_id(activity_id, "activity_id")
    res = db.farm_activities.delete_one({"_id": oid, "user_id": current_user["_id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Farm activity not found.")
    return {"deleted": True, "id": activity_id}
