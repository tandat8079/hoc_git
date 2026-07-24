from fastapi import FastAPI
from app.routers import auth, book, admin, order

app = FastAPI(title="Book Store Dynamic Security 2026")

# Khai báo gom các tuyến đường API từ các file thư mục con vào hệ thống
app.include_router(auth.router)
app.include_router(book.router)
app.include_router(admin.router)
app.include_router(order.router)