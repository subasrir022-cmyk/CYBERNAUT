
from django.contrib import admin
from django.urls import path
from core import views

urlpatterns = [
    path('admin/', admin.site.urls),

    # Login and Logout
    path('login/', views.user_login, name='user_login'),
    path('logout/', views.user_logout, name='user_logout'),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),

    # Volunteer
    path('volunteer/register/', views.volunteer_register, name='volunteer_register'),
    path('volunteers/', views.volunteer_list, name='volunteer_list'),
    path('volunteer/shifts/', views.available_shifts, name='available_shifts'),
    path('volunteer/my-signups/', views.my_signups, name='my_signups'),
    path('volunteer/signup/<int:shift_id>/', views.signup_shift, name='signup_shift'),

    # Events
    path('events/', views.event_list, name='event_list'),
    path('events/create/', views.create_event, name='create_event'),
    path('events/<int:event_id>/edit/', views.edit_event, name='edit_event'),
    path('events/<int:event_id>/delete/', views.delete_event, name='delete_event'),

    # Shifts
    path('shifts/', views.shift_list, name='shift_list'),
    path('shifts/create/', views.create_shift, name='create_shift'),
    path('shifts/<int:shift_id>/edit/', views.edit_shift, name='edit_shift'),
    path('shifts/<int:shift_id>/delete/', views.delete_shift, name='delete_shift'),
]
