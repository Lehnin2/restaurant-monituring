"""
Video streaming endpoints for live camera feeds
"""
import cv2
import numpy as np
from fastapi import Response
from fastapi.responses import StreamingResponse
import yaml


class VideoStreamer:
    """Stream video feeds to dashboard"""
    
    def __init__(self):
        self.cameras = {}
        self.load_cameras()
    
    def load_cameras(self):
        """Load camera configurations"""
        try:
            import os
            # Get absolute path to config
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            config_path = os.path.join(base_dir, 'config', 'config.simple.yaml')
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            
            for cam in config.get('cameras', []):
                if cam.get('enabled', True):
                    self.cameras[cam['id']] = {
                        'source': cam['source'],
                        'name': cam['name'],
                        'cap': None
                    }
        except Exception as e:
            print(f"Error loading cameras: {e}")
    
    def get_camera(self, camera_id):
        """Get or create camera capture"""
        if camera_id not in self.cameras:
            return None
        
        cam = self.cameras[camera_id]
        
        if cam['cap'] is None or not cam['cap'].isOpened():
            # Convert source to int if it's a numeric string
            source = cam['source']
            try:
                source = int(source)
            except (ValueError, TypeError):
                pass
            cam['cap'] = cv2.VideoCapture(source)
        
        return cam['cap']
    
    def generate_frames(self, camera_id):
        """Generate video frames for streaming"""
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
        
        while True:
            success, frame = cap.read()
            
            if not success:
                # Return error frame
                error_frame = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(error_frame, "No signal", 
                           (200, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                _, buffer = cv2.imencode('.jpg', error_frame)
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
                continue
            
            # Resize for web streaming
            frame = cv2.resize(frame, (640, 480))
            
            # Encode frame
            _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            
            # Yield frame in multipart format
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
    
    def get_camera_list(self):
        """Get list of available cameras"""
        return [
            {
                'id': cam_id,
                'name': cam_info['name'],
                'source': str(cam_info['source'])
            }
            for cam_id, cam_info in self.cameras.items()
        ]


# Global streamer instance
streamer = VideoStreamer()
