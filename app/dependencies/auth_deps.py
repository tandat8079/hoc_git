from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.all_models import User
from app.schemas.dtos import UserSession
from app.core.security import SECRET_KEY, ALGORITHM
import json
from app.database.redis import get_redis

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db), redis = Depends(get_redis)) -> UserSession:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token khong hop le hoac da het han",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        t_type: str = payload.get("type")
        if username is None or t_type != "access":
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user_record = db.query(User).filter(User.username == username).first()
    if user_record is None or user_record.status == "lock":
        raise HTTPException(status_code=401, detail="Tài khoản không hợp lệ hoặc bị khóa")

    # áp dụng chiến lược cache_aside cho phần role_permission
    cache_key = f"user:permissions:{username}"
    cached_data = await redis.get(cache_key)

    if cached_data:
        user_permissions = json.loads(cached_data)
        print(f"Lấy quyền của {username} từ Redis siêu tốc!")
    else:
        user_permissions = [p.name for p in user_record.role.permissions]
        print(f"Lần đầu chưa có cache, gọi SQL kết nối bảng...")
        await redis.setex(cache_key, 3600, json.dumps(user_permissions))
    return UserSession(
        username=user_record.username,
        role=user_record.role.name,
        status=user_record.status,
        permissions=user_permissions
    )

class PermissionChecker:
    def __init__(self, required_permission: str):
        self.required_permission = required_permission

    def __call__(self, current_user: UserSession = Depends(get_current_user)) -> UserSession:
        if self.required_permission not in current_user.permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Quyen han khong du! Thieu tinh nang: {self.required_permission}",
            )
        return current_user