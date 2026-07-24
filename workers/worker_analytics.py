import json
import pika
import redis


r = redis.Redis(host='localhost', port=6379, db=0)
connection = pika.BlockingConnection(pika.ConnectionParameters('localhost'))
channel = connection.channel()

channel.exchange_declare(exchange='bookstore_order_fanout', exchange_type='fanout', durable=True)

# 2. BẮT BUỘC: Khai báo Queue (Dòng này giúp tạo Queue nếu nó chưa tồn tại -> Chống lỗi 404)
channel.queue_declare(queue='q_bookstore_analytics', durable=True)

# 3. Bind (Gắn) Queue vào Fanout Exchange
channel.queue_bind(exchange='bookstore_order_fanout', queue='q_bookstore_analytics')


def callback(ch, method, properties, body):
    data = json.loads(body)
    event_id = data['event_id']

    if not r.set(f"processed:bookstore:analytics:{event_id}", "DONE", nx=True, ex=300):
        print(f" [ANALYTICS] Bỏ qua Event trùng: {event_id}")
        ch.basic_ack(delivery_tag=method.delivery_tag)
        return

    print(f" [ANALYTICS] Cập nhật thống kê: Book ID {data['book_id']} bán {data['quantity']} cuốn (+{data['total_price']} VNĐ)")
    ch.basic_ack(delivery_tag=method.delivery_tag)


# 4. Lắng nghe Queue
channel.basic_consume(queue='q_bookstore_analytics', on_message_callback=callback)

print(" Bookstore Analytics Worker đang lắng nghe...")
channel.start_consuming()