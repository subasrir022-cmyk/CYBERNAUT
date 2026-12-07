from django.contrib import admin
from .models import (
    UserProfile, Zone, Event, Volunteer, Shift,
    Signup, Attendance, Announcement,
)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'created_at')
    list_filter = ('role',)
    search_fields = ('user__username',)


@admin.register(Volunteer)
class VolunteerAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'skills')
    search_fields = ('user__username', 'phone', 'skills')


admin.site.register(Zone)
admin.site.register(Event)
admin.site.register(Shift)
admin.site.register(Signup)
admin.site.register(Attendance)
admin.site.register(Announcement)