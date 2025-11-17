# SLAQ - Stuttering Language Analysis and Quantification

## Quick Start Guide

### Prerequisites
- Python 3.10+
- pip

### Installation

1. **Install Dependencies**
```bash
# Install frontend dependencies
pip install -r requirements-frontend.txt

# Install AI Engine dependencies
pip install grpcio grpcio-tools
```

2. **Generate gRPC Code**
```bash
python scripts/generate_grpc.py
```

3. **Setup Database**
```bash
cd frontend
python manage.py migrate --settings=slaq_frontend.settings.development
```

### Running the Application

**Terminal 1 - Start AI Engine (gRPC Server)**
```bash
cd ai_engine
python -m app.grpc_server
```

**Terminal 2 - Start Django Frontend**
```bash
cd frontend
python manage.py runserver --settings=slaq_frontend.settings.development
```

### Access the Application

- **Frontend**: http://localhost:8000
- **AI Engine**: localhost:50051 (gRPC)

### Default Login
- Username: Any username (auto-registers on first login)
- Password: Not required for MVP

---

**Note**: Both servers must be running for full functionality. The AI Engine processes audio analysis, while the Django frontend provides the web interface.
