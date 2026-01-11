from fastapi import FastAPI, UploadFile, File, Form
from azure.storage.blob import BlobServiceClient
import shutil
import asyncio
from fastapi.responses import StreamingResponse
from database import SessionLocal, engine
from models import Base, Report
from ocr import extract_text_from_image
from analysis import analyze_text_with_gemini
import os
from producer import publish_to_queue
import json
import uuid
from fastapi.middleware.cors import CORSMiddleware

# Create DB tables

Base.metadata.create_all(bind=engine)


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)
# Azure Blob setup
# CONNECTION_STRING = "<AZURE_BLOB_CONNECTION_STRING>"
# CONTAINER_NAME = "reports"
# blob_service_client = BlobServiceClient.from_connection_string(CONNECTION_STRING)
# container_client = blob_service_client.get_container_client(CONTAINER_NAME)
@app.get("/")
async def root():
    return {"message": "Medical Report Analysis API"}

@app.post("/upload-report/")
async def upload_report(
    user_name: str = Form(...),
    city: str = Form(...),
    file: UploadFile = File(...)
):
    token = str(uuid.uuid4())
    print(token)
    file_path = f"uploads/{token}_{file.filename}"
    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    db = SessionLocal()
    report = Report(
        token= token,
        user_name=user_name,
        city=city,
        status="PENDING"
    )
    db.add(report)
    db.commit()
    db.close()

    publish_to_queue({
        "token": token,
        "user_name": user_name,
        "city": city,
        "file_path": file_path
    })

    print(f"Published task for token: {token}")
    return {"token": token}

@app.get("/events/{token}")
async def sse(token: str):

    async def event_generator():
        print("SSE connected for token:", token)
        last_status = None
        trials = 10
        yield f"data: {json.dumps({'status': 'CONNECTED'})}\n\n"
        while True:
            db = SessionLocal()
            report = db.query(Report).filter_by(token=token).first()
            db.close()

            if not report:
                yield f"data: {json.dumps({'error': 'not found'})}\n\n"
                break

            payload = {
                "status": report.status,
                "diagnosis": report.diagnosis,
                "severity": report.severity,
                "recommendation": report.recommendation
            }

            if payload != last_status:
                yield f"data: {json.dumps(payload)}\n\n"
                last_status = payload

            if report.status in ("COMPLETED", "FAILED"):
                break
            trials -= 1
            if trials <= 0:
                yield f"data: {json.dumps({'error': 'timeout'})}\n\n"
                break
            await asyncio.sleep(2)

    return StreamingResponse(event_generator(), media_type="text/event-stream", headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        })
