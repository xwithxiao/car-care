from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings

class Location(models.Model):
    country = models.CharField(max_length=100, default='Bangladesh')  # Default country Bangladesh
    district = models.CharField(max_length=100)
    place = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.place}, {self.district}, {self.country}"

class Garage(models.Model):
    name = models.CharField(max_length=255)
    location = models.ForeignKey(Location, on_delete=models.SET_NULL, null=True, blank=True)
    owner = models.ForeignKey('User', on_delete=models.SET_NULL, null=True, blank=True, related_name='owned_garages')
    # Optionally add more fields (phone, etc.)

    def __str__(self):
        return self.name

class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('mechanic', 'Mechanic'),
        ('customer', 'Customer'),
    )

    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    profile_picture = models.ImageField(
        upload_to='profile_pics/',
        blank=True,
        null=True,
        default='blank-profile-picture-973460_1280.webp'
    )
    location_name = models.TextField(blank=True, null=True)  # User location description
    last_location_update = models.DateTimeField(blank=True, null=True)
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)

    # Mechanic-specific fields
    garage_name = models.CharField(max_length=255, blank=True, null=True)
    location = models.ForeignKey(Location, on_delete=models.SET_NULL, null=True, blank=True, related_name='mechanics')
    garage = models.ForeignKey('Garage', on_delete=models.SET_NULL, null=True, blank=True, related_name='mechanics')

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

class Vehicle(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    brand = models.CharField(max_length=100)
    model = models.CharField(max_length=100)
    license_plate = models.CharField(max_length=20)
    year = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.brand} {self.model} ({self.license_plate})"

class ServiceRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
    ]

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE)
    description = models.TextField()
    mechanic = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                 limit_choices_to={'role': 'mechanic'})
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    garage = models.ForeignKey('Garage', on_delete=models.SET_NULL, null=True, blank=True, related_name='service_requests')

    def __str__(self):
        return f"Service for {self.vehicle} - {self.status}"
