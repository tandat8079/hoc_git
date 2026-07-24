import json, pika

connection = pika.BlockingConnection(pika.ConnectionParameters('localhost'))
channel = connection.channel()

EXCHANGE_NAME = "bookstore_topic_logs"
channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type='topic', durable=True)


messages = [
    ("order.asia.success", {"message": "Đơn hàng Châu Á #101 thành công"}),
    ("order.europe.success", {"message": "Đơn hàng Châu Âu #102 thành công"}),
    ("payment.asia.error", {"message": "Thanh toán Châu Á thất bại (Thẻ hết hạn)"}),
    ("inventory.europe.error", {"message": "Kho Châu Âu hết hàng khẩn cấp!"}),
]

print("Bắt đầu bắn 4 tin nhắn mẫu lên Topic Exchange...\n")

for routing_key, payload in messages:
    channel.basic_publish(
        exchange=EXCHANGE_NAME,
        routing_key=routing_key,
        body=json.dumps(payload),
        properties=pika.BasicProperties(delivery_mode=2)
    )
    print(f"Đã bắn tin với Routing Key: '{routing_key}'")

connection.close()
print("\nHoàn thành bắn test Topic Exchange!")