#!/usr/bin/env python
"""
Script to generate gRPC code from .proto files
"""
import os
import subprocess
from pathlib import Path

def generate_grpc_code():
    # Get the project root directory
    project_root = Path(__file__).parent.parent
    
    # Define paths
    proto_path = project_root / "shared" / "protos"
    ai_engine_path = project_root / "ai_engine" / "app" / "protos"
    frontend_path = project_root / "frontend" / "protos"
    
    # Create directories if they don't exist
    ai_engine_path.mkdir(parents=True, exist_ok=True)
    frontend_path.mkdir(parents=True, exist_ok=True)
    
    # Generate gRPC code for AI engine
    print("Generating gRPC code for AI Engine...")
    try:
        subprocess.run([
            "python", "-m", "grpc_tools.protoc",
            f"--proto_path={proto_path}",
            f"--python_out={ai_engine_path}",
            f"--grpc_python_out={ai_engine_path}",
            f"{proto_path}/stuttering.proto"
        ], check=True)
        print("✅ AI Engine gRPC code generated successfully")
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to generate AI Engine gRPC code: {e}")
        return False
    
    # Generate gRPC code for Frontend
    print("Generating gRPC code for Frontend...")
    try:
        subprocess.run([
            "python", "-m", "grpc_tools.protoc",
            f"--proto_path={proto_path}",
            f"--python_out={frontend_path}",
            f"--grpc_python_out={frontend_path}",
            f"{proto_path}/stuttering.proto"
        ], check=True)
        print("✅ Frontend gRPC code generated successfully")
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to generate Frontend gRPC code: {e}")
        return False
    
    # Fix import paths in generated files
    print("Fixing import paths...")
    fix_import_paths(ai_engine_path)
    fix_import_paths(frontend_path)
    
    print("✅ gRPC code generation completed!")
    return True

def fix_import_paths(generated_path):
    """Fix import paths in generated Python files"""
    for file_path in generated_path.glob("*.py"):
        with open(file_path, 'r') as f:
            content = f.read()
        
        # Fix relative imports
        content = content.replace("import stuttering_pb2 as stuttering__pb2", 
                                "from . import stuttering_pb2 as stuttering__pb2")
        
        with open(file_path, 'w') as f:
            f.write(content)

if __name__ == "__main__":
    success = generate_grpc_code()
    if not success:
        exit(1)