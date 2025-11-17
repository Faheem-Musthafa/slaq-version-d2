from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from apps.authentication.models import User
from apps.patients.models import Patient
from datetime import date


def login_view(request):
    """Simple login view - username only (no password for MVP)"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        
        if username:
            try:
                user = User.objects.get(username=username)
                # Auto-login without password (MVP simplification)
                login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                messages.success(request, f'Welcome back, {user.first_name or username}!')
                return redirect('dashboard')
            except User.DoesNotExist:
                messages.error(request, 'User not found. Please register first.')
        else:
            messages.error(request, 'Please enter a username.')
    
    return render(request, 'auth/login.html')


def register_view(request):
    """Simple registration view - username only (no password for MVP)"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        email = request.POST.get('email', '')
        
        if username:
            # Check if username already exists
            if User.objects.filter(username=username).exists():
                messages.error(request, 'Username already exists. Please choose another.')
            else:
                # Create user
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    first_name=first_name,
                    last_name=last_name
                )
                
                # Create patient profile
                Patient.objects.create(
                    user=user,
                    date_of_birth=date(1990, 1, 1)  # Default DOB
                )
                
                # Auto-login
                login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                messages.success(request, f'Welcome to SLAQ, {first_name or username}!')
                return redirect('dashboard')
        else:
            messages.error(request, 'Please enter a username.')
    
    return render(request, 'auth/register.html')


def logout_view(request):
    """Logout view"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')


def home(request):
    """Landing page"""
    if request.user.is_authenticated:
        return redirect('/dashboard/')
    return render(request, 'auth/home.html')
