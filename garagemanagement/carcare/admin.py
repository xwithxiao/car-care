from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User  # custom user model import 
from .models import Vehicle, ServiceRequest, Garage
from django.urls import path, reverse
from django.utils.html import format_html
from django.http import HttpResponseRedirect
from django.template.response import TemplateResponse



# Register your models here.


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'is_superuser', 'is_staff', 'is_active')
    list_filter = ('role', 'is_superuser', 'is_staff', 'is_active')
    search_fields = ('username', 'email', 'garage_name', 'location_name')
    ordering = ('date_joined',)
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'email', 'phone')}),
        ('Roles & Permissions', {'fields': ('role', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Garage Info', {'fields': ('garage_name', 'location_name', 'latitude', 'longitude')}),
        ('Important dates', {'fields': ('last_login', 'date_joined', 'last_location_update')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'role', 'password1', 'password2'),
        }),
    )


admin.site.register(ServiceRequest)

@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ('brand', 'model', 'year', 'license_plate', 'owner')  # Owner add kora holo
    search_fields = ('brand', 'model', 'license_plate', 'owner__username')
    list_filter = ('year',)

@admin.register(Garage)
class GarageAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'owner')
    search_fields = ('name',)
    list_filter = ('location',)

# Custom admin views for Suspend Garage, Reports, Settings, Revenue
def admin_suspend_garage_view(request):
    return TemplateResponse(request, "carcare/admin_suspend_garage.html", {})

def admin_reports_view(request):
    return TemplateResponse(request, "carcare/admin_reports.html", {})

def admin_settings_view(request):
    return TemplateResponse(request, "carcare/admin_settings.html", {})

def admin_revenue_view(request):
    return TemplateResponse(request, "carcare/admin_revenue.html", {})

# Register custom admin views (Django 3.1+)
# admin.site.register_view("suspend-garage/", view=admin_suspend_garage_view, name="Suspend Garage")
# admin.site.register_view("reports/", view=admin_reports_view, name="Reports")
# admin.site.register_view("settings/", view=admin_settings_view, name="Settings")
# admin.site.register_view("revenue/", view=admin_revenue_view, name="Revenue")