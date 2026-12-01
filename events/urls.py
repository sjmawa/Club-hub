from django.urls import path
from events.views import (
    CreateEventView, EventListView, EventDetailView,
    JoinEventView, LeaveEventView, UpdateEventView, DeleteEventView,
)

urlpatterns = [
    path('', EventListView.as_view(), name='event-list'),
    path('create/', CreateEventView.as_view(), name='create-event'),
    path('<int:event_id>/edit/', UpdateEventView.as_view(), name='update-event'),
    path('<int:event_id>/delete/', DeleteEventView.as_view(), name='delete-event'),
    path('<int:event_id>/', EventDetailView.as_view(), name='event-detail'),
    path('<int:event_id>/join/', JoinEventView.as_view(), name='join-event'),
    path('<int:event_id>/leave/', LeaveEventView.as_view(), name='leave-event'),
]
