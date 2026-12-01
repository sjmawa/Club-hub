from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.views import View
from django.views.generic import ListView, DetailView
from events.forms import EventForm
from events.models import Event, EventAttendance as EventParticipant


class EventOwnerOrStaffMixin(LoginRequiredMixin):
    """Ensure the user is the event creator or a staff/superuser."""

    login_url = 'sign-in'
    unauthorized_message = "You are not allowed to perform this action."

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        self.event = get_object_or_404(Event, id=kwargs['event_id'])
        if (
            self.event.created_by != request.user
            and not request.user.is_staff
            and not request.user.is_superuser
        ):
            messages.error(request, self.unauthorized_message)
            return redirect('event-detail', self.event.id)
        return super().dispatch(request, *args, **kwargs)


class EventListView(ListView):
    model = Event
    template_name = 'event_list.html'
    context_object_name = 'events'
    ordering = ['-date']


class CreateEventView(LoginRequiredMixin, View):
    login_url = 'sign-in'
    template_name = 'create_event.html'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not request.user.is_staff and not request.user.is_superuser:
            messages.error(request, "Only staff members can create events.")
            return redirect('event-list')
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        return render(request, self.template_name, {'event_form': EventForm()})

    def post(self, request):
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = request.user
            event.save()
            messages.success(request, "Event created successfully!")
            return redirect('event-detail', event.id)
        messages.error(request, "Please correct the errors below.")
        return render(request, self.template_name, {'event_form': form})


class UpdateEventView(EventOwnerOrStaffMixin, View):
    unauthorized_message = "You are not allowed to edit this event."
    template_name = 'update_event.html'

    def get(self, request, event_id):
        form = EventForm(instance=self.event)
        return render(request, self.template_name, {'event_form': form, 'event': self.event})

    def post(self, request, event_id):
        form = EventForm(request.POST, request.FILES, instance=self.event)
        if form.is_valid():
            form.save()
            messages.success(request, "Event updated successfully!")
            return redirect('event-detail', self.event.id)
        return render(request, self.template_name, {'event_form': form, 'event': self.event})


class DeleteEventView(EventOwnerOrStaffMixin, View):
    unauthorized_message = "You are not allowed to delete this event."

    def get(self, request, event_id):
        return redirect('event-detail', self.event.id)

    def post(self, request, event_id):
        self.event.delete()
        messages.success(request, "Event deleted successfully!")
        return redirect('event-list')


class EventDetailView(DetailView):
    model = Event
    pk_url_kwarg = 'event_id'
    template_name = 'event_detail.html'
    context_object_name = 'event'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        is_joined = False
        if self.request.user.is_authenticated:
            is_joined = EventParticipant.objects.filter(
                event=self.object, user=self.request.user
            ).exists()
        context.update({
            'is_joined': is_joined,
            'participants': EventParticipant.objects.filter(event=self.object),
        })
        return context


class JoinEventView(LoginRequiredMixin, View):
    login_url = 'sign-in'

    def _join(self, request, event_id):
        event = get_object_or_404(Event, id=event_id)

        if event.max_capacity and event.attendees.count() >= event.max_capacity:
            messages.warning(request, f"'{event.title}' has reached maximum capacity.")
            return redirect('event-detail', event.id)

        _, created = EventParticipant.objects.get_or_create(
            event=event,
            user=request.user,
            defaults={'status': 'going'},
        )

        if created:
            messages.success(request, f"You have joined '{event.title}'!")
        else:
            messages.info(request, "You already joined this event.")
        return redirect('event-detail', event.id)

    def get(self, request, event_id):
        return self._join(request, event_id)

    def post(self, request, event_id):
        return self._join(request, event_id)


class LeaveEventView(LoginRequiredMixin, View):
    login_url = 'sign-in'

    def _leave(self, request, event_id):
        event = get_object_or_404(Event, id=event_id)
        participant = EventParticipant.objects.filter(event=event, user=request.user)

        if participant.exists():
            participant.delete()
            messages.success(request, f"You have left '{event.title}'.")
        else:
            messages.info(request, "You are not part of this event.")
        return redirect('event-detail', event.id)

    def get(self, request, event_id):
        return self._leave(request, event_id)

    def post(self, request, event_id):
        return self._leave(request, event_id)

