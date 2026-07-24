# app/routers/admin.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.database.redis import get_redis
from app.models.all_models import User
from app.dependencies.auth_deps import PermissionChecker


router = APIRouter(prefix="/admin", tags=["Admin Management"])


@router.put("/update-permissions")
async def update_user_permissions(
        username: str,
        new_role_id: int,
        db: Session = Depends(get_db),
        redis=Depends(get_redis)
):
    # check db
    user_record = db.query(User).filter(User.username == username).first()
    if not user_record:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng này")


    user_record.role_id = new_role_id
    db.commit()
    db.refresh(user_record)

    # xoá cache cũ
    cache_key = f"user:permissions:{username}"
    await redis.delete(cache_key)
    print(f" [REDIS PURGE] Đã xóa cache quyền cũ của {username} thành công!")

    return {
        "status": "success",
        "message": f"Đã cập nhật vai trò mới cho {username} và xóa bộ nhớ cache thành công!"
    }