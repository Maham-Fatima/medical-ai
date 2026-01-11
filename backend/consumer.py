import json, os, pika
from database import SessionLocal
from models import Report
from ocr import extract_text_from_image
from analysis import analyze_text_with_gemini

def callback(ch, method, properties, body):
    data = json.loads(body)
    token = data["token"]
    file_path = data["file_path"]

    db = SessionLocal()
    report = db.query(Report).filter_by(token=token).first()
    report.status = "PROCESSING"
    db.commit()

    try:
        text = extract_text_from_image(file_path)
        ai = analyze_text_with_gemini(text, data["city"])

        report.status = "COMPLETED"
        report.diagnosis = ai["diagnosis"]
        report.severity = ai["severity"]
        report.recommendation = ai["recommendation"]

        db.commit()
        os.remove(file_path)
        ch.basic_ack(delivery_tag=method.delivery_tag)

    except Exception as e:
        print("Error processing report:", e)
        report.status = "FAILED"
        db.commit()
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

    finally:
        db.close()

def start():
    connection = pika.BlockingConnection(pika.ConnectionParameters("localhost"))
    channel = connection.channel()
    channel.queue_declare(queue="report_tasks", durable=True)
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue="report_tasks", on_message_callback=callback)
    print("Worker running...")
    channel.start_consuming()

if __name__ == "__main__":
    start()
