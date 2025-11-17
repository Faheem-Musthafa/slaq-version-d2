# SLAQ Documentation

## Table of Contents
1. [Running the Program](#running-the-program)
2. [How It Works](#how-it-works)
3. [Technologies Used](#technologies-used)
4. [Models and Storage](#models-and-storage)
5. [Architecture](#architecture)

---

## Running the Program

### Prerequisites
- Python 3.10+
- pip package manager

### Step 1: Install Dependencies
```bash
# Install frontend dependencies
pip install -r requirements-frontend.txt

# Install AI Engine dependencies  
pip install grpcio grpcio-tools
```

### Step 2: Generate gRPC Code
```bash
python scripts/generate_grpc.py
```

### Step 3: Setup Database
```bash
cd frontend
python manage.py migrate --settings=slaq_frontend.settings.development
```

### Step 4: Start the Servers

**Terminal 1 - AI Engine (port 50051)**
```bash
cd ai_engine
python -m app.grpc_server
```

**Terminal 2 - Django Frontend (port 8000)**
```bash
cd frontend
python manage.py runserver --settings=slaq_frontend.settings.development
```

### Step 5: Access the Application
Open browser: http://localhost:8000

**Login:** Enter any username (no password required for MVP)

---

## How It Works

### Workflow Overview

1. **User Authentication**
   - Username-only login (MVP simplified authentication)
   - Auto-registration on first login
   - Session-based authentication

2. **Audio Recording/Upload**
   - **Record Live**: Use browser microphone (Web Audio API)
   - **Upload File**: Upload pre-recorded audio (MP3, WAV, WebM, OGG, M4A)
   - Optional: Provide target transcript for better analysis

3. **Audio Processing**
   - Frontend uploads audio to Django
   - Django saves file to `frontend/media/recordings/`
   - Triggers gRPC call to AI Engine

4. **AI Analysis**
   - AI Engine receives audio file path via gRPC
   - Converts audio to WAV format (if needed)
   - Loads audio using librosa
   - Processes through Wav2Vec2 model
   - Performs stuttering detection analysis

5. **Analysis Steps**
   - **Speech-to-Text**: Converts audio to text using Wav2Vec2
   - **Transcript Comparison**: Compares with target transcript (if provided)
   - **Character Mismatch Detection**: Identifies stuttered/mismatched characters
   - **CTC Loss Calculation**: Measures prediction confidence
   - **Severity Classification**: Categorizes as None/Mild/Moderate/Severe

6. **Results Storage**
   - AI Engine returns results via gRPC
   - Django saves to database (`AnalysisResult` model)
   - Recording status updated to 'completed'

7. **Results Display**
   - User redirected to recording detail page
   - Shows:
     - Severity level with color-coded indicator
     - Mismatch percentage
     - CTC loss score
     - Confidence percentage
     - Detected transcript
     - Mismatched characters
     - Personalized recommendations

---

## Technologies Used

### Backend Technologies

#### Django Framework (4.2.7)
- **Purpose**: Web application framework
- **Location**: `frontend/` directory
- **Features**:
  - User authentication
  - Database ORM
  - Template rendering
  - File upload handling
  - URL routing

#### gRPC (Google Remote Procedure Call)
- **Purpose**: High-performance RPC framework for AI Engine communication
- **Port**: 50051
- **Protocol**: HTTP/2
- **Files**: `shared/protos/stuttering.proto`

#### GraphQL
- **Purpose**: API query language (optional interface)
- **Library**: graphene-django
- **Endpoint**: http://localhost:8000/graphql/

### Frontend Technologies

#### Tailwind CSS
- **Purpose**: Utility-first CSS framework
- **Source**: CDN (via base.html)
- **Features**: Responsive design, modern UI components

#### JavaScript (Vanilla)
- **Web Audio API**: Browser-based audio recording
- **Fetch API**: AJAX requests for file upload
- **Canvas API**: Audio waveform visualization

#### Chart.js
- **Purpose**: Data visualization for dashboard
- **Features**: Line charts, bar charts for analysis trends

### AI/ML Technologies

#### PyTorch
- **Purpose**: Deep learning framework
- **Version**: Latest stable
- **Usage**: Running Wav2Vec2 models

#### Transformers (Hugging Face)
- **Purpose**: Pre-trained model library
- **Models Used**: 3 Wav2Vec2 variants
- **Features**: Automatic model downloading and caching

#### Librosa
- **Purpose**: Audio processing library
- **Features**:
  - Audio loading and conversion
  - WAV format conversion
  - Audio duration calculation
  - Sample rate normalization

### Database

#### SQLite (Development)
- **Location**: `frontend/db.sqlite3`
- **Purpose**: Development database
- **Tables**:
  - Users (authentication)
  - Patients (user profiles)
  - AudioRecordings (uploaded files)
  - AnalysisResults (AI analysis output)

---

## Models and Storage

### AI Models

#### 1. facebook/wav2vec2-base-960h
- **Type**: Base model
- **Training**: 960 hours of LibriSpeech
- **Size**: ~360MB
- **Purpose**: Primary speech recognition
- **Storage**: `~/.cache/huggingface/transformers/`

#### 2. facebook/wav2vec2-large-960h-lv60-self
- **Type**: Large model
- **Training**: 960h LibriSpeech + 60k hours unlabeled
- **Size**: ~1.2GB
- **Purpose**: Enhanced accuracy analysis
- **Storage**: `~/.cache/huggingface/transformers/`

#### 3. jonatasgrosman/wav2vec2-large-xlsr-53-english
- **Type**: Multilingual XLSR model fine-tuned for English
- **Training**: 53 languages, fine-tuned on English
- **Size**: ~1.2GB
- **Purpose**: Cross-lingual comparison
- **Storage**: `~/.cache/huggingface/transformers/`

### Model Management

**Location**: `ai_engine/app/services/model_manager.py`

**Loading Process**:
1. First run: Downloads models from Hugging Face
2. Subsequent runs: Loads from local cache
3. All 3 models loaded at startup for ensemble analysis

### File Storage

#### Audio Files
- **Location**: `frontend/media/recordings/<patient_id>/<year>/<month>/`
- **Formats**: .webm, .mp3, .wav, .ogg, .m4a
- **Max Size**: 50MB per file
- **Naming**: `recording_<random>.extension`

#### Converted WAV Files
- **Location**: Same as original + `_converted.wav` suffix
- **Auto-cleanup**: Deleted after analysis completes
- **Sample Rate**: 16kHz (standardized for models)

#### Database
- **Development**: `frontend/db.sqlite3`
- **Production Ready**: PostgreSQL (configured but not active)

#### Static Files
- **CSS/JS**: Served via CDN (Tailwind, Chart.js, Font Awesome)
- **User Uploads**: `frontend/media/`

---

## Architecture

### System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        USER BROWSER                         │
│  ┌────────────┐  ┌──────────────┐  ┌──────────────────┐     │
│  │  Record    │  │  Upload File │  │  View Results    │     │
│  │  Audio     │  │  (Dropzone)  │  │  (Dashboard)     │     │
│  └─────┬──────┘  └──────┬───────┘  └────────▲─────────┘     │
└────────┼─────────────────┼──────────────────┼──────────────┘
         │                 │                  │
         │ Web Audio API   │ FormData/AJAX    │ HTTP
         │                 │                  │
         ▼                 ▼                  │
┌─────────────────────────────────────────────┼──────────────┐
│               DJANGO FRONTEND (Port 8000)   │              │
│  ┌──────────────────────────────────────────┴───────────┐  │
│  │  Views & Templates                                    │ │
│  │  - Authentication (username-only)                     │ │
│  │  - File Upload Handler                                │ │
│  │  - Dashboard & Charts                                 │ │
│  └──────────────────┬────────────────────────────────────┘ │
│                     │                                      │
│  ┌──────────────────▼────────────────────────────────────┐ │
│  │  Database (SQLite)                                    │ │
│  │  - Users, Patients, Recordings, AnalysisResults       │ │ 
│  └──────────────────┬────────────────────────────────────┘ │
│                     │                                      │
│  ┌──────────────────▼────────────────────────────────────┐ │
│  │  gRPC Client (Singleton)                              │ │
│  │  - Persistent connection to AI Engine                 │ │
│  └──────────────────┬────────────────────────────────────┘ │
└─────────────────────┼──────────────────────────────────────┘
                      │
                      │ gRPC (Port 50051)
                      │ Protocol Buffers
                      │
                      ▼
┌──────────────────────────────────────────────────────────────┐
│            AI ENGINE (gRPC Server)                           │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  gRPC Servicer                                         │  │
│  │  - AnalyzeAudio()                                      │  │
│  │  - GetAnalysisStatus()                                 │  │
│  └──────────────────┬─────────────────────────────────────┘  │
│                     │                                        │
│  ┌──────────────────▼─────────────────────────────────────┐  │
│  │  Audio Processor                                       │  │
│  │  - Format validation                                   │  │
│  │  - WAV conversion (librosa)                            │  │
│  │  - Sample rate normalization (16kHz)                   │  │
│  └──────────────────┬─────────────────────────────────────┘  │
│                     │                                        │
│  ┌──────────────────▼─────────────────────────────────────┐  │
│  │  Model Manager                                         │  │
│  │  - Load 3 Wav2Vec2 models from Hugging Face cache      │  │
│  └──────────────────┬─────────────────────────────────────┘  │
│                     │                                        │
│  ┌──────────────────▼─────────────────────────────────────┐  │
│  │  Stuttering Detector                                   │  │
│  │  1. Speech-to-Text (Wav2Vec2)                          │  │
│  │  2. Transcript comparison                              │  │
│  │  3. Character mismatch detection                       │  │
│  │  4. CTC loss calculation                               │  │
│  │  5. Severity classification                            │  │
│  └──────────────────┬─────────────────────────────────────┘  │
│                     │                                        │
│                     ▼                                        │
│              gRPC Response                                   │
│  ┌─────────────────────────────────────────────────────┐     │
│  │  - actual_transcript                                │     │
│  │  - mismatched_chars                                 │     │
│  │  - mismatch_percentage                              │     │
│  │  - ctc_loss                                         │     │
│  │  - severity (none/mild/moderate/severe)             │     │
│  │  - confidence                                       │     │
│  │  - processing_time                                  │     │
│  └─────────────────────────────────────────────────────┘     │
└──────────────────────────────────────────────────────────────┘
```

### Data Flow

1. **Upload Flow**:
   ```
   Browser → Django Upload View → Save to Media → gRPC Client
   → AI Engine → Process Audio → Return Results → Save to DB
   → Redirect to Results Page
   ```

2. **Analysis Flow**:
   ```
   Audio File → WAV Conversion → Load Audio (librosa)
   → Wav2Vec2 Processing → Generate Transcript
   → Compare with Target → Calculate Metrics
   → Classify Severity → Return to Frontend
   ```

3. **Results Flow**:
   ```
   Database → Django View → Template Rendering
   → Display Metrics/Charts → User Dashboard
   ```

### Communication Protocol

**gRPC Messages** (defined in `shared/protos/stuttering.proto`):

- **AudioAnalysisRequest**:
  - recording_id (string)
  - audio_path (string)
  - target_transcript (string)

- **AudioAnalysisResponse**:
  - recording_id (string)
  - result (AnalysisResult)
  - status (string)
  - processing_time (float)

- **AnalysisResult**:
  - actual_transcript (string)
  - mismatched_chars (repeated string)
  - mismatch_percentage (float)
  - ctc_loss (float)
  - severity (string)
  - confidence (float)

---

## Additional Information

### Performance
- Average analysis time: 2-3 seconds per recording
- Supports concurrent analysis (ThreadPoolExecutor with 10 workers)
- Singleton gRPC client for connection reuse

### Security
- CSRF protection on all forms
- Session-based authentication
- File upload validation (type, size)
- User isolation (can only see own recordings)

### Scalability
- Ready for PostgreSQL migration
- Celery + Redis configuration prepared (not active)
- Nginx configuration available for production
- Docker setup removed (not needed for development)

### Browser Compatibility
- Chrome/Edge: Full support (recommended)
- Firefox: Full support
- Safari: Partial (Web Audio API limitations)

---

## Troubleshooting

**AI Engine not starting:**
- Check Python version (3.10+)
- Verify models downloaded: `~/.cache/huggingface/`
- Check port 50051 not in use

**Upload failing:**
- Check browser console for JavaScript errors
- Verify CSRF token in cookies
- Check file size < 50MB
- Ensure AI Engine is running

**Analysis not showing:**
- Check both servers are running
- Verify gRPC connection in terminal logs
- Check database for AnalysisResult entry

**Models downloading slowly:**
- First run downloads ~2.5GB of models
- Requires stable internet connection
- Subsequent runs use cached models
