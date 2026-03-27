"""
FastAPI REST API for Smart Service system
"""
from fastapi import FastAPI, HTTPException, Depends, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Optional
from pydantic import BaseModel
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_manager import DatabaseManager
from database.models import Table, TableSession, Analytics, OccupancyEvent
from api.websocket_manager import manager
from api.video_stream import streamer
from api.detection_stream import detection_streamer

app = FastAPI(
    title="Smart Service API",
    description="Restaurant table occupancy monitoring API",
    version="1.0.0"
)

# Mount dashboard
dashboard_path = os.path.join(os.path.dirname(__file__), '..', '..', 'dashboard')
if os.path.exists(dashboard_path):
    app.mount("/dashboard", StaticFiles(directory=dashboard_path), name="dashboard")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global database manager (will be initialized on startup)
db_manager = None


# Pydantic models
class TableResponse(BaseModel):
    id: int
    table_number: int
    zone: str
    capacity: int
    
    class Config:
        from_attributes = True


class SessionResponse(BaseModel):
    id: int
    table_id: int
    start_time: datetime
    end_time: Optional[datetime]
    num_customers: int
    wait_time_seconds: float
    service_started: bool
    
    class Config:
        from_attributes = True


class AnalyticsResponse(BaseModel):
    timestamp: datetime
    total_tables: int
    occupied_tables: int
    occupancy_rate: float
    avg_wait_time: float
    avg_table_time: float
    total_customers: int
    
    class Config:
        from_attributes = True


async def broadcast_analytics_loop():
    """Background task to broadcast analytics via WebSocket"""
    import asyncio
    while True:
        try:
            await asyncio.sleep(2)  # Broadcast every 2 seconds
            if detection_streamer.latest_analytics:
                await manager.send_analytics_update(detection_streamer.latest_analytics)
        except Exception as e:
            print(f"Error broadcasting analytics: {e}")


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    global db_manager
    import yaml
    import os
    import asyncio
    # Get absolute path to config
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    config_path = os.path.join(base_dir, 'config', 'config.simple.yaml')
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    db_manager = DatabaseManager(config)
    
    # Start analytics broadcasting task
    asyncio.create_task(broadcast_analytics_loop())


@app.get("/")
async def root():
    return {
        "message": "Smart Service API",
        "version": "1.0.0",
        "status": "running",
        "dashboard": "/dashboard/index.html",
        "docs": "/docs"
    }


@app.get("/dashboard")
async def dashboard_redirect():
    """Redirect to dashboard"""
    dashboard_file = os.path.join(dashboard_path, 'index.html')
    if os.path.exists(dashboard_file):
        return FileResponse(dashboard_file)
    return {"error": "Dashboard not found"}


@app.get("/tables", response_model=List[TableResponse])
async def get_tables():
    """Get all tables"""
    with db_manager.get_session() as session:
        tables = session.query(Table).all()
        # Convert to dict to avoid detached instance error
        return [
            {
                'id': t.id,
                'table_number': t.table_number,
                'zone': t.zone,
                'capacity': t.capacity
            }
            for t in tables
        ]


@app.get("/tables/with-sessions")
async def get_tables_with_sessions():
    """Get all tables with their current session info"""
    with db_manager.get_session() as session:
        tables = session.query(Table).all()
        result = []
        
        for table in tables:
            # Get active session
            active_session = session.query(TableSession).filter(
                TableSession.table_id == table.id,
                TableSession.end_time.is_(None)
            ).first()
            
            table_data = {
                'id': table.id,
                'table_number': table.table_number,
                'zone': table.zone,
                'capacity': table.capacity,
                'session': None
            }
            
            if active_session:
                # Calculate wait time
                wait_time = 0
                if not active_session.service_started and active_session.start_time:
                    wait_time = (datetime.utcnow() - active_session.start_time).total_seconds()
                else:
                    wait_time = active_session.wait_time_seconds
                
                table_data['session'] = {
                    'id': active_session.id,
                    'start_time': active_session.start_time.isoformat(),
                    'num_customers': active_session.num_customers,
                    'wait_time_seconds': wait_time,
                    'service_started': active_session.service_started
                }
            
            result.append(table_data)
        
        return result


@app.get("/tables/{table_number}/history")
async def get_table_history(
    table_number: int,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = 50
):
    """Get session history for a specific table with filters"""
    with db_manager.get_session() as session:
        # Find table
        table = session.query(Table).filter_by(table_number=table_number).first()
        if not table:
            raise HTTPException(status_code=404, detail="Table not found")
        
        # Query sessions
        query = session.query(TableSession).filter(TableSession.table_id == table.id)
        
        if start_date:
            query = query.filter(TableSession.start_time >= start_date)
        if end_date:
            query = query.filter(TableSession.start_time <= end_date)
        
        sessions = query.order_by(TableSession.start_time.desc()).limit(limit).all()
        
        result = []
        for sess in sessions:
            # Get all events for this session
            events = session.query(OccupancyEvent).filter(
                OccupancyEvent.session_id == sess.id
            ).order_by(OccupancyEvent.timestamp).all()
            
            # Calculate duration
            duration = None
            if sess.end_time:
                duration = (sess.end_time - sess.start_time).total_seconds()
            
            result.append({
                'id': sess.id,
                'start_time': sess.start_time.isoformat(),
                'end_time': sess.end_time.isoformat() if sess.end_time else None,
                'duration_seconds': duration,
                'num_customers': sess.num_customers,
                'wait_time_seconds': sess.wait_time_seconds,
                'service_started': sess.service_started,
                'events': [
                    {
                        'timestamp': e.timestamp.isoformat(),
                        'type': e.event_type,
                        'num_people': e.num_people
                    }
                    for e in events
                ]
            })
        
        return {
            'table_number': table_number,
            'table_id': table.id,
            'sessions': result
        }


@app.post("/tables")
async def create_table(table_data: dict):
    """Create or update a table in database"""
    try:
        print(f"📥 Received table data: {table_data}")
        
        # Validate required fields
        if 'table_number' not in table_data:
            print("❌ Missing table_number")
            raise HTTPException(status_code=400, detail="table_number is required")
        if 'x1' not in table_data or 'y1' not in table_data or 'x2' not in table_data or 'y2' not in table_data:
            print(f"❌ Missing coordinates. Has: {list(table_data.keys())}")
            raise HTTPException(status_code=400, detail=f"Coordinates (x1, y1, x2, y2) are required. Received: {list(table_data.keys())}")
        
        with db_manager.get_session() as session:
            # Check if table exists
            existing = session.query(Table).filter_by(
                table_number=table_data['table_number']
            ).first()
            
            if existing:
                # Update existing
                existing.zone = table_data.get('zone', 'main')
                existing.capacity = table_data.get('capacity', 4)
                existing.x1 = int(table_data['x1'])
                existing.y1 = int(table_data['y1'])
                existing.x2 = int(table_data['x2'])
                existing.y2 = int(table_data['y2'])
                session.flush()
                print(f"✅ Updated table {table_data['table_number']} in database (DB ID: {existing.id})")
            else:
                # Create new
                new_table = Table(
                    table_number=table_data['table_number'],
                    zone=table_data.get('zone', 'main'),
                    capacity=table_data.get('capacity', 4),
                    x1=int(table_data['x1']),
                    y1=int(table_data['y1']),
                    x2=int(table_data['x2']),
                    y2=int(table_data['y2'])
                )
                session.add(new_table)
                session.flush()
                print(f"✅ Created table {table_data['table_number']} in database (DB ID: {new_table.id})")
            
            return {"message": "Table saved successfully"}
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"Error saving table: {e}")
        print(f"Table data received: {table_data}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/tables/{table_id}/current-session", response_model=Optional[SessionResponse])
async def get_current_session(table_id: int):
    """Get current active session for a table"""
    with db_manager.get_session() as session:
        table_session = session.query(TableSession).filter(
            TableSession.table_id == table_id,
            TableSession.end_time.is_(None)
        ).first()
        return table_session


@app.delete("/tables/{table_id}")
async def delete_table(table_id: int):
    """Delete a table"""
    try:
        with db_manager.get_session() as session:
            table = session.query(Table).filter_by(id=table_id).first()
            if not table:
                raise HTTPException(status_code=404, detail="Table not found")
            session.delete(table)
            session.flush()
        return {"message": "Table deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sessions/active", response_model=List[SessionResponse])
async def get_active_sessions():
    """Get all active table sessions"""
    with db_manager.get_session() as session:
        sessions = session.query(TableSession).filter(
            TableSession.end_time.is_(None)
        ).all()
        return sessions


@app.get("/analytics/current")
async def get_current_analytics():
    """Get latest analytics snapshot"""
    # Try to get from detection streamer first (real-time)
    if detection_streamer.latest_analytics:
        return detection_streamer.latest_analytics
    
    # Fallback to database
    with db_manager.get_session() as session:
        latest = session.query(Analytics).order_by(
            Analytics.timestamp.desc()
        ).first()
        if not latest:
            # Return default values if no data
            return {
                'total_tables': 0,
                'occupied_tables': 0,
                'total_customers': 0,
                'tables_waiting': 0,
                'avg_wait_time': 0,
                'avg_table_time': 0,
                'timestamp': datetime.utcnow().isoformat()
            }
        return {
            'total_tables': latest.total_tables,
            'occupied_tables': latest.occupied_tables,
            'total_customers': latest.total_customers,
            'tables_waiting': 0,  # Not stored in old analytics, calculate from real-time
            'avg_wait_time': latest.avg_wait_time,
            'avg_table_time': latest.avg_table_time,
            'timestamp': latest.timestamp.isoformat()
        }


@app.get("/analytics/summary")
async def get_analytics_summary(
    hours: int = 24,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
):
    """Get analytics summary for time period"""
    if not start_date:
        start_date = datetime.utcnow() - timedelta(hours=hours)
    if not end_date:
        end_date = datetime.utcnow()
    
    with db_manager.get_session() as session:
        analytics = session.query(Analytics).filter(
            Analytics.timestamp >= start_date,
            Analytics.timestamp <= end_date
        ).all()
        
        if not analytics:
            return {
                "period": {"start": start_date, "end": end_date},
                "summary": "No data available"
            }
        
        # Calculate aggregates
        avg_occupancy = sum(a.occupancy_rate for a in analytics) / len(analytics)
        avg_wait = sum(a.avg_wait_time for a in analytics) / len(analytics)
        total_customers = sum(a.total_customers for a in analytics)
        
        return {
            "period": {"start": start_date, "end": end_date},
            "data_points": len(analytics),
            "avg_occupancy_rate": round(avg_occupancy, 2),
            "avg_wait_time_seconds": round(avg_wait, 2),
            "total_customers_served": total_customers,
            "peak_occupancy": max(a.occupancy_rate for a in analytics)
        }


@app.post("/tables/{table_id}/mark-served")
async def mark_table_served(table_id: int):
    """Mark that a table has been served"""
    # Mark in detection streamer (updates real-time tracking)
    success = detection_streamer.mark_table_served(table_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="No active session for this table or table not found")
    
    return {"message": f"Table {table_id} marked as served"}


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow()}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await manager.connect(websocket)
    try:
        # Send initial analytics if available
        if manager.analytics_cache:
            await websocket.send_json({
                'type': 'initial_data',
                'data': manager.analytics_cache
            })
        
        # Keep connection alive and handle incoming messages
        while True:
            data = await websocket.receive_text()
            # Echo back or handle commands
            await websocket.send_json({
                'type': 'pong',
                'message': 'Connection alive'
            })
    except WebSocketDisconnect:
        manager.disconnect(websocket)


@app.get("/ws/test")
async def test_websocket():
    """Test WebSocket broadcast"""
    await manager.broadcast({
        'type': 'test',
        'message': 'Test broadcast',
        'timestamp': datetime.utcnow().isoformat()
    })
    return {"message": "Broadcast sent"}


@app.post("/internal/broadcast-analytics")
async def broadcast_analytics(analytics: dict):
    """Internal endpoint to broadcast analytics via WebSocket"""
    await manager.send_analytics_update(analytics)
    return {"status": "broadcasted"}


@app.get("/cameras")
async def get_cameras():
    """Get list of available cameras"""
    return streamer.get_camera_list()


@app.post("/cameras")
async def add_camera(camera: dict):
    """Add new camera"""
    try:
        import yaml
        import os
        
        # Load config
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        config_path = os.path.join(base_dir, 'config', 'config.simple.yaml')
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Add camera
        if 'cameras' not in config:
            config['cameras'] = []
        
        config['cameras'].append({
            'id': camera['id'],
            'source': camera['source'],
            'name': camera['name'],
            'enabled': camera.get('enabled', True)
        })
        
        # Save config
        with open(config_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)
        
        # Reload cameras in both streamers
        streamer.load_cameras()
        detection_streamer.load_config()
        
        return {"message": "Camera added successfully", "camera": camera}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/cameras/{camera_id}")
async def update_camera(camera_id: str, camera: dict):
    """Update camera configuration"""
    try:
        import yaml
        import os
        
        # Load config
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        config_path = os.path.join(base_dir, 'config', 'config.simple.yaml')
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Find and update camera
        cameras = config.get('cameras', [])
        for i, cam in enumerate(cameras):
            if cam['id'] == camera_id:
                cameras[i] = {
                    'id': camera.get('id', camera_id),
                    'source': camera['source'],
                    'name': camera['name'],
                    'enabled': camera.get('enabled', True)
                }
                break
        else:
            raise HTTPException(status_code=404, detail="Camera not found")
        
        # Save config
        with open(config_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)
        
        # Reload cameras in both streamers
        streamer.load_cameras()
        detection_streamer.load_config()
        
        return {"message": "Camera updated successfully", "camera": camera}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/cameras/{camera_id}")
async def delete_camera(camera_id: str):
    """Delete camera"""
    try:
        import yaml
        import os
        
        # Load config
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        config_path = os.path.join(base_dir, 'config', 'config.simple.yaml')
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Remove camera
        cameras = config.get('cameras', [])
        config['cameras'] = [cam for cam in cameras if cam['id'] != camera_id]
        
        if len(config['cameras']) == len(cameras):
            raise HTTPException(status_code=404, detail="Camera not found")
        
        # Save config
        with open(config_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)
        
        # Reload cameras in both streamers
        streamer.load_cameras()
        detection_streamer.load_config()
        
        return {"message": "Camera deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/video/{camera_id}")
async def video_feed(camera_id: str):
    """Stream raw video feed from camera"""
    return StreamingResponse(
        streamer.generate_frames(camera_id),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )


@app.get("/video/{camera_id}/detection")
async def detection_feed(camera_id: str):
    """Stream video with detection overlays"""
    return StreamingResponse(
        detection_streamer.generate_frames(camera_id),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )


@app.get("/camera/{camera_id}/resolution")
async def get_camera_resolution(camera_id: str):
    """Get camera resolution for zone drawing"""
    import cv2
    cap = detection_streamer.get_camera(camera_id)
    if cap is None:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    # Get actual camera resolution - this is what we use for processing
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    # Return the actual resolution (no resizing, use native camera resolution)
    return {
        "width": width,
        "height": height
    }


@app.post("/detection/reload")
async def reload_detection():
    """Reload detection configuration"""
    detection_streamer.load_config()
    return {"message": "Detection config reloaded"}


@app.post("/config/update-zones")
async def update_zones(data: dict):
    """Update table zones in config and sync with database"""
    try:
        import yaml
        import os
        
        # Load config
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        config_path = os.path.join(base_dir, 'config', 'config.simple.yaml')
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Update zones
        if 'zones' not in config:
            config['zones'] = {}
        
        config['zones']['tables'] = [
            {
                'id': table['id'],
                'bbox': table['bbox'],
                'capacity': table.get('capacity', 4),
                'zone': table.get('zone', 'main')
            }
            for table in data.get('tables', [])
        ]
        
        # Save config
        with open(config_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)
        
        # Sync database with new config
        print("🔄 Syncing database with config...")
        db_manager.init_tables(config['zones']['tables'])
        
        # Reload detection streamer to pick up new zones
        detection_streamer.load_config()
        
        return {"message": "Zones updated and database synced successfully"}
    except Exception as e:
        import traceback
        print(f"Error updating zones: {e}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
