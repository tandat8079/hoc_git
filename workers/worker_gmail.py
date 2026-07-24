import json, pika, redis
# khởi tạo kết nối redis và rabbitMQ
r = redis.Redis(host='localhost', port=6379, db =0)
connection = pika.BlockingConnection(pika.ConnectionParameters('localhost'))
channel = connection.channel()

FANOUT_EXCHANGE = "bookstore_order_fanout"
DIRECT_EXCHANGE = "bookstore_admin_direct"
QUEUE_NAME = "q_bookstore_gmail"

# Fanout Exchange
channel.exchange_declare(exchange=FANOUT_EXCHANGE, exchange_type='fanout', durable=True)
# Direct Exchange
channel.exchange_declare(exchange=DIRECT_EXCHANGE, exchange_type='direct', durable=True)
# khai báo queue
channel.queue_declare(queue=QUEUE_NAME, durable=True)
#Binding với fanout
channel.queue_bind(exchange=FANOUT_EXCHANGE, queue = QUEUE_NAME)
#binding với direct
channel.queue_bind(exchange=DIRECT_EXCHANGE, queue = QUEUE_NAME, routing_key="send_admin_email")

# xử lí tin nhắn trùng
def callback(ch, method, properties, body):
    data = json.loads(body)
    event_id = data.get("event_id")
    source = data.get("source", "UNKNOWN")

    #UNDUPLICATE bằng redis
    if event_id and not r.set(f"processed:gmail:{event_id}", "DONE", nx=True, ex=300):
        print(f"[EMAIL] bỏ qua tin nhắn trùng: {event_id}")
        ch.basic_ack(delivery_tag=method.delivery_tag)
        return

    # phân loại source
    if source == "FANOUT_ORDER":
        print(f"[GMAIL-FANOUT] Đã gửi mail hoá đơn mua sách #{data.get('order_id')} tới Email: {data.get('email')}")
    elif source == "DIRECT_ADMIN":
        print(f"[GMAIL-DIRECT] Đã gửi mail admin: '{data.get('email')}'")
    else:
        print(f"[GMAIL-UNKNOWN] nhận gói tin từ nguồn khác: {data}")

channel.basic_consume(queue=QUEUE_NAME,on_message_callback=callback)

print("GMAIL worker đang chạy và lắng nghe ý kiến từ cả 2 bên...")
try:
    channel.start_consuming()
except KeyboardInterrupt:
    print("Da tat worker an toan")
    connection.close()
