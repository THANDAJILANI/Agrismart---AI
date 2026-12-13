from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo.database import Database
from app.database import get_db
from app.schemas.schemas import FarmCreate, FarmUpdate
from app.security.auth import require_roles
from app.utils.mongo import parse_object_id, serialize_doc, utc_now

router = APIRouter(prefix="/api/farms", tags=["Farms"])


@router.get("")
def list_farms(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    query = {"user_id": current_user["_id"]}
    total = db.farms.count_documents(query)
    docs = list(db.farms.find(query).sort("created_at", -1).skip(skip).limit(limit))
    return {"items": [serialize_doc(d) for d in docs], "total": total}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_farm(
    payload: FarmCreate,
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
    res = db.farms.insert_one(doc)
    doc["_id"] = res.inserted_id
    return serialize_doc(doc)


@router.put("/{farm_id}")
def update_farm(
    farm_id: str,
    payload: FarmUpdate,
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    oid = parse_object_id(farm_id, "farm_id")
    updates = payload.model_dump(exclude_none=True)
    if not updates:
        existing = db.farms.find_one({"_id": oid, "user_id": current_user["_id"]})
        if not existing:
            raise HTTPException(status_code=404, detail="Farm not found.")
        return serialize_doc(existing)

    updates["updated_at"] = utc_now()
    result = db.farms.find_one_and_update(
        {"_id": oid, "user_id": current_user["_id"]},
        {"$set": updates},
        return_document=True,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Farm not found.")
    return serialize_doc(result)


@router.delete("/{farm_id}", status_code=status.HTTP_200_OK)
def delete_farm(
    farm_id: str,
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    oid = parse_object_id(farm_id, "farm_id")
    res = db.farms.delete_one({"_id": oid, "user_id": current_user["_id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Farm not found.")
    return {"deleted": True, "id": farm_id}
