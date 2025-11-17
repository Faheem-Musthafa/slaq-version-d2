import torch
import torchaudio
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
import logging

logger = logging.getLogger(__name__)

class ModelManager:
    """Manage loading and accessing AI models for stuttering detection"""
    
    _instance = None
    _models_loaded = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ModelManager, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'models'):
            self.models = {}
            self.processors = {}
    
    @classmethod
    def load_models(cls):
        """Load all required AI models"""
        if cls._models_loaded:
            return
            
        instance = cls()
        logger.info("🔄 Loading AI models...")
        
        try:
            # Load base model for transcription
            instance.models['base'] = Wav2Vec2ForCTC.from_pretrained("facebook/wav2vec2-base-960h")
            instance.processors['base'] = Wav2Vec2Processor.from_pretrained("facebook/wav2vec2-base-960h")
            
            # Load large model for detailed analysis
            instance.models['large'] = Wav2Vec2ForCTC.from_pretrained("facebook/wav2vec2-large-960h-lv60-self")
            instance.processors['large'] = Wav2Vec2Processor.from_pretrained("facebook/wav2vec2-large-960h-lv60-self")
            
            # Load XLSR model for target transcript generation
            instance.models['xlsr'] = Wav2Vec2ForCTC.from_pretrained("jonatasgrosman/wav2vec2-large-xlsr-53-english")
            instance.processors['xlsr'] = Wav2Vec2Processor.from_pretrained("jonatasgrosman/wav2vec2-large-xlsr-53-english")
            
            cls._models_loaded = True
            logger.info("✅ All models loaded successfully")
            
        except Exception as e:
            logger.error(f"❌ Model loading failed: {e}")
            raise
    
    @classmethod
    def models_loaded(cls):
        """Check if models are loaded"""
        return cls._models_loaded
    
    def get_model(self, model_name):
        """Get a specific model by name"""
        return self.models.get(model_name)
    
    def get_processor(self, model_name):
        """Get a specific processor by name"""
        return self.processors.get(model_name)