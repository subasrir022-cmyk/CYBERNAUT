
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate, logout
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponseForbidden
from django.contrib import messages
from django.db import transaction

from .models import (
    UserProfile,
    Event,
    Shift,
    Signup,
    Announcement,
    Volunteer,
)

from .forms import EventForm, ShiftForm, VolunteerRegistrationForm


def is_organizer_or_admin(user):
    if user.is_superuser:
        return True
    try:
        return user.profile.role in ['ORGANIZER', 'ADMIN']
    except UserProfile.DoesNotExist:
        return False


# VOLUNTEER REGISTRATION
def volunteer_register(request):
    if request.method == 'POST':
        form = VolunteerRegistrationForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                user = form.save()

                UserProfile.objects.create(user=user, role='VOLUNTEER')

                Volunteer.objects.create(
                    user=user,
                    phone=form.cleaned_data['phone'],
                    skills=form.cleaned_data['skills']
                )

            login(request, user)
            messages.success(request, "Volunteer registration successful!")
            return redirect('dashboard')
    else:
        form = VolunteerRegistrationForm()

    return render(request, 'core/volunteer_register.html', {'form': form})


# VOLUNTEER LOGIN
def user_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            messages.success(request, "Login successful!")
            return redirect('dashboard')

        messages.error(request, "Invalid username or password.")

    return render(request, 'core/login.html')


# VOLUNTEER LOGOUT
@login_required
def user_logout(request):
    logout(request)
    return redirect('user_login')


@login_required
def volunteer_list(request):
    if not (
        request.user.is_superuser
        or is_organizer_or_admin(request.user)
        or getattr(getattr(request.user, 'profile', None), 'role', '') == 'ZONE_LEAD'
    ):
        return HttpResponseForbidden("Permission denied.")

    volunteers = Volunteer.objects.select_related(
        'user'
    ).all().order_by('user__username')

    return render(request, 'core/volunteer_list.html', {'volunteers': volunteers})


# DASHBOARD
@login_required
def dashboard(request):
    if request.user.is_superuser:
        role = 'ADMIN'
    else:
        try:
            role = request.user.profile.role
        except UserProfile.DoesNotExist:
            return HttpResponseForbidden("Your account does not have an assigned role.")

    context = {
        'username': request.user.username,
        'role': role,
        'events_count': Event.objects.count(),
        'shifts_count': Shift.objects.count(),
        'signups_count': Signup.objects.count(),
        'announcements_count': Announcement.objects.count(),
    }

    return render(request, 'core/dashboard.html', context)


# EVENT MANAGEMENT
@login_required
def create_event(request):
    if not is_organizer_or_admin(request.user):
        return HttpResponseForbidden("Permission denied.")

    if request.method == 'POST':
        form = EventForm(request.POST)
        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = request.user
            event.save()
            messages.success(request, "Event created successfully!")
            return redirect('dashboard')
    else:
        form = EventForm()

    return render(request, 'core/event_form.html', {'form': form})


@login_required
def event_list(request):
    events = Event.objects.all().order_by('start_date')
    return render(request, 'core/event_list.html', {'events': events})


@login_required
def edit_event(request, event_id):
    if not is_organizer_or_admin(request.user):
        return HttpResponseForbidden("Permission denied.")

    event = get_object_or_404(Event, id=event_id)

    if request.method == 'POST':
        form = EventForm(request.POST, instance=event)
        if form.is_valid():
            form.save()
            messages.success(request, "Event updated successfully!")
            return redirect('event_list')
    else:
        form = EventForm(instance=event)

    return render(request, 'core/event_edit.html', {'form': form, 'event': event})


@login_required
def delete_event(request, event_id):
    if not is_organizer_or_admin(request.user):
        return HttpResponseForbidden("Permission denied.")

    event = get_object_or_404(Event, id=event_id)

    if request.method == 'POST':
        event.delete()
        messages.success(request, "Event deleted successfully!")
        return redirect('event_list')

    return render(request, 'core/event_delete.html', {'event': event})


# SHIFT MANAGEMENT
@login_required
def create_shift(request):
    if not is_organizer_or_admin(request.user):
        return HttpResponseForbidden("Permission denied.")

    if request.method == 'POST':
        form = ShiftForm(request.POST)
        if form.is_valid():
            shift = form.save(commit=False)
            shift.created_by = request.user
            shift.save()
            messages.success(request, "Shift created successfully!")
            return redirect('dashboard')
    else:
        form = ShiftForm()

    return render(request, 'core/shift_form.html', {'form': form})


@login_required
def shift_list(request):
    shifts = Shift.objects.select_related(
        'event', 'zone'
    ).all().order_by('date', 'start_time')

    return render(request, 'core/shift_list.html', {'shifts': shifts})


@login_required
def edit_shift(request, shift_id):
    if not is_organizer_or_admin(request.user):
        return HttpResponseForbidden("Permission denied.")

    shift = get_object_or_404(Shift, id=shift_id)

    if request.method == 'POST':
        form = ShiftForm(request.POST, instance=shift)
        if form.is_valid():
            form.save()
            messages.success(request, "Shift updated successfully!")
            return redirect('shift_list')
    else:
        form = ShiftForm(instance=shift)

    return render(request, 'core/shift_edit.html', {'form': form, 'shift': shift})


@login_required
def delete_shift(request, shift_id):
    if not is_organizer_or_admin(request.user):
        return HttpResponseForbidden("Permission denied.")

    shift = get_object_or_404(Shift, id=shift_id)

    if request.method == 'POST':
        shift.delete()
        messages.success(request, "Shift deleted successfully!")
        return redirect('shift_list')

    return render(request, 'core/shift_delete.html', {'shift': shift})


# VOLUNTEER AVAILABLE SHIFTS
@login_required
def available_shifts(request):
    if request.user.is_superuser:
        return HttpResponseForbidden("Volunteer access only.")

    try:
        volunteer = request.user.volunteer
        if request.user.profile.role != 'VOLUNTEER':
            return HttpResponseForbidden("Volunteer access only.")
    except (Volunteer.DoesNotExist, UserProfile.DoesNotExist):
        return HttpResponseForbidden("Volunteer profile not found.")

    shifts = Shift.objects.select_related(
        'event', 'zone'
    ).all().order_by('date', 'start_time')

    return render(request, 'core/available_shifts.html', {'shifts': shifts})


# VOLUNTEER SIGNUP
@login_required
def signup_shift(request, shift_id):
    if request.method != 'POST':
        return redirect('available_shifts')

    try:
        volunteer = request.user.volunteer
        if request.user.profile.role != 'VOLUNTEER':
            return HttpResponseForbidden("Volunteer access only.")
    except (Volunteer.DoesNotExist, UserProfile.DoesNotExist):
        return HttpResponseForbidden("Volunteer profile not found.")

    with transaction.atomic():
        shift = get_object_or_404(
            Shift.objects.select_for_update(),
            id=shift_id
        )

        existing_signup = Signup.objects.filter(
            volunteer=volunteer,
            shift=shift
        ).exists()

        if existing_signup:
            messages.warning(request, "You have already submitted a signup for this shift.")
            return redirect('available_shifts')

        active_signups = Signup.objects.filter(
            shift=shift,
            status__in=['PENDING', 'APPROVED']
        ).count()

        if active_signups >= shift.capacity:
            messages.error(request, "Sorry! This shift is already full.")
            return redirect('available_shifts')

        my_active_signups = Signup.objects.filter(
            volunteer=volunteer,
            status__in=['PENDING', 'APPROVED'],
            shift__date=shift.date
        ).select_related('shift')

        for signup in my_active_signups:
            existing_shift = signup.shift

            if (
                shift.start_time < existing_shift.end_time
                and shift.end_time > existing_shift.start_time
            ):
                messages.error(request, "You already have another signup during this time.")
                return redirect('available_shifts')

        Signup.objects.create(
            volunteer=volunteer,
            shift=shift,
            status='PENDING'
        )

    messages.success(request, "Shift signup submitted successfully! Awaiting approval.")
    return redirect('my_signups')


# MY SIGNUPS
@login_required
def my_signups(request):
    try:
        volunteer = request.user.volunteer
    except Volunteer.DoesNotExist:
        return HttpResponseForbidden("Volunteer profile not found.")

    signups = Signup.objects.filter(
        volunteer=volunteer
    ).select_related(
        'shift', 'shift__event', 'shift__zone'
    ).order_by('-created_at')

    return render(request, 'core/my_signups.html', {'signups': signups})
