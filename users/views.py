
from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required

from .models import Profile


# 1. USER REGISTRATION

def register(request):

    if request.user.is_authenticated:
        return redirect('home')

    if request.method == "POST":

        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not username or not email or not password or not confirm_password:
            messages.error(request, "All fields are required!")
            return redirect('register')

        if len(username) < 3:
            messages.error(request, "Username must contain at least 3 characters!")
            return redirect('register')

        if User.objects.filter(username__iexact=username).exists():
            messages.error(request, "Username already exists!")
            return redirect('register')

        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, "Email already registered!")
            return redirect('register')

        if len(password) < 8:
            messages.error(request, "Password must contain at least 8 characters!")
            return redirect('register')

        if password != confirm_password:
            messages.error(request, "Passwords do not match!")
            return redirect('register')

        User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        messages.success(request, "Registration successful! Please login.")
        return redirect('login')

    return render(request, 'register.html')


# 2. USER LOGIN

def user_login(request):

    if request.user.is_authenticated:
        return redirect('home')

    if request.method == "POST":

        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        if not username or not password:
            messages.error(request, "Please enter username and password!")
            return redirect('login')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            login(request, user)

            messages.success(
                request,
                f"Welcome to UR Mart, {user.username}!"
            )

            return redirect('home')

        messages.error(request, "Invalid username or password!")

    return render(request, 'login.html')


# 3. USER LOGOUT

@login_required(login_url='login')
def user_logout(request):

    if request.method == "POST":

        logout(request)

        messages.success(
            request,
            "You have logged out successfully!"
        )

    return redirect('home')


# 4. CUSTOMER PROFILE

@login_required(login_url='login')
def profile(request):

    customer_profile, created = Profile.objects.get_or_create(
        user=request.user
    )

    if request.method == "POST":

        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()
        city = request.POST.get('city', '').strip()
        state = request.POST.get('state', '').strip()
        pincode = request.POST.get('pincode', '').strip()

        if not email:
            messages.error(request, "Email is required!")
            return redirect('profile')

        if User.objects.filter(
            email__iexact=email
        ).exclude(id=request.user.id).exists():

            messages.error(request, "Email already registered!")
            return redirect('profile')

        if phone and (not phone.isdigit() or len(phone) != 10):
            messages.error(request, "Enter a valid 10-digit phone number!")
            return redirect('profile')

        if pincode and (not pincode.isdigit() or len(pincode) != 6):
            messages.error(request, "Enter a valid 6-digit pincode!")
            return redirect('profile')

        # Update User details
        request.user.first_name = first_name
        request.user.last_name = last_name
        request.user.email = email

        request.user.save()

        # Update Profile details
        customer_profile.phone = phone
        customer_profile.address = address
        customer_profile.city = city
        customer_profile.state = state
        customer_profile.pincode = pincode

        customer_profile.save()

        messages.success(request, "Profile updated successfully!")

        return redirect('profile')

    return render(request, 'profile.html', {
        'profile': customer_profile
    })
