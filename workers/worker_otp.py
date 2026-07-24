import json
import time
import pika

RABBITMQ_HOST = 'localhost'
OTP_QUEUE = 'q_send_otp'


def process_send_otp(ch, method, properties, body):
    """
    Hàm này sẽ được gọi tự động mỗi khi có Message mới rớt vào Queue OTP
    """
    try:
        # 1. Đọc dữ liệu từ gói tin RabbitMQ gửi tới
        data = json.loads(body)
        username = data.get("username")
        email = data.get("email")
        otp = data.get("otp")

        print(f" [OTP WORKER] Đang kết nối SMTP Server để gửi OTP cho {email}...")
        time.sleep(2)


        print(f" [OTP WORKER] GỬI THÀNH CÔNG! Mã OTP của {username} là: [{otp}]")
        print("-" * 50)

        # 3. Chốt hạ: Báo cáo với RabbitMQ là "Tôi đã làm xong, hãy xóa tin nhắn này đi!"
        ch.basic_ack(delivery_tag=method.delivery_tag)

    except Exception as e:
        print(f" [OTP WORKER] Có lỗi xảy ra: {str(e)}")
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)


def main():
    connection = pika.BlockingConnection(pika.ConnectionParameters(host=RABBITMQ_HOST))
    channel = connection.channel()


    channel.queue_declare(queue=OTP_QUEUE, durable=True)

    # Đảm bảo phân chia công việc công bằng: Làm xong 1 job mới được nhận job tiếp theo
    channel.basic_qos(prefetch_count=1)

    # Đăng ký hàm callback với Queue
    channel.basic_consume(queue=OTP_QUEUE, on_message_callback=process_send_otp)

    print(" OTP Worker (RabbitMQ) đã khởi động!")
    print(f"Đang lắng nghe hàng đợi: '{OTP_QUEUE}'.\n")

    channel.start_consuming()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n Đã tắt OTP Worker.")