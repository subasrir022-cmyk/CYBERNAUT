
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError


# 1. USER PROFILE AND ROLES
class UserProfile(models.Model):

    ROLE_CHOICES = [
        ('VOLUNTEER', 'Volunteer'),
        ('ORGANIZER', 'Organizer'),
        ('ZONE_LEAD', 'Zone Lead'),
        ('ADMIN', 'Administrator'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='VOLUNTEER'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"


# 2. ZONE
class Zone(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


# 3. EVENT
class Event(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField()
    location = models.CharField(max_length=200)
    start_date = models.DateField()
    end_date = models.DateField()

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )

    def __str__(self):
        return self.name

    def clean(self):
        if self.end_date < self.start_date:
            raise ValidationError(
                "End date cannot be before start date."
            )


# 4. VOLUNTEER
class Volunteer(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    phone = models.CharField(max_length=15, blank=True)
    skills = models.TextField(blank=True)

    def __str__(self):
        return self.user.username


# 5. SHIFT
class Shift(models.Model):
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE
    )

    zone = models.ForeignKey(
        Zone,
        on_delete=models.PROTECT
    )

    title = models.CharField(max_length=150)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    capacity = models.PositiveIntegerField()

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )

    def __str__(self):
        return self.title

    def clean(self):
        if self.end_time <= self.start_time:
            raise ValidationError(
                "End time must be after start time."
            )

        if self.capacity < 1:
            raise ValidationError(
                "Capacity must be at least 1."
            )


# 6. SIGNUP
class Signup(models.Model):

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('WITHDRAWN', 'Withdrawn'),
    ]

    volunteer = models.ForeignKey(
        Volunteer,
        on_delete=models.PROTECT
    )

    shift = models.ForeignKey(
        Shift,
        on_delete=models.PROTECT
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['volunteer', 'shift'],
                name='unique_volunteer_shift'
            )
        ]

    def __str__(self):
        return f"{self.volunteer} - {self.shift}"


# 7. ATTENDANCE
class Attendance(models.Model):

    signup = models.OneToOneField(
        Signup,
        on_delete=models.PROTECT
    )

    is_present = models.BooleanField(default=False)

    marked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )

    marked_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Attendance - {self.signup}"


# 8. ANNOUNCEMENT
class Announcement(models.Model):

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE
    )

    title = models.CharField(max_length=200)
    message = models.TextField()

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title
