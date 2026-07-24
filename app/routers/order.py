import json
import uuid
import pika
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.all_models import Order
from app.schemas.dtos import BookPurchaseRequest

router = APIRouter(prefix="/orders", tags=["BookStore Orders"])

RABBITMQ_HOST = "localhost"
EXCHANGE_NAME = "bookstore_order_fanout"

def publish_book_order_event(payload: dict):

    connection = pika.BlockingConnection(pika.ConnectionParameters(host=RABBITMQ_HOST))
    channel = connection.channel()

    # Khai báo fanout exchange cho dự án BookStore
    channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type='fanout', durable=True)
    channel.basic_publish(
        exchange=EXCHANGE_NAME,
        routing_key='',
        body=json.dumps(payload),
        properties=pika.BasicProperties(delivery_mode=2)
    )
    connection.close()



@router.post("/purchase-book")
def purchase_book(req: BookPurchaseRequest, db: Session = Depends(get_db)):
    order_id = f"BK_ORD_{uuid.uuid4().hex[:8].upper()}"
    event_id = f"EVT_{uuid.uuid4().hex[:12].upper()}"
    total_price = req.quantity * req.price_per_book


    new_order = Order(
        id=order_id,
        user_id=req.user_id,
        book_id=req.book_id,
        quantity=req.quantity,
        total_price=total_price,
        status="PAID"
    )
    db.add(new_order)
    db.commit()
    db.refresh(new_order)


    payload = {
        "event_id": event_id,
        "order_id": order_id,
        "user_id": req.user_id,
        "book_id": req.book_id,
        "quantity": req.quantity,
        "total_price": total_price,
        "email": f"reader_{req.user_id}@bookstore.com"
    }


    publish_book_order_event(payload)

    return {
        "status": "success",
        "message": "Đã mua sách thành công!",
        "order_id": order_id,
        "event_id": event_id
    }