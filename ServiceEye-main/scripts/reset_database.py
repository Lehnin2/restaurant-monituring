#!/usr/bin/env python3
"""
Reset database tables to match config
"""
import sys
import os
import yaml

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from database.db_manager import DatabaseManager
from database.models import Table, TableSession

# Load config
config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'config.simple.yaml')
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

# Initialize database
db_manager = DatabaseManager(config)

print("🗑️  Clearing existing tables and sessions...")
with db_manager.get_session() as session:
    # Delete all sessions first (foreign key constraint)
    session.query(TableSession).delete()
    # Delete all tables
    session.query(Table).delete()
    session.commit()
    print("✅ Cleared all tables and sessions")

print("\n📋 Creating tables from config...")
table_zones = config.get('zones', {}).get('tables', [])
with db_manager.get_session() as session:
    for zone in table_zones:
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
        print(f"✅ Created Table {zone['id']} (DB ID: {table.id})")

print("\n✨ Database reset complete!")
print(f"Total tables: {len(table_zones)}")
