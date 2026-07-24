import json
import time
import pika


connection = pika.BlockingConnection(pika.ConnectionParameters('localhost'))
channel = connection.channel()

EXCHANGE_NAME = 'bookstore_order_fanout'
channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type='fanout', durable=True)

print(" Đang bắt đầu bắn 1.000 tin nhắn vào RabbitMQ...")
start_time = time.time()


for i in range(1, 801):
    event_id = f"EVT_STRESS_TEST_{i}"
    payload = {
        "event_id": event_id,
        "order_id": f"BK_ORD_{i}",
        "user_id": i,
        "book_id": 10,
        "quantity": 1,
        "total_price": 150000,
        "email": f"reader_{i}@gmail.com"
    }
    channel.basic_publish(
        exchange=EXCHANGE_NAME,
        routing_key='',
        body=json.dumps(payload),
        properties=pika.BasicProperties(delivery_mode=2)
    )

# 2. Bắn 200 tin nhắn TRÙNG LẶP (Dùng lại event_id từ 1 đến 200)
for i in range(1, 201):
    event_id = f"EVT_STRESS_TEST_{i}"  # Trùng với 200 event_id đầu tiên
    payload = {
        "event_id": event_id,
        "order_id": f"BK_ORD_DUP_{i}",
        "user_id": i,
        "book_id": 10,
        "quantity": 1,
        "total_price": 150000,
        "email": f"reader_{i}@gmail.com"
    }
    channel.basic_publish(
        exchange=EXCHANGE_NAME,
        routing_key='',
        body=json.dumps(payload),
        properties=pika.BasicProperties(delivery_mode=2)
    )

connection.close()
end_time = time.time()

print(f"Đã bắn xong 1.000 tin nhắn trong: {round(end_time - start_time, 2)} giây!")