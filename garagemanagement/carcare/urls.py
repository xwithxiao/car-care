from django.urls import path
from . import views 
from django.shortcuts import render
from django.contrib.auth import views as auth_views
from django.urls import path, re_path  # Add re_path import
from django.conf import settings


urlpatterns = [
   
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),  # ✅ Custom login view
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),

    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard_customer/', views.dashboard_customer, name='dashboard_customer'),
    path('dashboard_mechanic/', views.dashboard_mechanic, name='dashboard_mechanic'),
    path('dashboard_admin/', views.dashboard_admin, name='dashboard_admin'),

    path('my-vehicles/', views.my_vehicles, name='my_vehicles'),
    path('garages/', views.view_garages, name='view_garages'),
    path('create-service-request/', views.create_service_request, name='create_service_request'),
    
    path('my-vehicles/', views.my_vehicles, name='my_vehicles'),
    path('add-vehicle/', views.add_vehicle_ajax, name='add_vehicle_ajax'),
    path('delete-vehicle/<int:vehicle_id>/', views.delete_vehicle_ajax, name='delete_vehicle_ajax'),

    path('update-status/<int:request_id>/', views.update_service_status, name='update_service_status'),
    path('mechanic/update-status/<int:request_id>/', views.update_status, name='update_status'),
    
    # path('feedback/<int:request_id>/', views.give_feedback, name='give_feedback'),
    path('profile-update/', views.profile_update, name='profile_update'),

    path('mechanic-requests/', views.mechanic_requests, name='mechanic_requests'),

    path('navigation/', views.navigation_view, name='navigation'),
    path('', views.home_view, name='home'),

    # Admin panel URLs
    path('admin/suspend-garage/', views.suspend_garage, name='suspend_garage'),
    path('admin/reports/', views.admin_reports, name='admin_reports'),
    path('admin/settings/', views.admin_settings, name='admin_settings'),
    path('admin/revenue/', views.admin_revenue, name='admin_revenue'),

]
