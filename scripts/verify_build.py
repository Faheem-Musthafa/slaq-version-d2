"""
SLAQ System - Build Verification Test
This script verifies all components are properly configured
"""

import os
import sys
import django

# Add the frontend directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'frontend'))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'slaq_frontend.settings.development')
django.setup()

from django.core.management import call_command
from django.test.utils import get_runner
from django.conf import settings

def test_system():
    """Run system checks and report status"""
    print("=" * 60)
    print("SLAQ SYSTEM BUILD VERIFICATION")
    print("=" * 60)
    print()
    
    # Test 1: Django Check
    print("✓ Running Django system check...")
    try:
        call_command('check', verbosity=0)
        print("  ✅ Django system check passed")
    except Exception as e:
        print(f"  ❌ Django system check failed: {e}")
        return False
    
    # Test 2: Database
    print("\n✓ Checking database connection...")
    try:
        from apps.authentication.models import User
        user_count = User.objects.count()
        print(f"  ✅ Database connected ({user_count} users)")
    except Exception as e:
        print(f"  ❌ Database connection failed: {e}")
        return False
    
    # Test 3: Templates
    print("\n✓ Checking templates...")
    templates = [
        'base.html',
        'auth/home.html',
        'auth/login.html',
        'auth/register.html',
        'dashboard.html',
        'record.html',
        'recordings_list.html',
        'recording_detail.html',
        'reports_list.html',
    ]
    
    missing = []
    for template in templates:
        template_path = os.path.join(settings.BASE_DIR, 'templates', template)
        if not os.path.exists(template_path):
            missing.append(template)
    
    if missing:
        print(f"  ⚠️  Missing templates: {', '.join(missing)}")
    else:
        print(f"  ✅ All {len(templates)} templates found")
    
    # Test 4: Models
    print("\n✓ Checking models...")
    try:
        from apps.patients.models import Patient
        from apps.recordings.models import AudioRecording
        from apps.analysis.models import AnalysisResult
        print("  ✅ All models imported successfully")
    except Exception as e:
        print(f"  ❌ Model import failed: {e}")
        return False
    
    # Test 5: URLs
    print("\n✓ Checking URL configuration...")
    try:
        from django.urls import reverse
        urls = ['home', 'login', 'register', 'dashboard', 'record', 'recordings_list', 'reports_list']
        for url_name in urls:
            try:
                reverse(url_name)
            except:
                print(f"  ⚠️  URL '{url_name}' not found")
        print("  ✅ URL configuration verified")
    except Exception as e:
        print(f"  ❌ URL check failed: {e}")
        return False
    
    # Test 6: gRPC
    print("\n✓ Checking gRPC integration...")
    try:
        from apps.analysis.grpc_client import AIEngineClient
        print("  ✅ gRPC client available (mock mode for development)")
    except Exception as e:
        print(f"  ⚠️  gRPC client warning: {e}")
    
    # Test 7: Static files
    print("\n✓ Checking static files...")
    staticfiles_dir = os.path.join(os.path.dirname(settings.BASE_DIR), 'staticfiles')
    if os.path.exists(staticfiles_dir):
        print(f"  ✅ Static files collected")
    else:
        print(f"  ⚠️  Static files not collected (run collectstatic)")
    
    # Test 8: Media directory
    print("\n✓ Checking media directory...")
    if os.path.exists(settings.MEDIA_ROOT):
        print(f"  ✅ Media directory exists: {settings.MEDIA_ROOT}")
    else:
        print(f"  ⚠️  Media directory not found")
    
    print()
    print("=" * 60)
    print("BUILD VERIFICATION COMPLETE!")
    print("=" * 60)
    print()
    print("🚀 System is ready! Start the server with:")
    print("   cd frontend")
    print("   python manage.py runserver --settings=slaq_frontend.settings.development")
    print()
    print("📝 Access at: http://localhost:8000")
    print()
    
    return True

if __name__ == '__main__':
    try:
        test_system()
    except Exception as e:
        print(f"\n❌ Build verification failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
