from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import EmailMessage
from django.db.models.signals import post_save
from django.dispatch import receiver

from clubs.models import ClubMembership
from events.models import Event

User = get_user_model()


@receiver(post_save, sender=Event)
def send_event_notification(sender, instance, created, **kwargs):
    """Notify relevant users via email when a new event is posted."""
    if not created:
        return

    if instance.club:
        recipient_list = list(
            ClubMembership.objects.filter(
                club=instance.club,
                confirmed=True,
                user__is_active=True,
            )
            .exclude(user__email='')
            .values_list('user__email', flat=True)
            .distinct()
        )
        host_name = instance.club.name
    else:
        recipient_list = list(
            User.objects.filter(is_active=True)
            .exclude(email='')
            .values_list('email', flat=True)
            .distinct()
        )
        host_name = 'University'

    if not recipient_list:
        return

    event_url = f"{settings.FRONTEND_URL}/events/{instance.id}/"
    location = instance.location or ('Online' if instance.is_online else 'TBA')
    time_str = f" at {instance.time}" if instance.time else ""

    subject = f"New Event: {instance.title}"
    message = (
        f"A new event has been posted by {host_name}!\n\n"
        f"Title: {instance.title}\n"
        f"Date: {instance.date}{time_str}\n"
        f"Location: {location}\n\n"
        f"View event details: {event_url}\n"
    )

    try:
        from_email = getattr(settings, 'EMAIL_HOST_USER', None) or getattr(
            settings, 'DEFAULT_FROM_EMAIL', 'noreply@clubhub.com'
        )
        EmailMessage(
            subject=subject,
            body=message,
            from_email=from_email,
            bcc=recipient_list,
        ).send()
    except Exception as e:
        print(f"Failed to send event notification for '{instance.title}': {e}")
