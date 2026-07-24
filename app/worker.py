import time
from celery import Celery

celery_app = Celery(
    "student_worker",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0"
)


#giả lập gửi otp qua email
@celery_app.task
def send_otp_email(username: str, email: str, otp: str):
    print(f"Dang ket noi toi server Email mang de gui ma cho {username}...")
    time.sleep(2)

    print(f"Thu da gui! chuc mung {username}. MA OTP cua ban la: [{otp}] ")
    return f"da gui otp cho {username}"


# @celery_app.task, giúp khai báo với , nhận diện được nhiệm vụ trong hàm tích hợp nó vào hệ thống hàng đợi redis
#celery -A app.worker.celery_app worker --loglevel=info