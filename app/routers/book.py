from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.all_models import Book
from app.schemas.dtos import UserSession
from app.dependencies.auth_deps import PermissionChecker

router = APIRouter(tags=["Books Management"])

@router.get("/book")
async def get_book(db: Session = Depends(get_db), user: UserSession = Depends(PermissionChecker("book:read"))):
    books = db.query(Book).all()
    return {"reader": user.username, "role": user.role, "bookstore": books}

@router.post("/books/create")
async def create_book(title: str, author: str, price: int, db: Session = Depends(get_db), user: UserSession = Depends(PermissionChecker("book:create"))):
    new_book = Book(title=title, author=author, price=price)
    db.add(new_book)
    db.commit()
    db.refresh(new_book)
    return {"message": "ADD BOOK SUCCESSFUL", "book": new_book, "operator": user.username}

@router.put("/books/update/{book_id}")
async def update_book(book_id: int, title: str, price: int, db: Session = Depends(get_db), user: UserSession = Depends(PermissionChecker("book:update"))):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    book.title = title
    book.price = price
    db.commit()
    db.refresh(book)
    return {"message": "Cập nhật thành công", "book": book, "operator": user.username}

@router.delete("/books/delete/{book_id}")
async def delete_book(book_id: int, db: Session = Depends(get_db), user: UserSession = Depends(PermissionChecker("book:delete"))):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    db.delete(book)
    db.commit()
    return {"message": "Đã xóa khỏi hệ thống", "deleted_book_title": book.title, "operator": user.username}