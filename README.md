# Computer Vision Projects

This workspace contains multiple computer vision projects focused on restaurant monitoring and analysis using artificial intelligence.

## 📊 Projects Overview

### 1. **ServiceEye** - Smart Restaurant Monitoring System
A production-ready computer vision system for real-time restaurant table monitoring.

**Features:**
- Real-time table occupancy detection and tracking
- Customer dwell time monitoring
- Wait time tracking with auto-detection
- Zone-based occupancy tracking (avoiding complex person tracking)
- RESTful API with WebSocket support
- Interactive dashboard with analytics
- PostgreSQL database integration
- Docker deployment support

**Key Advantages:**
- 90%+ accuracy with zone-based detection
- 60+ FPS performance (3x faster than tracking-based approaches)
- Simple, reliable architecture with fewer failure points
- No staff filtering or post-processing needed

**Tech Stack:**
- **Backend:** Python, FastAPI, SQLAlchemy, PostgreSQL
- **Frontend:** React.js, CSS
- **ML/CV:** YOLOv8, OpenCV, Ultralytics
- **Deployment:** Docker, Docker Compose
- **API:** RESTful + WebSocket

**Directory Structure:**
```
ServiceEye-main/
├── src/                    # Backend Python code
│   ├── main.py            # Main detection system
│   ├── api/               # FastAPI endpoints
│   ├── database/          # PostgreSQL models & managers
│   ├── detection/         # Detection logic
│   └── analytics/         # Analytics processing
├── frontend/              # React.js application
│   ├── src/
│   │   ├── components/    # Reusable React components
│   │   ├── pages/         # Page components
│   │   └── App.js         # Main app
│   └── public/            # Static assets
├── config/                # Configuration files
├── scripts/               # Utility scripts
├── docs/                  # Documentation
├── docker-compose.yml     # Production setup
└── Dockerfile            # Container definitions
```

---

### 2. **SOUSA** - Restaurant Analysis & Table Assignment
A research/development project for analyzing restaurant table assignments and customer tracking using computer vision.

**Features:**
- Table and chair detection
- Customer tracking across tables
- Service status monitoring
- Table capacity analysis
- Historical data tracking

**Tech Stack:**
- Python
- YOLOv8
- OpenCV
- Tkinter GUI
- Jupyter Notebooks

**Directory Structure:**
```
SOUSA/
├── app.py                 # Main application
├── hackathon.ipynb       # Jupyter notebook experiments
├── tables.json           # Table configuration
├── yolov8*.pt           # YOLO model weights
└── restaurant-env/       # Python virtual environment
```

---

## 🚀 Quick Start

### ServiceEye Setup

#### Prerequisites
- Python 3.8+
- Docker & Docker Compose (for database)
- Node.js & npm (for frontend)

#### 1. Install Backend Dependencies
```bash
cd ServiceEye-main
pip install -r requirements.txt
```

#### 2. Start Database
```bash
# Using Docker
docker run -d --name smart_service_postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=smart_service_db \
  -p 5432:5432 postgres:15-alpine

# Or use Docker Compose
docker-compose up -d
```

#### 3. Setup Database
```bash
python scripts/setup_db.py
```

#### 4. Configure Table Zones
Edit `config/config.simple.yaml` or use the interactive tool:
```bash
python scripts/define_table_zones.py 0
```

#### 5. Start the System
```bash
# All-in-one startup
./start_system.sh

# OR run manually in separate terminals:

# Terminal 1: Backend API
cd src && python -m uvicorn api.main:app --reload

# Terminal 2: Frontend
cd frontend && npm install && npm start

# Terminal 3: Detection System
python src/main.py
```

#### 6. Access Dashboard
Open your browser: **http://localhost:3000**

---

### SOUSA Setup

```bash
cd SOUSA

# Activate virtual environment
source restaurant-env/Scripts/activate  # On Windows
# or
./restaurant-env/Scripts/activate.ps1  # PowerShell

# Install dependencies (if not already in venv)
pip install -r requirements.txt

# Run the application
python app.py

# Or use Jupyter for analysis
jupyter notebook hackathon.ipynb
```

---

## 📋 Dependencies

### ServiceEye Backend
```
opencv-python==4.8.1.78
ultralytics==8.1.0
numpy==1.24.3
pyyaml==6.0.1
fastapi==0.104.1
uvicorn==0.24.0
sqlalchemy==2.0.23
psycopg2-binary==2.9.9
websockets==12.0
```

### SOUSA
- See `SOUSA/requirements.txt` or check the virtual environment

---

## 🐳 Docker Deployment

### Build & Run with Docker Compose
```bash
cd ServiceEye-main

# Development environment
docker-compose -f docker-compose.dev.yml up

# Production environment
docker-compose up -d
```

### Custom Local Backend
```bash
docker-compose -f docker-compose.local-backend.yml up
```

---

## 📚 Documentation

- [ServiceEye CAMERA_SETUP.md](ServiceEye-main/CAMERA_SETUP.md) - Camera configuration guide
- [ServiceEye DOCKER_DEPLOYMENT.md](ServiceEye-main/docs/DOCKER_DEPLOYMENT.md) - Docker deployment details
- [SYSTEM_STATUS.md](ServiceEye-main/SYSTEM_STATUS.md) - System status and troubleshooting
- [FIXES_APPLIED.md](ServiceEye-main/FIXES_APPLIED.md) - Recent fixes and updates

---

## 🔧 Configuration

### ServiceEye Configuration
Edit `ServiceEye-main/config/config.simple.yaml`:
```yaml
zones:
  tables:
    - id: 1
      bbox: [x1, y1, x2, y2]  # Pixel coordinates
      capacity: 4
      zone: "main"
```

### Environment Variables
Create `.env` file in `ServiceEye-main/`:
```
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/smart_service_db
CAMERA_URL=rtsp://your-camera-url
DEBUG=False
```

---

## 📊 API Endpoints

### ServiceEye REST API
- `GET /api/cameras` - List all cameras
- `GET /api/tables` - Get table status
- `GET /api/analytics` - Get analytics data
- `POST /api/zones` - Create/update zones
- `WebSocket /ws/stream` - Real-time updates

---

## 🛠️ Development

### Running Tests
```bash
cd ServiceEye-main
python scripts/test_system.py
```

### Database Utilities
```bash
# Reset database
python scripts/reset_database.py

# Test system
python scripts/test_system.py
```

### Jupyter Notebooks
SOUSA project includes experimental notebooks:
- `hackathon.ipynb` - Research and experimentation
- `Untitled.ipynb` - Additional analysis

---

## 📝 Common Issues & Solutions

### Port Already in Use
```bash
# Find & kill process on port 5432 (PostgreSQL)
lsof -i :5432
kill -9 <PID>
```

### Virtual Environment Issues
```bash
# Recreate venv
rm -rf venv
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### GPU Support
If using GPU acceleration, install CUDA versions of dependencies:
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

---

## 🚀 Performance Tips

- Use zone-based detection for better performance
- Adjust YOLOv8 model size (nano, small, medium) based on hardware
- Enable GPU acceleration for real-time processing
- Use Docker for consistent environments

---

## 📄 License

This project is proprietary. Do not distribute without permission.

---

## 👥 Contributors

See git history for contributor information.

---

## 📞 Support

For issues and questions:
1. Check existing documentation in `/docs` folders
2. Review FIXES_APPLIED.md for known issues
3. Check SYSTEM_STATUS.md for troubleshooting

