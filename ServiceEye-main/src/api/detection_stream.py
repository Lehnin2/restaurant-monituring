"""
Detection video streaming with table zones and person detection
"""
import cv2
import numpy as np
import yaml
from ultralytics import YOLO
from datetime import datetime
import os


class DetectionStreamer:
    """Stream video with detection overlays"""
    
    def __init__(self):
        self.cameras = {}
        self.model = None
        self.food_model = None  # Separate model for food detection
        self.tables = {}
        self.db_manager = None
        self.processing_resolution = None  # Will be set from first camera frame
        self.last_analytics_time = None
        self.latest_analytics = None
        self.load_config()
    
    def load_config(self):
        """Load configuration"""
        try:
            import sys
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            config_path = os.path.join(base_dir, 'config', 'config.simple.yaml')
            
            # Add src to path for imports
            sys.path.insert(0, os.path.join(base_dir, 'src'))
            
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
            
            # Initialize database manager
            if self.db_manager is None:
                from database.db_manager import DatabaseManager
                self.db_manager = DatabaseManager(self.config)
            
            # Load YOLO models
            if self.model is None:
                # Always load pose model for accurate sitting detection
                self.model = YOLO(self.config['detection']['pose_model_path'])
                print("✅ Loaded YOLOv8-pose model for sitting detection")
                
                # Also load regular model for food/object detection
                self.food_model = YOLO(self.config['detection']['model_path'])
                print("✅ Loaded YOLOv8 model for food detection")
            
            # Load cameras
            for cam in self.config.get('cameras', []):
                if cam.get('enabled', True):
                    self.cameras[cam['id']] = {
                        'source': cam['source'],
                        'name': cam['name'],
                        'cap': None
                    }
            
            # Load table zones - always reload from config
            self.tables = {}
            for table in self.config.get('zones', {}).get('tables', []):
                self.tables[table['id']] = {
                    'bbox': table['bbox'],
                    'name': f"Table {table['id']}",
                    'capacity': table.get('capacity', 4),
                    'people_count': 0,
                    'occupied': False,
                    'detection_history': [],
                    'session_id': None,
                    'session_start': None,
                    'wait_start': None,
                    'served': False,
                    'customer_count': 0,  # Baseline customer count when seated
                    'food_items_count': 0,  # Count of food/dining items detected
                    'food_detection_history': []  # Track food items over time
                }
            
            print(f"✅ Loaded {len(self.tables)} tables from config")
            
            # Initialize tables in database
            if self.db_manager:
                self.db_manager.init_tables(self.config.get('zones', {}).get('tables', []))
        except Exception as e:
            print(f"Error loading config: {e}")
    
    def get_camera(self, camera_id):
        """Get or create camera capture"""
        if camera_id not in self.cameras:
            return None
        
        cam = self.cameras[camera_id]
        
        if cam['cap'] is None or not cam['cap'].isOpened():
            try:
                # Convert source to int if it's a numeric string
                source = cam['source']
                try:
                    source = int(source)
                except (ValueError, TypeError):
                    pass
                cam['cap'] = cv2.VideoCapture(source)
                # Set timeout to avoid blocking
                if cam['cap'].isOpened():
                    cam['cap'].set(cv2.CAP_PROP_BUFFERSIZE, 1)
            except Exception as e:
                print(f"Error opening camera {camera_id}: {e}")
                return None
        
        return cam['cap']
    
    def process_frame(self, frame):
        """Process frame with detection and annotations"""
        if frame is None or frame.size == 0:
            return None
        
        # Run BOTH models
        # 1. Pose model for people/sitting detection (lower confidence for better detection)
        pose_results = self.model(frame, conf=0.3, verbose=False)[0]
        
        # 2. Regular model for food/object detection (very low confidence to catch bottles/cups)
        food_results = self.food_model(frame, conf=0.2, verbose=False)[0]
        
        # COCO dataset class IDs for food/dining items
        FOOD_CLASSES = {
            39: 'bottle',
            40: 'wine glass', 
            41: 'cup',
            42: 'fork',
            43: 'knife',
            44: 'spoon',
            45: 'bowl',
            46: 'banana',
            47: 'apple',
            48: 'sandwich',
            49: 'orange',
            50: 'broccoli',
            51: 'carrot',
            52: 'hot dog',
            53: 'pizza',
            54: 'donut',
            55: 'cake'
        }
        
        # Reset counts
        for table in self.tables.values():
            table['people_count'] = 0
            table['food_items_count'] = 0
        
        # Check if we have pose keypoints
        has_keypoints = hasattr(pose_results, 'keypoints') and pose_results.keypoints is not None
        
        # STEP 1: Process food detections from regular model
        food_detected_globally = 0
        food_in_tables = {}
        for i, box in enumerate(food_results.boxes):
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            cls = int(box.cls[0])
            conf = float(box.conf[0])
            center = ((x1 + x2) / 2, (y1 + y2) / 2)
            
            # Detect food/dining items
            if cls in FOOD_CLASSES:
                food_detected_globally += 1
                in_table = False
                
                # Check which table zone this item is in
                for table_id, table in self.tables.items():
                    bbox = table['bbox']
                    # Count food in ANY table zone (occupied or not, for debugging)
                    if (bbox[0] <= center[0] <= bbox[2] and 
                        bbox[1] <= center[1] <= bbox[3]):
                        in_table = True
                        # Track food per table
                        if table_id not in food_in_tables:
                            food_in_tables[table_id] = []
                        food_in_tables[table_id].append(FOOD_CLASSES[cls])
                        
                        # Only count for occupied tables
                        if table['occupied']:
                            table['food_items_count'] += 1
                        # Draw food item detection
                        color = (255, 165, 0) if table['occupied'] else (0, 255, 255)
                        cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), color, 2)
                        label = f"{FOOD_CLASSES[cls]} {conf:.2f}"
                        cv2.putText(frame, label, (int(x1), int(y1) - 10),
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
                        break
                
                # Draw food outside tables (for debugging)
                if not in_table:
                    cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (128, 128, 128), 1)
                    cv2.putText(frame, FOOD_CLASSES[cls], (int(x1), int(y1) - 10),
                              cv2.FONT_HERSHEY_SIMPLEX, 0.3, (128, 128, 128), 1)
        
        # Log food detections periodically
        if food_detected_globally > 0 and hasattr(self, '_food_log_counter'):
            self._food_log_counter = getattr(self, '_food_log_counter', 0) + 1
            if self._food_log_counter % 30 == 0:  # Log every 30 frames
                print(f"🍴 Food detected: {food_detected_globally} items globally")
                for tid, items in food_in_tables.items():
                    occupied = "OCCUPIED" if self.tables[tid]['occupied'] else "empty"
                    print(f"   Table {tid} ({occupied}): {', '.join(items)}")
        if not hasattr(self, '_food_log_counter'):
            self._food_log_counter = 0
        
        # STEP 2: Process people detections from pose model
        for i, box in enumerate(pose_results.boxes):
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            cls = int(box.cls[0])
            
            if cls == 0:  # Person
                is_sitting = False
                
                # Calculate bounding box dimensions
                width = x2 - x1
                height = y2 - y1
                bbox_area = width * height
                frame_area = frame.shape[0] * frame.shape[1]
                
                # Balanced minimum size (2.5% of frame)
                min_size_ratio = 0.025
                is_large_enough = (bbox_area / frame_area) > min_size_ratio
                
                if has_keypoints and len(pose_results.keypoints.data) > i:
                    # Use pose keypoints to detect sitting
                    kpts = pose_results.keypoints.data[i].cpu().numpy()
                    
                    # Balanced keypoint confidence threshold
                    has_shoulders = (len(kpts) > 5 and kpts[5][2] > 0.18) or (len(kpts) > 6 and kpts[6][2] > 0.18)
                    has_hips = (len(kpts) > 11 and kpts[11][2] > 0.18) or (len(kpts) > 12 and kpts[12][2] > 0.18)
                    has_knees = (len(kpts) > 13 and kpts[13][2] > 0.18) or (len(kpts) > 14 and kpts[14][2] > 0.18)
                    
                    # Need at least shoulders OR hips visible to determine posture
                    if (has_shoulders or has_hips) and is_large_enough:
                        # Calculate shoulder and hip positions
                        shoulder_y = None
                        hip_y = None
                        
                        if has_shoulders:
                            shoulder_y = (kpts[5][1] + kpts[6][1]) / 2 if kpts[5][2] > 0.18 and kpts[6][2] > 0.18 else \
                                        kpts[5][1] if kpts[5][2] > 0.18 else kpts[6][1]
                        if has_hips:
                            hip_y = (kpts[11][1] + kpts[12][1]) / 2 if kpts[11][2] > 0.18 and kpts[12][2] > 0.18 else \
                                   kpts[11][1] if kpts[11][2] > 0.18 else kpts[12][1]
                        
                        # Calculate torso ratio if we have both points
                        if shoulder_y is not None and hip_y is not None:
                            torso_height = abs(hip_y - shoulder_y)
                            torso_ratio = torso_height / height if height > 0 else 1
                            # Balanced: sitting if torso is compressed OR person is clearly wide
                            aspect_ratio = width / height if height > 0 else 0
                            is_sitting = torso_ratio < 0.42 or aspect_ratio > 0.7
                        else:
                            # Only one point visible - use bounding box shape
                            aspect_ratio = width / height if height > 0 else 0
                            is_sitting = aspect_ratio > 0.7
                    else:
                        # Not enough keypoints - use bounding box heuristic
                        aspect_ratio = width / height if height > 0 else 0
                        is_sitting = is_large_enough and aspect_ratio > 0.7
                else:
                    # No pose model - use simple heuristics
                    aspect_ratio = width / height if height > 0 else 0
                    is_sitting = is_large_enough and aspect_ratio > 0.75
                
                center = ((x1 + x2) / 2, (y1 + y2) / 2)
                
                # Draw person bounding box
                color = (0, 255, 0) if is_sitting else (128, 128, 128)
                cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), color, 2)
                label = "Sitting" if is_sitting else "Standing"
                cv2.putText(frame, label, (int(x1), int(y1) - 10),
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
                
                # Only count if person appears to be sitting
                if is_sitting:
                    # Check which table zone
                    for table_id, table in self.tables.items():
                        bbox = table['bbox']
                        if (bbox[0] <= center[0] <= bbox[2] and 
                            bbox[1] <= center[1] <= bbox[3]):
                            table['people_count'] += 1
                            break
        
        # Update table sessions with dwell time filter
        current_time = datetime.now()
        for table_id, table in self.tables.items():
            # Add to detection history (dwell time filter)
            table['detection_history'].append(table['people_count'] > 0)
            table['detection_history'] = table['detection_history'][-15:]  # Keep last 15 frames
            
            # Balanced: Table is occupied if detected in 9 out of last 15 frames (60% threshold)
            has_people = sum(table['detection_history']) >= 9
            
            # Table became occupied - start session
            if has_people and not table['occupied']:
                table['occupied'] = True
                table['session_start'] = current_time
                table['wait_start'] = current_time
                table['served'] = False
                table['customer_count'] = table['people_count']  # Set baseline customer count
                table['food_detection_history'] = []  # Reset food detection
                
                # Create database session - get actual DB table ID
                if self.db_manager:
                    try:
                        with self.db_manager.get_session() as session:
                            from database.models import Table as DBTable
                            db_table = session.query(DBTable).filter_by(table_number=table_id).first()
                            if db_table:
                                table['session_id'] = self.db_manager.create_session(
                                    table_id=db_table.id,  # Use database ID, not config ID
                                    num_customers=table['people_count']
                                )
                                print(f"✅ Created session for table {table_id} (DB ID: {db_table.id}, customers: {table['people_count']})")
                            else:
                                print(f"❌ Table {table_id} not found in database! Please sync config.")
                    except Exception as e:
                        print(f"❌ Error creating session for table {table_id}: {e}")
            
            # Table became free - end session
            elif not has_people and table['occupied']:
                table['occupied'] = False
                
                # Calculate final wait time if not served
                wait_time = 0
                if table['wait_start'] and not table['served']:
                    wait_time = (current_time - table['wait_start']).total_seconds()
                
                # End database session
                if self.db_manager and table['session_id']:
                    try:
                        self.db_manager.update_session(
                            table['session_id'],
                            end_time=current_time,
                            wait_time_seconds=wait_time
                        )
                        print(f"✅ Ended session for table {table_id}")
                    except Exception as e:
                        print(f"❌ Error ending session: {e}")
                
                # Reset all table state
                table['session_id'] = None
                table['session_start'] = None
                table['wait_start'] = None
                table['served'] = False
                table['customer_count'] = 0
                table['food_detection_history'] = []
            
            # Table is occupied - check for serving activity
            elif table['occupied'] and table['session_id']:
                # Track food items detection over time
                table['food_detection_history'].append(table['food_items_count'])
                table['food_detection_history'] = table['food_detection_history'][-30:]  # Keep last 30 frames (~1 second)
                
                # Automatic serving detection using food/plate detection
                # Only serve ONCE per session
                if not table['served'] and len(table['food_detection_history']) >= 15:
                    recent_detections = table['food_detection_history'][-15:]
                    frames_with_food = sum(1 for count in recent_detections if count > 0)
                    
                    # Debug logging every 30 frames
                    if len(table['food_detection_history']) % 30 == 0:
                        print(f"🍽️ Table {table_id}: Food items={table['food_items_count']}, "
                              f"Frames with food={frames_with_food}/15, Served={table['served']}")
                    
                    # Detect food: present in 10+ out of 15 recent frames
                    if frames_with_food >= 10:
                        # Mark as served (only once per session)
                        table['served'] = True
                        wait_time = (current_time - table['wait_start']).total_seconds()
                        
                        # Update database
                        try:
                            self.db_manager.update_session(
                                table['session_id'],
                                service_started=True,
                                wait_time_seconds=wait_time
                            )
                            # Record serving event
                            self.db_manager.add_event(
                                table['session_id'],
                                'served',
                                table['people_count'],
                                0
                            )
                            print(f"🎉 Table {table_id} SERVED! Wait time: {wait_time:.1f}s")
                        except Exception as e:
                            print(f"❌ Error updating served status: {e}")
                
                # Update customer count if it stabilizes at a new level
                try:
                    self.db_manager.update_session(
                        table['session_id'],
                        num_customers=table['people_count']
                    )
                except Exception as e:
                    pass  # Silently fail for periodic updates
        
        # Draw table zones with status
        for table_id, table in self.tables.items():
            bbox = table['bbox']
            
            # Determine color and status
            if table['occupied']:
                color = (0, 0, 255)  # Red for occupied
                wait_time = int((current_time - table['wait_start']).total_seconds()) if table['wait_start'] else 0
                wait_mins = wait_time // 60
                wait_secs = wait_time % 60
                
                food_indicator = f" 🍽️x{table['food_items_count']}" if table['food_items_count'] > 0 else ""
                
                if table['served']:
                    status = f"OCCUPIED ({table['people_count']}/{table['capacity']}) - SERVED{food_indicator}"
                else:
                    status = f"OCCUPIED ({table['people_count']}/{table['capacity']}) - Wait: {wait_mins}:{wait_secs:02d}{food_indicator}"
            else:
                color = (0, 255, 0)  # Green for free
                status = f"FREE (Capacity: {table['capacity']})"
            
            # Draw rectangle
            cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, 3)
            
            # Draw label background
            label = f"{table['name']}: {status}"
            (label_w, label_h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
            cv2.rectangle(frame, (bbox[0], bbox[1] - label_h - 10), 
                         (bbox[0] + label_w + 10, bbox[1]), color, -1)
            
            # Draw label text
            cv2.putText(frame, label, (bbox[0] + 5, bbox[1] - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Draw stats
        total_tables = len(self.tables)
        occupied_tables = sum(1 for t in self.tables.values() if t['occupied'])
        total_customers = sum(t['people_count'] for t in self.tables.values())
        
        stats = [
            f"Tables: {occupied_tables}/{total_tables}",
            f"Customers: {total_customers}",
            f"Food detected: {food_detected_globally}"
        ]
        
        y = 30
        for stat in stats:
            cv2.putText(frame, stat, (10, y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            y += 35
        
        # Broadcast analytics every 2 seconds
        if self.last_analytics_time is None or (current_time - self.last_analytics_time).total_seconds() >= 2:
            self.last_analytics_time = current_time
            analytics = self.calculate_analytics()
            
            # Save to database
            if self.db_manager:
                try:
                    self.db_manager.save_analytics(analytics)
                except Exception as e:
                    pass  # Silently fail
            
            # Store analytics for API access
            self.latest_analytics = analytics
        
        return frame
    
    def calculate_analytics(self):
        """Calculate current analytics snapshot"""
        total_tables = len(self.tables)
        occupied_tables = sum(1 for t in self.tables.values() if t['occupied'])
        total_customers = sum(t['people_count'] for t in self.tables.values() if t['occupied'])
        
        # Calculate tables waiting for service (occupied but not yet served)
        tables_waiting = sum(1 for t in self.tables.values() if t['occupied'] and not t['served'])
        
        # Calculate average wait time for unserved tables
        wait_times = []
        current_time = datetime.now()
        for table in self.tables.values():
            if table['occupied'] and not table['served'] and table['wait_start']:
                wait_time = (current_time - table['wait_start']).total_seconds()
                wait_times.append(wait_time)
        
        avg_wait_time = sum(wait_times) / len(wait_times) if wait_times else 0
        
        return {
            'total_tables': total_tables,
            'occupied_tables': occupied_tables,
            'total_customers': total_customers,
            'tables_waiting': tables_waiting,
            'avg_wait_time': avg_wait_time,
            'avg_table_time': 0,  # Can be calculated from completed sessions
            'timestamp': current_time.isoformat()
        }
    
    def mark_table_served(self, table_id):
        """Mark a table as served - stops wait time tracking"""
        if table_id in self.tables:
            table = self.tables[table_id]
            if table['occupied'] and not table['served']:
                table['served'] = True
                # Calculate wait time
                if table['wait_start']:
                    wait_time = (datetime.now() - table['wait_start']).total_seconds()
                    # Update database session
                    if self.db_manager and table['session_id']:
                        try:
                            self.db_manager.update_session(
                                table['session_id'],
                                service_started=True,
                                wait_time_seconds=wait_time
                            )
                            print(f"✅ Table {table_id} marked as served. Wait time: {wait_time:.0f}s")
                            return True
                        except Exception as e:
                            print(f"Error marking table served: {e}")
                            return False
        return False
    
    def get_processing_resolution(self, camera_id):
        """Get the processing resolution for a camera"""
        if self.processing_resolution is None:
            cap = self.get_camera(camera_id)
            if cap and cap.isOpened():
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                self.processing_resolution = (width, height)
                print(f"✅ Auto-detected camera resolution: {width}x{height}")
            else:
                # Fallback
                self.processing_resolution = (1280, 720)
                print(f"⚠️ Using fallback resolution: 1280x720")
        return self.processing_resolution
    
    def generate_frames(self, camera_id):
        """Generate processed video frames"""
        cap = self.get_camera(camera_id)
        
        if cap is None:
            # Return error frame
            error_frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(error_frame, f"Camera {camera_id} not found", 
                       (50, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            _, buffer = cv2.imencode('.jpg', error_frame)
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            return
        
        # Get processing resolution from camera
        proc_width, proc_height = self.get_processing_resolution(camera_id)
        
        frame_count = 0
        while True:
            success, frame = cap.read()
            
            if not success:
                print(f"⚠️ Failed to read frame from camera {camera_id}")
                error_frame = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(error_frame, "No signal", 
                           (200, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                _, buffer = cv2.imencode('.jpg', error_frame)
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
                continue
            
            # Use native resolution - no resizing needed!
            # The frame is already at the camera's native resolution
            
            # Process frame with detection
            try:
                processed_frame = self.process_frame(frame)
                
                # Check if frame is valid
                if processed_frame is None or processed_frame.size == 0:
                    print(f"⚠️ Processed frame is empty")
                    continue
                
                frame_count += 1
                if frame_count % 30 == 0:  # Log every 30 frames (~1 second)
                    print(f"✅ Detection stream processing frame {frame_count}")
                    
            except Exception as e:
                print(f"❌ Error processing frame: {e}")
                import traceback
                traceback.print_exc()
                continue
            
            # Encode frame
            _, buffer = cv2.imencode('.jpg', processed_frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            
            # Yield frame
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')


# Global detection streamer
detection_streamer = DetectionStreamer()
