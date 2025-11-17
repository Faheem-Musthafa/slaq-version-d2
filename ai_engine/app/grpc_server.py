import grpc
from concurrent import futures
import asyncio
import logging

from .services.model_manager import ModelManager
from .services.stuttering_detector import StutteringDetector
from .services.audio_processor import AudioProcessor

# Import generated gRPC code (will be generated from proto)
try:
    from .protos import stuttering_pb2
    from .protos import stuttering_pb2_grpc
except ImportError:
    # Mock for development
    class MockStutteringServicer:
        pass
    stuttering_pb2_grpc = type('stuttering_pb2_grpc', (), {
        'StutteringAnalysisServicer': MockStutteringServicer,
        'add_StutteringAnalysisServicer_to_server': lambda x, y: None
    })
    stuttering_pb2 = type('stuttering_pb2', (), {
        'AudioAnalysisRequest': type('AudioAnalysisRequest', (), {}),
        'AudioAnalysisResponse': type('AudioAnalysisResponse', (), {
            'AnalysisResult': type('AnalysisResult', (), {})
        }),
        'AnalysisStatusRequest': type('AnalysisStatusRequest', (), {}),
        'AnalysisStatusResponse': type('AnalysisStatusResponse', (), {}),
    })

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class StutteringAnalysisServicer(stuttering_pb2_grpc.StutteringAnalysisServicer):
    def __init__(self):
        """Initialize the gRPC servicer with required services"""
        logger.info("🔄 Initializing StutteringAnalysisServicer...")
        ModelManager.load_models()
        self.stuttering_detector = StutteringDetector()
        self.audio_processor = AudioProcessor()
        logger.info("✅ StutteringAnalysisServicer initialized")
    
    def AnalyzeAudio(self, request, context):
        """Perform stuttering analysis on audio file"""
        try:
            logger.info(f"🎯 Analyzing audio for recording: {request.recording_id}")
            
            # Validate audio file
            if not self.audio_processor.validate_audio_file(request.audio_path):
                context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
                context.set_details('Invalid audio file')
                return stuttering_pb2.AudioAnalysisResponse()
            
            # Convert to WAV if needed
            wav_file_path = self.audio_processor.convert_audio_to_wav(request.audio_path)
            
            # Perform stuttering analysis
            analysis_result = self.stuttering_detector.analyze_audio(
                wav_file_path, 
                request.target_transcript
            )
            
            # Cleanup converted file if it was created
            if wav_file_path != request.audio_path:
                self.audio_processor.cleanup_converted_file(wav_file_path)
            
            # Create gRPC response
            result = stuttering_pb2.AnalysisResult(
                actual_transcript=analysis_result['actual_transcript'],
                mismatched_chars=analysis_result['mismatched_chars'],
                mismatch_percentage=analysis_result['mismatch_percentage'],
                ctc_loss=analysis_result['ctc_loss'],
                severity=analysis_result['severity'],
                confidence=analysis_result['confidence']
            )
            
            response = stuttering_pb2.AudioAnalysisResponse(
                recording_id=request.recording_id,
                result=result,
                status="completed",
                processing_time=analysis_result['processing_time']
            )
            
            logger.info(f"✅ Analysis completed for recording: {request.recording_id}")
            return response
            
        except Exception as e:
            logger.error(f"❌ Analysis failed for recording {request.recording_id}: {e}")
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(f'Analysis failed: {str(e)}')
            return stuttering_pb2.AudioAnalysisResponse()
    
    def StreamAnalysis(self, request_iterator, context):
        """Stream audio analysis (not fully implemented)"""
        # Implement streaming analysis logic here
        for chunk in request_iterator:
            # Process each audio chunk
            update = stuttering_pb2.AnalysisUpdate(
                recording_id="stream_recording_123",
                progress=0.5,
                status="processing"
            )
            yield update
    
    def GetAnalysisStatus(self, request, context):
        """Get analysis status"""
        # Implement status check logic here
        response = stuttering_pb2.AnalysisStatusResponse(
            recording_id=request.recording_id,
            status="completed",
            progress=1.0
        )
        
        return response

def serve_grpc():
    """Start the gRPC server"""
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    stuttering_pb2_grpc.add_StutteringAnalysisServicer_to_server(
        StutteringAnalysisServicer(), server
    )
    server.add_insecure_port('[::]:50051')
    server.start()
    logger.info("🚀 gRPC server started on port 50051")
    server.wait_for_termination()

if __name__ == '__main__':
    serve_grpc()