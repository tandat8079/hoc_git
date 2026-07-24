import json
import time
import uuid
import pika


def publish_multi_exchange_test():
    connection = pika.BlockingConnection(
        pika.ConnectionParameters('localhost')
    )
    channel = connection.channel()

    FANOUT_EXCHANGE = 'bookstore_order_fanout'
    DIRECT_EXCHANGE = 'bookstore_admin_direct'
    EMAIL_QUEUE = 'email_notification_queue'
    ROUTING_KEY_ADMIN = 'send_admin_email'

    channel.exchange_declare(
        exchange=FANOUT_EXCHANGE, exchange_type='fanout', durable=True
    )
    channel.exchange_declare(
        exchange=DIRECT_EXCHANGE, exchange_type='direct', durable=True
    )

    channel.queue_declare(queue=EMAIL_QUEUE, durable=True)

    channel.queue_bind(exchange=FANOUT_EXCHANGE, queue=EMAIL_QUEUE)
    channel.queue_bind(
        exchange=DIRECT_EXCHANGE,
        queue=EMAIL_QUEUE,
        routing_key=ROUTING_KEY_ADMIN,
    )

    print('🚀 Bắt đầu test bắn tin qua 2 Exchanges khác nhau...\n')

    # Fanout
    event_id_1 = f'EVT_FANOUT_{uuid.uuid4().hex[:6].upper()}'
    payload_fanout = {
        'event_id': event_id_1,
        'source_exchange': FANOUT_EXCHANGE,
        'action': 'ORDER_CREATED',
        'object_id': 'BK_ORD_8888',
        'timestamp': int(
            time.time() * 1000
        ),
        'payload': {'email': 'khachhang@gmail.com', 'total_price': 250000},
    }

    channel.basic_publish(
        exchange=FANOUT_EXCHANGE,
        routing_key='',
        body=json.dumps(payload_fanout),
        properties=pika.BasicProperties(
            delivery_mode=2,
            content_type='application/json',
        ),
    )
    print(
        f'[FANOUT] Đã bắn tin Mua Sách (Order Created) | event_id: {event_id_1}'
    )

    time.sleep(0.1)

    # direct
    event_id_2 = f'EVT_DIRECT_{uuid.uuid4().hex[:6].upper()}'
    payload_direct = {
        'event_id': event_id_2,
        'source_exchange': DIRECT_EXCHANGE,
        'action': 'USER_UPGRADED_VIP',
        'object_id': 'USER_9999',
        'timestamp': int(time.time() * 1000),
        'payload': {
            'email': 'khachhang@gmail.com',
            'message': 'Tài khoản của bạn đã được nâng cấp lên VIP 1!',
        },
    }

    channel.basic_publish(
        exchange=DIRECT_EXCHANGE,
        routing_key=ROUTING_KEY_ADMIN,
        body=json.dumps(payload_direct),
        properties=pika.BasicProperties(
            delivery_mode=2, content_type='application/json'
        ),
    )
    print(
        f' [DIRECT] Đã bắn tin Admin (Upgrade VIP) | event_id: {event_id_2}'
    )

    connection.close()
    print('\n Hoàn thành bắn test! Dữ liệu đã nằm an toàn trong Queue.')


if __name__ == '__main__':
    publish_multi_exchange_test()