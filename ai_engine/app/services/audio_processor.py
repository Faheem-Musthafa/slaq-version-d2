import os
import soundfile as sf
import librosa
import torchaudio
import logging

logger = logging.getLogger(__name__)

class AudioProcessor:
    """Handle audio file processing and conversion"""
    
    @staticmethod
    def convert_audio_to_wav(input_path: str) -> str:
        """
        Convert audio file to WAV format if needed.
        
        Args:
            input_path: Path to input audio file
            
        Returns:
            Path to WAV file (either converted or original if already WAV)
        """
        # Check if already WAV
        if input_path.lower().endswith('.wav'):
            return input_path
        
        try:
            # Generate output path
            base_path = os.path.splitext(input_path)[0]
            output_path = f"{base_path}_converted.wav"
            
            # Check if converted file already exists
            if os.path.exists(output_path):
                logger.info(f"📁 Using existing converted file: {output_path}")
                return output_path
            
            logger.info(f"🔄 Converting {input_path} to WAV format...")
            
            # Load audio with librosa (handles many formats via soundfile/audioread)
            try:
                # Try loading directly with librosa
                audio_data, sample_rate = librosa.load(input_path, sr=None)
                
                # Save as WAV
                sf.write(output_path, audio_data, sample_rate)
                
                logger.info(f"✅ Converted to: {output_path}")
                return output_path
                
            except Exception as e:
                logger.error(f"❌ Librosa conversion failed: {e}")
                
                # Fallback: Try using soundfile directly
                try:
                    audio_data, sample_rate = sf.read(input_path)
                    sf.write(output_path, audio_data, sample_rate)
                    logger.info(f"✅ Converted using soundfile: {output_path}")
                    return output_path
                except Exception as e2:
                    logger.error(f"❌ Soundfile conversion also failed: {e2}")
                    raise RuntimeError(
                        f"Could not convert audio file. Supported formats: WAV, MP3, FLAC, OGG. "
                        f"WebM requires FFmpeg. Error: {e}"
                    )
        
        except Exception as e:
            logger.error(f"❌ Audio conversion failed: {e}")
            raise
    
    @staticmethod
    def cleanup_converted_file(file_path: str):
        """
        Remove temporary converted audio file.
        
        Args:
            file_path: Path to file to delete
        """
        if file_path and file_path.endswith('_converted.wav') and os.path.exists(file_path):
            try:
                os.remove(file_path)
                logger.info(f"🗑️ Cleaned up converted file: {file_path}")
            except Exception as e:
                logger.warning(f"⚠️ Could not delete converted file {file_path}: {e}")
    
    @staticmethod
    def get_audio_duration(file_path: str) -> float:
        """
        Get the duration of an audio file in seconds.
        
        Args:
            file_path: Path to audio file
            
        Returns:
            Duration in seconds
        """
        try:
            duration = librosa.get_duration(filename=file_path)
            return round(duration, 2)
        except Exception as e:
            logger.error(f"❌ Could not get audio duration: {e}")
            raise
    
    @staticmethod
    def validate_audio_file(file_path: str, max_size_bytes: int = 10 * 1024 * 1024) -> bool:
        """
        Validate audio file (size, format).
        
        Args:
            file_path: Path to audio file
            max_size_bytes: Maximum file size in bytes (default 10MB)
            
        Returns:
            True if valid, False otherwise
        """
        try:
            # Check file size
            if os.path.getsize(file_path) > max_size_bytes:
                logger.warning(f"❌ File too large: {file_path}")
                return False
            
            # Check file extension
            allowed_extensions = ['.wav', '.mp3', '.webm', '.ogg', '.flac']
            _, ext = os.path.splitext(file_path.lower())
            if ext not in allowed_extensions:
                logger.warning(f"❌ Invalid file format: {file_path}")
                return False
            
            # Try to load file to check if it's valid
            librosa.load(file_path, duration=1)  # Load just 1 second to test
            
            return True
        except Exception as e:
            logger.error(f"❌ Audio file validation failed: {e}")
            return False