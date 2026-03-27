"""
PostgreSQL database manager
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
from datetime import datetime
from .models import Base, Table, TableSession, OccupancyEvent, Analytics


class DatabaseManager:
    def __init__(self, config):
        db_config = config['database']
        
        # Use environment variables if available (for Docker), otherwise use config
        host = os.getenv('DATABASE_HOST', db_config['host'])
        port = os.getenv('DATABASE_PORT', db_config['port'])
        name = os.getenv('DATABASE_NAME', db_config['name'])
        user = os.getenv('DATABASE_USER', db_config['user'])
        password = os.getenv('DATABASE_PASSWORD', db_config['password'])
        
        self.engine = create_engine(
            f"postgresql://{user}:{password}@{host}:{port}/{name}"
        )
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)
    
    @contextmanager
    def get_session(self):
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def init_tables(self, table_zones):
        """Initialize table definitions from config - sync with database"""
        with self.get_session() as session:
            # Get all existing table numbers
            existing_tables = {t.table_number: t for t in session.query(Table).all()}
            config_table_numbers = {zone['id'] for zone in table_zones}
            
            # Remove tables that are no longer in config
            for table_num, table in existing_tables.items():
                if table_num not in config_table_numbers:
                    print(f"🗑️  Removing table {table_num} (not in config)")
                    session.delete(table)
            
            # Add or update tables from config
            for zone in table_zones:
                existing = existing_tables.get(zone['id'])
                if existing:
                    # Update existing table
                    existing.zone = zone.get('zone', 'main')
                    existing.capacity = zone.get('capacity', 4)
                    existing.x1 = zone['bbox'][0]
                    existing.y1 = zone['bbox'][1]
                    existing.x2 = zone['bbox'][2]
                    existing.y2 = zone['bbox'][3]
                    print(f"✅ Updated table {zone['id']} in database")
                else:
                    # Create new table
                    table = Table(
                        table_number=zone['id'],
                        zone=zone.get('zone', 'main'),
                        capacity=zone.get('capacity', 4),
                        x1=zone['bbox'][0],
                        y1=zone['bbox'][1],
                        x2=zone['bbox'][2],
                        y2=zone['bbox'][3]
                    )
                    session.add(table)
                    session.flush()
                    print(f"✅ Created table {zone['id']} in database (DB ID: {table.id})")
    
    def create_session(self, table_id, num_customers):
        """Create new table session"""
        with self.get_session() as session:
            table_session = TableSession(
                table_id=table_id,
                num_customers=num_customers
            )
            session.add(table_session)
            session.flush()
            return table_session.id
    
    def update_session(self, session_id, **kwargs):
        """Update table session"""
        with self.get_session() as session:
            table_session = session.query(TableSession).get(session_id)
            if table_session:
                for key, value in kwargs.items():
                    setattr(table_session, key, value)
    
    def add_event(self, session_id, event_type, num_people, frame_number):
        """Add occupancy event"""
        with self.get_session() as session:
            event = OccupancyEvent(
                session_id=session_id,
                event_type=event_type,
                num_people=num_people,
                frame_number=frame_number
            )
            session.add(event)
    
    def save_analytics(self, analytics_data):
        """Save analytics snapshot"""
        with self.get_session() as session:
            analytics = Analytics(**analytics_data)
            session.add(analytics)
    
    def get_active_sessions(self):
        """Get all active table sessions"""
        with self.get_session() as session:
            return session.query(TableSession).filter(
                TableSession.end_time.is_(None)
            ).all()
    
    def get_analytics_summary(self, start_date=None, end_date=None):
        """Get analytics summary for date range"""
        with self.get_session() as session:
            query = session.query(Analytics)
            if start_date:
                query = query.filter(Analytics.timestamp >= start_date)
            if end_date:
                query = query.filter(Analytics.timestamp <= end_date)
            return query.all()
