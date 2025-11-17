import graphene
from graphene_django import DjangoObjectType
from apps.patients.models import Patient
from apps.recordings.models import AudioRecording
from apps.analysis.models import AnalysisResult

class PatientType(DjangoObjectType):
    class Meta:
        model = Patient
        fields = "__all__"

class AudioRecordingType(DjangoObjectType):
    analysis = graphene.Field(lambda: AnalysisResultType)
    audio_url = graphene.String()
    
    class Meta:
        model = AudioRecording
        fields = "__all__"
    
    def resolve_analysis(self, info):
        return self.analysis_result
    
    def resolve_audio_url(self, info):
        if self.audio_file:
            return info.context.build_absolute_uri(self.audio_file.url)
        return None

class AnalysisResultType(DjangoObjectType):
    class Meta:
        model = AnalysisResult
        fields = "__all__"

class Query(graphene.ObjectType):
    me = graphene.Field(PatientType)
    recordings = graphene.List(
        AudioRecordingType,
        patient_id=graphene.ID(),
        status=graphene.String()
    )
    analysis_results = graphene.List(
        AnalysisResultType,
        recording_id=graphene.ID()
    )
    
    def resolve_me(self, info):
        if info.context.user.is_authenticated:
            try:
                return info.context.user.patient_profile
            except Patient.DoesNotExist:
                return None
        return None
    
    def resolve_recordings(self, info, patient_id=None, status=None):
        if not info.context.user.is_authenticated:
            return []
        
        try:
            if patient_id:
                recordings = AudioRecording.objects.filter(patient_id=patient_id)
            else:
                recordings = AudioRecording.objects.filter(patient=info.context.user.patient_profile)
            
            if status:
                recordings = recordings.filter(status=status)
            
            return recordings
        except Exception:
            return []

    def resolve_analysis_results(self, info, recording_id=None):
        if not info.context.user.is_authenticated:
            return []
        
        try:
            if recording_id:
                return AnalysisResult.objects.filter(recording_id=recording_id)
            else:
                # Get all analysis results for the current patient
                return AnalysisResult.objects.filter(
                    recording__patient=info.context.user.patient_profile
                )
        except Exception:
            return []

schema = graphene.Schema(query=Query)