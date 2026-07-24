import json, pika, redis

r = redis.Redis(host='localhost', port=6379, db=0)
connection = pika.BlockingConnection(pika.ConnectionParameters('localhost'))
channel = connection.channel()

channel.exchange_declare(exchange='q_bookstore_order_fanout', exchange_type='fanout', durable=True)
channel.queue_declare(queue='q_bookstore_push_noti', durable=True)
channel.queue_bind(exchange='q_bookstore_order_fanout', queue='q_bookstore_push_noti')

def callback(ch, method, properties, body):
    data = json.loads(body)
    event_id = data['event_id']


    if not r.set(f"processed:bookstore:push_noti:{event_id}", "DONE", nx=True, ex=300):
        print(f" [PUSH NOTI] Bỏ qua Noti trùng: {event_id}")
        ch.basic_ack(delivery_tag=method.delivery_tag)
        return

    print(f"[APP NOTI] Bắn Noti điện thoại User {data['user_id']}: 'Sách trong đơn {data['order_id']} đang được đóng gói!'")
    ch.basic_ack(delivery_tag=method.delivery_tag)

channel.basic_consume(queue='q_bookstore_push_noti', on_message_callback=callback)
print(" Bookstore Push Noti Worker đang lắng nghe...")
try:
  channel.start_consuming()
except KeyboardInterrupt:
  print("\n Đã ngắt Worker Push Noti theo yêu cầu (Ctrl+C).")
  connection.close()
  print(" Đã đóng kết nối RabbitMQ an toàn!")
