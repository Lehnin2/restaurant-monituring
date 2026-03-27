# Table Synchronization Fix

## Problem
The system had a database sync issue where:
1. Config file uses `table_number` (e.g., 1, 2, 3)
2. Database uses auto-increment `id` (e.g., 12, 15, 16)
3. Detection stream tried to create sessions using config IDs, causing foreign key errors
4. Drawing new tables would create orphaned database entries

## Solution
Implemented automatic table synchronization between config and database:

### 1. Enhanced `db_manager.init_tables()`
- Now syncs tables bidirectionally
- Removes tables not in config
- Updates existing tables
- Creates new tables
- Logs all operations

### 2. Updated `/config/update-zones` endpoint
- Saves to config file
- Automatically syncs database
- Reloads detection streamer

### 3. Updated `/tables` POST endpoint
- Creates/updates tables in database
- Logs database IDs for debugging

### 4. Fixed detection_stream session creation
- Looks up database ID from table_number
- Uses correct database ID for foreign key
- Better error messages

## Usage

### Drawing New Tables
1. Draw tables in UI (Settings page)
2. System automatically:
   - Saves to config
   - Syncs database
   - Reloads detection

### Manual Database Reset
If database gets out of sync:
```bash
python scripts/reset_database.py
```

## Key Changes
- `db_manager.py`: Bidirectional sync logic
- `main.py`: Auto-sync on zone updates
- `detection_stream.py`: Proper ID lookup
- `reset_database.py`: Clean slate script

## Testing
1. Start system: `python -m uvicorn src.api.main:app --reload`
2. Draw tables in Settings
3. Check logs for "✅ Created table X in database (DB ID: Y)"
4. Verify Dashboard shows correct tables
5. Test person sitting → session creation
6. Test bottle on table → serving detection
