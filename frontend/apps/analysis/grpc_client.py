import grpc
import logging
import threading

# Import generated gRPC code
try:
    from protos import stuttering_pb2, stuttering_pb2_grpc
except ImportError as e:
    raise ImportError(
        "gRPC modules not found. Please run: python scripts/generate_grpc.py\n"
        f"Original error: {e}"
    )

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AIEngineClient:
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls, host='localhost', port=50051):
        """Singleton pattern to reuse gRPC connection"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(AIEngineClient, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, host='localhost', port=50051):
        """Initialize gRPC client for AI engine (singleton)"""
        if self._initialized:
            return
            
        self.host = host
        self.port = port
        self.channel = None
        self.stub = None
        self._connect()
        self._initialized = True
    
    def _connect(self):
        """Establish connection to gRPC server"""
        try:
            self.channel = grpc.insecure_channel(f'{self.host}:{self.port}')
            self.stub = stuttering_pb2_grpc.StutteringAnalysisStub(self.channel)
            logger.info(f"✅ Connected to AI Engine at {self.host}:{self.port}")
        except Exception as e:
            logger.error(f"❌ Failed to connect to AI Engine at {self.host}:{self.port}: {e}")
            raise
    
    def analyze_audio(self, recording_id, audio_path, target_transcript=""):
        """Send audio analysis request to AI engine"""
        if self.stub is None:
            raise Exception("gRPC client not initialized. Make sure AI Engine is running at {}:{}".format(self.host, self.port))
        
        try:
            request = stuttering_pb2.AudioAnalysisRequest(
                recording_id=recording_id,
                audio_path=audio_path,
                target_transcript=target_transcript
            )
            response = self.stub.AnalyzeAudio(request)
            logger.info(f"✅ Analysis completed for recording: {recording_id}")
            return response
        except Exception as e:
            logger.error(f"❌ Analysis request failed for recording {recording_id}: {e}")
            raise
    
    def get_analysis_status(self, recording_id):
        """Get analysis status from AI engine"""
        if self.stub is None:
            raise Exception("gRPC client not initialized. Make sure AI Engine is running at {}:{}".format(self.host, self.port))
        
        try:
            request = stuttering_pb2.AnalysisStatusRequest(
                recording_id=recording_id
            )
            response = self.stub.GetAnalysisStatus(request)
            return response
        except Exception as e:
            logger.error(f"❌ Status request failed for recording {recording_id}: {e}")
            raise
    
    def close(self):
        """Close gRPC connection"""
        if self.channel:
            self.channel.close()
            logger.info("🔒 gRPC connection closed")