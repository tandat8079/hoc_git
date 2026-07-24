from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Table
from sqlalchemy.orm import declarative_base, sessionmaker, Session, relationship

app = FastAPI(title="Book Store Dynamic Security 2026")


# CẤU HÌNH KẾT NỐI DATABASE MYSQL

DATABASE_URL = "mysql+pymysql://root:tdat8079@localhost:3306/bookstore"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ORM MODELS ÁNH XẠ CHUẨN XÁC VỚI CÁC BẢNG TRONG MYSQL

role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", Integer, ForeignKey("roles.id"), primary_key=True),
    Column("permission_id", Integer, ForeignKey("permissions.id"), primary_key=True)
)


class Permission(Base):
    __tablename__ = "permissions"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True)


class Role(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True)
    permissions = relationship("Permission", secondary=role_permissions, lazy="joined")


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True)
    password = Column(String(50))
    status = Column(String(20))
    role_id = Column(Integer, ForeignKey("roles.id"))
    role = relationship("Role", lazy="joined")


class Book(Base):
    __tablename__ = "books"
    id = Column(Integer, primary_key=True)
    title = Column(String(100))
    author = Column(String(100))
    price = Column(Integer)



SECRET_KEY = "CHIA_KHOA_OK"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 10
REFRESH_TOKEN_EXPIRE_DAYS = 7

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def create_token(data: dict, expires_delta: timedelta, token_type: str):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + expires_delta
    to_encode.update({"exp": expire, "type": token_type})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


class UserSession(BaseModel):
    username: str
    role: str
    status: str
    permissions: list[str]



# BỘ GÁC CỔNG KIỂM TRA ĐĂNG NHẬP & BỐC QUYỀN TỪ DATABASE

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> UserSession:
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

    # Lấy ra danh sách chuỗi chữ quyền từ MySQL
    user_permissions = [p.name for p in user_record.role.permissions]

    return UserSession(
        username=user_record.username,
        role=user_record.role.name,
        status=user_record.status,
        permissions=user_permissions
    )


# BỘ KIỂM TRA TÍNH NĂNG ĐỘNG (PERMISSION CHECKER)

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



# ENDPOINTS AUTHENTICATION
@app.post("/auth/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or form_data.password != user.password:
        raise HTTPException(status_code=400, detail="Sai tài khoản hoặc mật khẩu")

    access_token = create_token({"sub": user.username}, timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES), "access")
    refresh_token = create_token({"sub": user.username}, timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS), "refresh")
    return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}



# ENDPOINTS NGHIỆP VỤ CRUD SÁCH (GIỮ NGUYÊN 100% CODE CŨ)


@app.get("/book")
async def get_book(db: Session = Depends(get_db), user: UserSession = Depends(PermissionChecker("book:read"))):
    books = db.query(Book).all()
    return {"reader": user.username, "role": user.role, "bookstore": books}


@app.post("/books/create")
async def create_book(title: str, author: str, price: int, db: Session = Depends(get_db),user: UserSession = Depends(PermissionChecker("book:create"))):
    new_book = Book(title=title, author=author, price=price)
    db.add(new_book)
    db.commit()
    db.refresh(new_book)
    return {"message": "ADD BOOK SUCCESSFUL", "book": new_book, "operator": user.username}


@app.put("/books/update/{book_id}")
async def update_book(book_id: int, title: str, price: int, db: Session = Depends(get_db),user: UserSession = Depends(PermissionChecker("book:update"))):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    book.title = title
    book.price = price
    db.commit()
    db.refresh(book)
    return {"message": "Cập nhật thành công", "book": book, "operator": user.username}


@app.delete("/books/delete/{book_id}")
async def delete_book(book_id: int, db: Session = Depends(get_db),user: UserSession = Depends(PermissionChecker("book:delete"))):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    db.delete(book)
    db.commit()
    return {"message": "Đã xóa khỏi hệ thống", "deleted_book_title": book.title, "operator": user.username}