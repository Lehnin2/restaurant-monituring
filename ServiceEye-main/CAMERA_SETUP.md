# 📹 Camera Setup Guide

## Where to Configure Cameras

**File:** `config/config.simple.yaml`

## Camera Configuration Examples

### 1. Webcam (USB Camera)
```yaml
cameras:
  - id: "main"
    source: 0              # 0 = first webcam, 1 = second webcam
    name: "Main Dining Area"
    enabled: true
```

### 2. RTSP IP Camera
```yaml
cameras:
  - id: "patio"
    source: "rtsp://admin:password@192.168.1.100:554/stream1"
    name: "Outdoor Patio"
    enabled: true
```

### 3. Multiple RTSP Cameras
```yaml
cameras:
  - id: "main"
    source: "rtsp://admin:pass123@192.168.1.100:554/h264"
    name: "Main Dining Area"
    enabled: true
  
  - id: "bar"
    source: "rtsp://admin:pass123@192.168.1.101:554/h264"
    name: "Bar Area"
    enabled: true
  
  - id: "entrance"
    source: "rtsp://admin:pass123@192.168.1.102:554/h264"
    name: "Entrance"
    enabled: true
```

### 4. Video File (for testing)
```yaml
cameras:
  - id: "test"
    source: "data/videos/restaurant_sample.mp4"
    name: "Test Video"
    enabled: true
```

### 5. HTTP/MJPEG Stream
```yaml
cameras:
  - id: "kitchen"
    source: "http://192.168.1.103:8080/video"
    name: "Kitchen"
    enabled: true
```

## Common RTSP URL Formats

### Generic Format
```
rtsp://username:password@ip_address:port/path
```

### Popular Camera Brands

**Hikvision:**
```
rtsp://admin:password@192.168.1.100:554/Streaming/Channels/101
```

**Dahua:**
```
rtsp://admin:password@192.168.1.100:554/cam/realmonitor?channel=1&subtype=0
```

**Axis:**
```
rtsp://root:password@192.168.1.100/axis-media/media.amp
```

**Foscam:**
```
rtsp://admin:password@192.168.1.100:554/videoMain
```

**Amcrest:**
```
rtsp://admin:password@192.168.1.100:554/cam/realmonitor?channel=1&subtype=0
```

**Reolink:**
```
rtsp://admin:password@192.168.1.100:554/h264Preview_01_main
```

**TP-Link:**
```
rtsp://admin:password@192.168.1.100:554/stream1
```

## How to Find Your Camera's RTSP URL

### Method 1: Check Camera Documentation
- Look in the manual or manufacturer's website
- Search for "RTSP URL" or "streaming URL"

### Method 2: Use Camera's Web Interface
1. Open camera IP in browser: `http://192.168.1.100`
2. Login with admin credentials
3. Go to Network → Streaming settings
4. Look for RTSP URL or Stream URL

### Method 3: Use ONVIF Device Manager
1. Download ONVIF Device Manager (free tool)
2. Scan network for cameras
3. View camera details including RTSP URL

### Method 4: Try Common Ports
- Port 554 (standard RTSP)
- Port 8554 (alternative RTSP)
- Port 80 (HTTP)
- Port 8080 (HTTP alternative)

## Testing Camera Connection

### Test with VLC Media Player
1. Open VLC
2. Media → Open Network Stream
3. Enter RTSP URL
4. Click Play

If it works in VLC, it will work in the system!

### Test with FFmpeg
```bash
ffmpeg -i "rtsp://admin:password@192.168.1.100:554/stream1" -frames:v 1 test.jpg
```

### Test with Python
```python
import cv2

cap = cv2.VideoCapture("rtsp://admin:password@192.168.1.100:554/stream1")
ret, frame = cap.read()

if ret:
    print("✅ Camera connected!")
    cv2.imwrite("test_frame.jpg", frame)
else:
    print("❌ Camera connection failed")

cap.release()
```

## Viewing Video Feeds in Dashboard

### 1. Configure Cameras
Edit `config/config.simple.yaml` with your camera URLs

### 2. Start the System
```bash
# Start API
python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000

# Start Dashboard
cd frontend && npm start
```

### 3. Open Dashboard
Navigate to: **http://localhost:3000**

### 4. View Feeds
- Main video player shows selected camera
- Thumbnail grid shows all cameras
- Click thumbnail to switch cameras
- Live indicator shows active stream

## Troubleshooting

### Camera Not Showing
1. Check camera is powered on
2. Verify network connection
3. Test RTSP URL in VLC
4. Check firewall settings
5. Verify credentials are correct

### Poor Video Quality
```yaml
# Reduce resolution in camera settings
# Or add to config:
cameras:
  - id: "main"
    source: "rtsp://camera/stream2"  # Use substream instead of mainstream
```

### High Latency
```yaml
# Use lower quality stream
# Enable hardware acceleration
# Reduce frame rate in camera settings
```

### Connection Drops
```yaml
# Add reconnection logic (already built-in)
# Check network stability
# Use wired connection instead of WiFi
```

## Security Best Practices

### 1. Change Default Passwords
```yaml
# DON'T use default passwords!
source: "rtsp://admin:admin@camera"  # ❌ BAD

# Use strong passwords
source: "rtsp://admin:Str0ng!Pass@camera"  # ✅ GOOD
```

### 2. Use Separate VLAN
- Put cameras on isolated network
- Prevent access to main network

### 3. Disable UPnP
- Disable UPnP on cameras
- Manually configure port forwarding if needed

### 4. Update Firmware
- Keep camera firmware up to date
- Check manufacturer website regularly

## Advanced Configuration

### Multiple Cameras with Different Settings
```yaml
cameras:
  - id: "main_hd"
    source: "rtsp://admin:pass@192.168.1.100:554/stream1"
    name: "Main Area (HD)"
    enabled: true
    zones:
      tables:
        - id: 1
          bbox: [100, 100, 400, 400]
  
  - id: "patio_sd"
    source: "rtsp://admin:pass@192.168.1.101:554/stream2"
    name: "Patio (SD)"
    enabled: true
    zones:
      tables:
        - id: 5
          bbox: [50, 50, 300, 300]
```

### Disable Camera Temporarily
```yaml
cameras:
  - id: "maintenance"
    source: "rtsp://camera"
    name: "Under Maintenance"
    enabled: false  # Camera won't be processed
```

## Quick Reference

| Camera Type | Source Format | Example |
|-------------|---------------|---------|
| Webcam | Integer | `0`, `1`, `2` |
| RTSP | URL | `rtsp://user:pass@ip:port/path` |
| HTTP | URL | `http://ip:port/video` |
| File | Path | `data/videos/test.mp4` |

## Need Help?

1. Test camera in VLC first
2. Check camera documentation
3. Verify network connectivity
4. Check firewall rules
5. Try different stream paths

**Your cameras are now configured and ready to stream! 🎥**
