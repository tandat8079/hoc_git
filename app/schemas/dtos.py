from pydantic import BaseModel

class UserSession(BaseModel):
    username: str
    role: str
    status: str
    permissions: list[str]

class BookPurchaseRequest(BaseModel):
    user_id: int
    book_id: int
    quantity: int =1
    price_per_book: float

class VerifyOTPRequest(BaseModel):
    email: str
    otp: str