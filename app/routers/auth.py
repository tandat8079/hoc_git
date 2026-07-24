from datetime import timedelta
import json
import random
import pika
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.database.redis import get_redis
from app.models.all_models import User
from app.core.security import (
    create_token,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    REFRESH_TOKEN_EXPIRE_DAYS
)

router = APIRouter(tags=["Authentication"])


RABBITMQ_HOST = "localhost"
OTP_QUEUE = "q_send_otp"


def publish_otp_event(payload: dict):
    connection = pika.BlockingConnection(pika.ConnectionParameters(host=RABBITMQ_HOST))
    channel = connection.channel()

    # Khai báo Queue bền vững (Durable)
    channel.queue_declare(queue=OTP_QUEUE, durable=True)

    # Bắn Message vào Queue
    channel.basic_publish(
        exchange='',
        routing_key=OTP_QUEUE,
        body=json.dumps(payload),
        properties=pika.BasicProperties(delivery_mode=2)
    )
    connection.close()



class VerifyOTPRequest(BaseModel):
    username: str
    otp_input: str


@router.post("/auth/login")
async def login(
        form_data: OAuth2PasswordRequestForm = Depends(),
        db: Session = Depends(get_db),
        redis=Depends(get_redis)
):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or form_data.password != user.password:
        raise HTTPException(status_code=400, detail="Sai tài khoản hoặc mật khẩu")

    if user.status == "lock":
        raise HTTPException(status_code=401, detail="Tài khoản đã bị khóa")


    otp_code = str(random.randint(100000, 999999))


    redis_key = f"otp:{user.username}"
    await redis.setex(redis_key, 300, otp_code)


    user_email = getattr(user, "email", f"{user.username}@gmail.com")
    payload = {
        "username": user.username,
        "email": user_email,
        "otp": otp_code
    }
    publish_otp_event(payload)

    return {
        "status": "pending_otp",
        "message": "Mã OTP đã được gửi vào Email của bạn",
        "username": user.username
    }


@router.post("/auth/verify-otp")
async def verify_otp(
        req: VerifyOTPRequest,
        redis=Depends(get_redis)
):

    redis_key = f"otp:{req.username}"
    saved_otp = await redis.get(redis_key)

    if not saved_otp:
        raise HTTPException(status_code=400, detail="Mã OTP đã hết hạn hoặc không tồn tại")


    if isinstance(saved_otp, bytes):
        saved_otp = saved_otp.decode("utf-8")

    if req.otp_input != saved_otp:
        raise HTTPException(status_code=400, detail="Mã OTP nhập vào không chính xác")

    # 2. Xóa sạch OTP khỏi Redis tránh việc dùng lại
    await redis.delete(redis_key)

    access_token = create_token(
        data={"sub": req.username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        token_type="access"
    )

    refresh_token = create_token(
        data={"sub": req.username},
        expires_delta=timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
        token_type="refresh"
    )

    return {
        "status": "success",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }