import json, pika

connection = pika.BlockingConnection(pika.ConnectionParameters('localhost'))
channel = connection.channel()

EXCHANGE_NAME = "bookstore_topic_logs"
QUEUE_NAME = "q_system_errors"
BINDING_KEY = "#.error"

channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type='topic', durable=True)
channel.queue_declare(queue=QUEUE_NAME, durable=True)
channel.queue_bind(exchange=EXCHANGE_NAME, queue=QUEUE_NAME, routing_key=BINDING_KEY)

def callback(ch, method, properties, body):
    data = json.loads(body)
    print(f"[WORKER CẢNH BÁO LỖI] PHÁT HIỆN LỖI HỆ THỐNG [{method.routing_key}]: {data.get('message')}")
    ch.basic_ack(delivery_tag=method.delivery_tag)

channel.basic_consume(queue=QUEUE_NAME, on_message_callback=callback)

print(f"Worker Cảnh Báo Lỗi đang lắng nghe với Binding Key '{BINDING_KEY}'...")
try:
    channel.start_consuming()
except KeyboardInterrupt:
    connection.close()