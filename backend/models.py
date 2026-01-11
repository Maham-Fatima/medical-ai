from sqlalchemy import Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    token = Column(String(64), unique=True, index=True)
    user_name = Column(String(100))
    city = Column(String(100))
    status = Column(String(20), default="PENDING")  # PENDING, PROCESSING, COMPLETED, FAILED
    diagnosis = Column(String(255), nullable=True)
    severity = Column(String(50), nullable=True)
    recommendation = Column(String(255), nullable=True)
    file_name = Column(String(255))