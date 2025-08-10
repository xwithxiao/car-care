from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from .forms import UserRegisterForm, VehicleForm, ServiceRequestForm, ProfileUpdateForm, MechanicRegisterForm
from .models import Vehicle, ServiceRequest, User, Location, Garage
from django.core.mail import send_mail
from django.http import JsonResponse
import json
from django import forms


# ------------------- Home View -------------------
def home_view(request):
    return render(request, 'carcare/home.html')


# ------------------- Navigation -------------------
def navigation_view(request):
    nav_items = [
        {'label': 'Register', 'url': 'register'},
        {'label': 'Login', 'url': 'login'},
        {'label': 'Dashboard', 'url': 'dashboard'},
        {'label': 'My Vehicles', 'url': 'my_vehicles'},
        {'label': 'Add Vehicle', 'url': 'add_vehicle'},
        {'label': 'My Requests', 'url': 'my_service_requests'},
        {'label': 'Mechanic Requests', 'url': 'mechanic_requests'},
    ]
    return render(request, 'carcare/navigation.html', {'nav_items': nav_items})


# ------------------- User Registration -------------------
def register(request):
    role = request.GET.get('role')
    if role == 'mechanic':
        form_class = MechanicRegisterForm
    else:
        form_class = UserRegisterForm

    if request.method == 'POST':
        form = form_class(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = form_class()
    return render(request, 'carcare/register.html', {'form': form})


# ------------------- Custom Login with Role Check -------------------
def login_view(request):
    error = None
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        selected_role = request.POST['role']

        user = authenticate(request, username=username, password=password)

        if user is not None:
            if selected_role == 'admin' and not user.is_superuser:
                error = "Only superusers can log in as admin."
            elif user.role == selected_role or (selected_role == 'admin' and user.is_superuser):
                login(request, user)
                if selected_role == 'customer':
                    return redirect('dashboard_customer')
                elif selected_role == 'mechanic':
                    return redirect('dashboard_mechanic')
                elif selected_role == 'admin':
                    return redirect('dashboard_admin')
            else:
                error = "Role mismatch: You selected the wrong role for this user."
        else:
            error = "Invalid username or password."

    return render(request, 'carcare/login.html', {'error': error})


# ------------------- Role Based Dashboard -------------------
@login_required
def dashboard(request):
    role = request.user.role
    return redirect(f'dashboard_{role}')


@login_required
def dashboard_customer(request):
    if request.user.role != 'customer':
        return redirect('dashboard')
    # Show all service requests for this customer, including status, garage, and mechanic
    service_requests = ServiceRequest.objects.filter(vehicle__owner=request.user).select_related('vehicle', 'mechanic', 'garage').order_by('-created_at')
    garages = Garage.objects.all()
    # Service history: all requests for this customer, ordered by most recent
    service_history = service_requests  # For now, same as all requests

    return render(request, 'carcare/dashboard_customer.html', {
        'requests': service_requests,
        'garages': garages,
        'service_history': service_history,
    })


@login_required
def dashboard_mechanic(request):
    if request.user.role != 'mechanic':
        return redirect('dashboard')
    # Show all requests for the mechanic's garage
    requests = ServiceRequest.objects.filter(garage=request.user.garage).select_related('vehicle', 'vehicle__owner', 'garage')
    return render(request, 'carcare/dashboard_mechanic.html', {'requests': requests})


# ------------------- Profile Update View -------------------
@login_required
def profile_update(request):
    user = request.user
    garages = Garage.objects.all()

    # Mechanic: If garage is already set, don't allow changing it
    garage_fixed = user.role == 'mechanic' and user.garage is not None

    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            updated_user = form.save(commit=False)
            updated_user.first_name = form.cleaned_data.get('first_name', user.first_name)
            updated_user.last_name = form.cleaned_data.get('last_name', user.last_name)

            if user.role == 'mechanic' and not garage_fixed:
                garage_id = request.POST.get('garage')
                if garage_id:
                    try:
                        updated_user.garage = Garage.objects.get(id=garage_id)
                    except Garage.DoesNotExist:
                        updated_user.garage = None

            updated_user.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('dashboard_mechanic' if user.role == 'mechanic' else 'dashboard_customer')
    else:
        form = ProfileUpdateForm(instance=user)

    latitude = user.latitude if user.latitude else 23.8103
    longitude = user.longitude if user.longitude else 90.4125

    return render(request, 'carcare/profile_update.html', {
        'form': form,
        'user': user,
        'latitude': latitude,
        'longitude': longitude,
        'garages': garages,
        'garage_fixed': garage_fixed,
    })


# ------------------- Vehicle Management -------------------
@login_required
def my_vehicles(request):
    vehicles = Vehicle.objects.filter(owner=request.user)
    form = VehicleForm()
    return render(request, 'carcare/my_vehicles.html', {'vehicles': vehicles, 'form': form})


@login_required
@require_POST
def add_vehicle_ajax(request):
    form = VehicleForm(request.POST)
    if form.is_valid():
        vehicle = form.save(commit=False)
        vehicle.owner = request.user
        vehicle.save()
        return JsonResponse({
            'success': True,
            'vehicle': {
                'id': vehicle.id,
                'brand': vehicle.brand,
                'model': vehicle.model,
                'year': vehicle.year,
                'license_plate': vehicle.license_plate,
            }
        })
    else:
        return JsonResponse({'success': False, 'errors': form.errors})


@login_required
@require_POST
def delete_vehicle_ajax(request, vehicle_id):
    try:
        vehicle = Vehicle.objects.get(id=vehicle_id, owner=request.user)
        vehicle.delete()
        return JsonResponse({'success': True})
    except Vehicle.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Vehicle not found.'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


# ------------------- Service Request -------------------
@login_required
def create_service_request(request):
    user_vehicles = Vehicle.objects.filter(owner=request.user)

    # --- Ensure all required garages exist ---
    garage_names = [
        "Carboy", "Haval", "Navana", "Sothern", "Knight Riders", "Car Repair Bishaw MotorHs",
        "Grand Auto Service", "Car cold & AC Service Centre", "The Chittagong Automobile Workshop",
        "Ismail Motor Workshop", "SMAK Autofix", "Shahjahan Garage", "Amanat Motor Engineering Works",
        "Baized Motors", "Dhaka Automobiles", "The Garage", "Mollar Garage", "Abu Company'r Garage",
        "Rasel CNG Garage", "RQS Automobiles", "ZMR Automobile & Service", "Ma Motor Workshop",
        "Auto Shop Fast Repair", "Autocox", "Hillview Motor Workshop", "New Zenith Motors",
        "Urekha Motor Workshop", "Auto Cold", "The Bengle Motors Work", "PHP 3S Centre",
        "Auto Avenue", "M/S Khaza Goribullah Motor Works", "Khulshi Service Centre"
    ]
    for name in garage_names:
        Garage.objects.get_or_create(name=name)

    garages = Garage.objects.all().order_by('name')

    # Hardcoded list of all 64 districts of Bangladesh
    districts = [
        "Bagerhat", "Bandarban", "Barguna", "Barisal", "Bhola", "Bogura", "Brahmanbaria", "Chandpur",
        "Chapainawabganj", "Chattogram", "Chuadanga", "Comilla", "Cox’s Bazar", "Dhaka", "Dinajpur",
        "Faridpur", "Feni", "Gaibandha", "Gazipur", "Gopalganj", "Habiganj", "Jamalpur", "Jashore",
        "Jhalokathi", "Jhenaidah", "Joypurhat", "Khagrachari", "Khulna", "Kishoreganj", "Kurigram",
        "Kushtia", "Lakshmipur", "Lalmonirhat", "Madaripur", "Magura", "Manikganj", "Meherpur",
        "Moulvibazar", "Munshiganj", "Mymensingh", "Naogaon", "Narail", "Narayanganj", "Narsingdi",
        "Natore", "Netrokona", "Nilphamari", "Noakhali", "Pabna", "Panchagarh", "Patuakhali",
        "Pirojpur", "Rajbari", "Rajshahi", "Rangamati", "Rangpur", "Satkhira", "Shariatpur",
        "Sherpur", "Sirajganj", "Sunamganj", "Sylhet", "Tangail", "Thakurgaon"
    ]

    class CustomServiceRequestForm(ServiceRequestForm):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.fields['vehicle'].queryset = user_vehicles

    if request.method == 'POST':
        form = CustomServiceRequestForm(request.POST)
        if form.is_valid():
            service_request = form.save(commit=False)
            service_request.customer = request.user
            garage_id = request.POST.get('garage')
            if garage_id:
                service_request.garage_id = garage_id
            service_request.place = request.POST.get('place', '')
            service_request.save()
            # Notify all mechanics of the selected garage
            mechanics = User.objects.filter(role='mechanic', garage_id=garage_id)
            vehicle = service_request.vehicle
            for mechanic in mechanics:
                send_mail(
                    subject='New Service Request Assigned',
                    message=f"A new service request has been submitted for your garage.\n"
                            f"Vehicle: {vehicle.brand} {vehicle.model} ({vehicle.license_plate})\n"
                            f"Problem: {service_request.description}\n"
                            f"Customer: {request.user.get_full_name()} ({request.user.email})",
                    from_email='noreply@carcare.com',
                    recipient_list=[mechanic.email],
                    fail_silently=True,
                )
            messages.success(request, 'Service request created successfully.')
            return redirect('dashboard_customer')
    else:
        form = CustomServiceRequestForm()

    context = {
        'form': form,
        'garages': garages,
        'districts': districts,
    }
    return render(request, 'carcare/create_service_request.html', context)


# ------------------- Mechanic's Request View -------------------
@login_required
def mechanic_requests(request):
    if request.user.role != 'mechanic':
        return redirect('dashboard')
    # Show all requests for the mechanic's garage
    requests = ServiceRequest.objects.filter(garage=request.user.garage).select_related('vehicle', 'vehicle__owner')
    return render(request, 'carcare/mechanic_requests.html', {'requests': requests})


# ------------------- Service Status Update by Mechanic -------------------
@login_required
@require_POST
def update_service_status(request, request_id):
    if request.user.role != 'mechanic':
        return redirect('dashboard')

    service_request = get_object_or_404(ServiceRequest, id=request_id, garage=request.user.garage)
    new_status = request.POST.get('status')

    if new_status in ['pending', 'in_progress', 'completed']:
        service_request.status = new_status
        # Assign mechanic if not already assigned
        if not service_request.mechanic:
            service_request.mechanic = request.user
        service_request.save()
        if new_status == 'completed':
            # Notify customer (e.g., via email)
            send_mail(
                'Your CarCare Service is Completed',
                'Your car repair request has been marked as completed.',
                'noreply@carcare.com',
                [service_request.vehicle.owner.email],
                fail_silently=True,
            )
        messages.success(request, "Service status updated.")
    else:
        messages.error(request, "Invalid status value.")

    return redirect('mechanic_requests')


# ------------------- Admin Dashboard -------------------
@login_required
def dashboard_admin(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    total_mechanics = User.objects.filter(role='mechanic').count()
    total_customers = User.objects.filter(role='customer').count()
    total_vehicles = Vehicle.objects.count()
    total_requests = ServiceRequest.objects.count()
    total_income = ServiceRequest.objects.filter(status='completed').count() * 1000  # Example: 1000 per service
    return render(request, 'carcare/dashboard_admin.html', {
        'total_mechanics': total_mechanics,
        'total_customers': total_customers,
        'total_vehicles': total_vehicles,
        'total_requests': total_requests,
        'total_income': total_income,
    })


# ------------------- View Garages -------------------
def view_garages(request):
    garages = Garage.objects.all().select_related('location')
    return render(request, 'carcare/nearby_garages.html', {
        'garages': garages
    })


@login_required
def suspend_garage(request):
    # Placeholder: implement suspend logic here
    return render(request, 'carcare/admin_suspend_garage.html')

@login_required
def admin_reports(request):
    # Placeholder: implement reports logic here
    return render(request, 'carcare/admin_reports.html')

@login_required
def admin_settings(request):
    # Placeholder: implement settings logic here
    return render(request, 'carcare/admin_settings.html')

@login_required
def admin_revenue(request):
    # Placeholder: implement revenue logic here
    return render(request, 'carcare/admin_revenue.html')
@login_required
def admin_revenue(request):
    # Placeholder: implement revenue logic here
    return render(request, 'carcare/admin_revenue.html')

@login_required
@require_POST
def update_status(request, request_id):
    if request.user.role != 'mechanic':
        return redirect('dashboard')
    service_request = get_object_or_404(ServiceRequest, id=request_id, garage=request.user.garage)
    new_status = request.POST.get('status')
    if new_status in ['pending', 'in_progress', 'completed']:
        service_request.status = new_status
        if not service_request.mechanic:
            service_request.mechanic = request.user
        service_request.save()
        messages.success(request, "Service status updated.")
    else:
        messages.error(request, "Invalid status value.")
    return redirect('dashboard_mechanic')
