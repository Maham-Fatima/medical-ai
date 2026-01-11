import pika
import json

def publish_to_queue(message: dict):
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(host='localhost')   # if your RabbitMQ runs in Docker/Podman
    )
    channel = connection.channel()

    channel.queue_declare(queue='report_tasks', durable=True)

    channel.basic_publish(
        exchange='',
        routing_key='report_tasks',
        body=json.dumps(message),
        properties=pika.BasicProperties(
            delivery_mode=2  # persistent
        )
    )

    connection.close()
