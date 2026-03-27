"""
PostgreSQL database models
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class Table(Base):
    __tablename__ = "tables"
    
    id = Column(Integer, primary_key=True)
    table_number = Column(Integer, unique=True, nullable=False)
    zone = Column(String(50))
    capacity = Column(Integer)
    x1 = Column(Integer)
    y1 = Column(Integer)
    x2 = Column(Integer)
    y2 = Column(Integer)
    
    sessions = relationship("TableSession", back_populates="table")


class TableSession(Base):
    __tablename__ = "table_sessions"
    
    id = Column(Integer, primary_key=True)
    table_id = Column(Integer, ForeignKey("tables.id"))
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime, nullable=True)
    num_customers = Column(Integer)
    wait_time_seconds = Column(Float, default=0)
    service_started = Column(Boolean, default=False)
    
    table = relationship("Table", back_populates="sessions")
    events = relationship("OccupancyEvent", back_populates="session")


class OccupancyEvent(Base):
    __tablename__ = "occupancy_events"
    
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("table_sessions.id"))
    timestamp = Column(DateTime, default=datetime.utcnow)
    event_type = Column(String(50))  # 'seated', 'waiting', 'served', 'left'
    num_people = Column(Integer)
    frame_number = Column(Integer)
    
    session = relationship("TableSession", back_populates="events")


class Analytics(Base):
    __tablename__ = "analytics"
    
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    total_tables = Column(Integer)
    occupied_tables = Column(Integer)
    occupancy_rate = Column(Float)
    avg_wait_time = Column(Float)
    avg_table_time = Column(Float)
    total_customers = Column(Integer)
