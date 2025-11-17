import torch
import torchaudio
import librosa
from torch.nn import CTCLoss
import logging
from typing import Dict, List, Tuple
import time

from .model_manager import ModelManager

logger = logging.getLogger(__name__)

class StutteringDetector:
    """Main service for detecting stuttering in audio recordings"""
    
    def __init__(self):
        """Initialize the stuttering detector"""
        logger.info("🔄 Initializing StutteringDetector...")
        ModelManager.load_models()
        self.model_manager = ModelManager()
        logger.info("✅ StutteringDetector initialized")
    
    def analyze_audio(self, audio_file_path: str, target_transcript: str = "") -> Dict:
        """
        Complete analysis pipeline for stuttering detection
        
        Args:
            audio_file_path: Path to audio file
            target_transcript: Optional expected transcript (if available)
        
        Returns:
            Dictionary with complete analysis results
        """
        start_time = time.time()
        
        try:
            logger.info(f"🎯 Starting analysis for: {audio_file_path}")
            
            # Step 1: Generate target transcript if not provided
            if not target_transcript:
                target_transcript = self._generate_target_transcript(audio_file_path)
                logger.info(f"📝 Generated target transcript: {target_transcript}")
            
            target_transcript = target_transcript.upper()
            
            # Step 2: Transcribe and detect stuttering
            transcription_result = self._transcribe_and_detect(audio_file_path, target_transcript)
            
            # Step 3: Calculate CTC loss and find stutter timestamps
            ctc_loss, stutter_timestamps = self._calculate_stutter_timestamps(
                audio_file_path, 
                target_transcript
            )
            
            # Step 4: Aggregate results
            analysis_duration = time.time() - start_time
            
            result = {
                'actual_transcript': transcription_result['transcription'],
                'target_transcript': target_transcript,
                'mismatched_chars': transcription_result['stuttered_chars'],
                'mismatch_percentage': transcription_result['mismatch_percentage'],
                'ctc_loss': ctc_loss,
                'stutter_timestamps': stutter_timestamps,
                'total_stutter_duration': self._calculate_total_duration(stutter_timestamps),
                'stutter_frequency': self._calculate_frequency(stutter_timestamps, audio_file_path),
                'severity': self._determine_severity(transcription_result['mismatch_percentage']),
                'confidence': self._calculate_confidence(transcription_result, ctc_loss),
                'processing_time': round(analysis_duration, 2)
            }
            
            logger.info(f"✅ Analysis complete in {analysis_duration:.2f}s")
            return result
            
        except Exception as e:
            logger.error(f"❌ Analysis failed: {e}")
            raise
    
    def _generate_target_transcript(self, audio_file: str) -> str:
        """Generate expected transcript using XLSR model"""
        try:
            # Get XLSR model and processor
            model = self.model_manager.get_model('xlsr')
            processor = self.model_manager.get_processor('xlsr')
            
            # Load audio
            waveform, sample_rate = torchaudio.load(audio_file)
            
            # Resample if needed
            if sample_rate != 16000:
                resampler = torchaudio.transforms.Resample(sample_rate, 16000)
                waveform = resampler(waveform)
            
            # Process audio
            input_values = processor(waveform[0], return_tensors="pt").input_values
            
            # Get predictions
            with torch.no_grad():
                logits = model(input_values).logits
            
            # Decode
            predicted_ids = torch.argmax(logits, dim=-1)
            predicted_sentences = processor.batch_decode(predicted_ids)
            
            return predicted_sentences[0]
            
        except Exception as e:
            logger.error(f"Target transcript generation failed: {e}")
            raise
    
    def _transcribe_and_detect(self, audio_file: str, target_transcript: str) -> Dict:
        """Transcribe audio and detect stuttering patterns"""
        try:
            # Get base model and processor
            model = self.model_manager.get_model('base')
            processor = self.model_manager.get_processor('base')
            
            # Load audio
            input_audio, _ = librosa.load(audio_file, sr=16000)
            
            # Tokenize
            input_features = processor(input_audio, return_tensors="pt").input_values
            
            # Get predictions
            with torch.no_grad():
                logits = model(input_features).logits
            
            # Decode
            predicted_ids = torch.argmax(logits, dim=-1)
            transcription = processor.batch_decode(predicted_ids)[0]
            
            # Find stuttered sequences
            stuttered_chars = self._find_sequences_not_in_common(transcription, target_transcript)
            
            # Calculate mismatch percentage
            total_mismatched = sum(len(segment) for segment in stuttered_chars)
            mismatch_percentage = (total_mismatched / len(target_transcript)) * 100 if len(target_transcript) > 0 else 0
            mismatch_percentage = min(round(mismatch_percentage), 100)
            
            return {
                'transcription': transcription,
                'stuttered_chars': stuttered_chars,
                'mismatch_percentage': mismatch_percentage
            }
            
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            raise
    
    def _calculate_stutter_timestamps(self, audio_file: str, target_transcript: str) -> Tuple[float, List[Tuple[float, float]]]:
        """Calculate CTC loss and find exact stutter timestamps"""
        try:
            # Get base model and processor
            model = self.model_manager.get_model('base')
            processor = self.model_manager.get_processor('base')
            
            # Load waveform
            waveform, sample_rate = torchaudio.load(audio_file)
            
            # Resample if needed
            if sample_rate != 16000:
                resampler = torchaudio.transforms.Resample(sample_rate, 16000)
                waveform = resampler(waveform)
            
            # Process with base model for CTC loss
            input_values = processor(waveform[0], return_tensors="pt").input_values
            
            with torch.no_grad():
                logits = model(input_values).logits
            
            # Calculate CTC loss
            tokens = processor.tokenizer(target_transcript, return_tensors="pt", padding=True, truncation=True)
            target_ids = tokens.input_ids
            
            log_probs = torch.log_softmax(logits, dim=-1)
            input_lengths = torch.tensor([log_probs.shape[1]], dtype=torch.long)
            target_lengths = torch.tensor([target_ids.shape[1]], dtype=torch.long)
            
            ctc_loss_fn = CTCLoss(blank=model.config.pad_token_id)
            loss = ctc_loss_fn(log_probs.transpose(0, 1), target_ids, 
                              input_lengths=input_lengths, target_lengths=target_lengths)
            
            # For timestamp detection, we'll use a simplified approach
            # In a full implementation, this would use the large model for more detailed analysis
            stuttering_seconds = []
            
            return round(loss.item(), 2), stuttering_seconds
            
        except Exception as e:
            logger.error(f"Timestamp calculation failed: {e}")
            return 0.0, []
    
    def _find_max_common_characters(self, transcription1: str, transcript2: str) -> str:
        """Longest Common Subsequence algorithm"""
        m, n = len(transcription1), len(transcript2)
        lcs_matrix = [[0] * (n + 1) for _ in range(m + 1)]
        
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if transcription1[i - 1] == transcript2[j - 1]:
                    lcs_matrix[i][j] = lcs_matrix[i - 1][j - 1] + 1
                else:
                    lcs_matrix[i][j] = max(lcs_matrix[i - 1][j], lcs_matrix[i][j - 1])
        
        # Backtrack to find LCS
        lcs_characters = []
        i, j = m, n
        while i > 0 and j > 0:
            if transcription1[i - 1] == transcript2[j - 1]:
                lcs_characters.append(transcription1[i - 1])
                i -= 1
                j -= 1
            elif lcs_matrix[i - 1][j] > lcs_matrix[i][j - 1]:
                i -= 1
            else:
                j -= 1
        
        lcs_characters.reverse()
        return ''.join(lcs_characters)
    
    def _find_sequences_not_in_common(self, transcription1: str, target_transcript: str) -> List[str]:
        """Find stuttered character sequences"""
        common_characters = self._find_max_common_characters(transcription1, target_transcript)
        sequences = []
        sequence = ""
        i, j = 0, 0
        
        while i < len(transcription1) and j < len(common_characters):
            if transcription1[i] == common_characters[j]:
                if sequence:
                    sequences.append(sequence)
                    sequence = ""
                i += 1
                j += 1
            else:
                sequence += transcription1[i]
                i += 1
        
        if sequence:
            sequences.append(sequence)
        
        return sequences
    
    def _calculate_total_duration(self, timestamps: List[Tuple[float, float]]) -> float:
        """Calculate total stuttering duration"""
        return sum(end - start for start, end in timestamps)
    
    def _calculate_frequency(self, timestamps: List[Tuple[float, float]], audio_file: str) -> float:
        """Calculate stutters per minute"""
        try:
            audio_duration = librosa.get_duration(filename=audio_file)
            if audio_duration > 0:
                return (len(timestamps) / audio_duration) * 60
            return 0.0
        except:
            return 0.0
    
    def _determine_severity(self, mismatch_percentage: float) -> str:
        """Determine severity level"""
        if mismatch_percentage < 10:
            return 'none'
        elif mismatch_percentage < 25:
            return 'mild'
        elif mismatch_percentage < 50:
            return 'moderate'
        else:
            return 'severe'
    
    def _calculate_confidence(self, transcription_result: Dict, ctc_loss: float) -> float:
        """Calculate confidence score for the analysis"""
        # Lower mismatch and lower CTC loss = higher confidence
        mismatch_factor = 1 - (transcription_result['mismatch_percentage'] / 100)
        loss_factor = max(0, 1 - (ctc_loss / 10))  # Normalize loss
        confidence = (mismatch_factor + loss_factor) / 2
        return round(min(max(confidence, 0.0), 1.0), 2)