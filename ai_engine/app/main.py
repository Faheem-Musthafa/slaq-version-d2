from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
import grpc
import asyncio
import uvicorn
import logging
from typing import Optional
import json

from .services.model_manager import ModelManager
from .services.stuttering_detector import StutteringDetector
from .services.audio_processor import AudioProcessor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="SLAQ AI Engine", version="1.0.0")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://frontend:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global services
stuttering_detector: Optional[StutteringDetector] = None
audio_processor: Optional[AudioProcessor] = None

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global stuttering_detector, audio_processor
    
    logger.info("🚀 Starting AI Engine services...")
    
    # Load AI models
    try:
        ModelManager.load_models()
        logger.info("✅ AI models loaded")
    except Exception as e:
        logger.error(f"❌ Failed to load AI models: {e}")
        raise
    
    # Initialize services
    stuttering_detector = StutteringDetector()
    audio_processor = AudioProcessor()
    
    logger.info("✅ AI Engine services initialized")

@app.post("/api/analyze/")
async def analyze_audio(
    file: UploadFile = File(...),
    target_transcript: Optional[str] = None
):
    """REST endpoint for direct audio analysis"""
    global stuttering_detector, audio_processor
    
    if not stuttering_detector or not audio_processor:
        return {"error": "Services not initialized"}
    
    try:
        # Save uploaded file temporarily
        temp_file_path = f"/tmp/{file.filename}"
        with open(temp_file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Validate audio file
        if not audio_processor.validate_audio_file(temp_file_path):
            return {"error": "Invalid audio file"}
        
        # Convert to WAV if needed
        wav_file_path = audio_processor.convert_audio_to_wav(temp_file_path)
        
        # Get audio duration
        duration = audio_processor.get_audio_duration(wav_file_path)
        
        # Perform stuttering analysis
        analysis_result = stuttering_detector.analyze_audio(
            wav_file_path, 
            target_transcript or ""
        )
        
        # Add duration to result
        analysis_result['duration'] = duration
        
        # Cleanup converted file if it was created
        if wav_file_path != temp_file_path:
            audio_processor.cleanup_converted_file(wav_file_path)
        
        # Cleanup temp file
        import os
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        
        return {
            "status": "success",
            "result": analysis_result
        }
        
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        return {"error": str(e)}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    models_loaded = ModelManager.models_loaded()
    return {
        "status": "healthy" if models_loaded else "degraded",
        "service": "ai_engine",
        "models_loaded": models_loaded
    }

@app.get("/models/status")
async def models_status():
    """Check model loading status"""
    return {
        "models_loaded": ModelManager.models_loaded(),
        "status": "ready" if ModelManager.models_loaded() else "loading"
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)