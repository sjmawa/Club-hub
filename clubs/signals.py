from django.db.models.signals import post_save
from django.dispatch import receiver
from clubs.models import ClubMembership, ClubRole


@receiver(post_save, sender=ClubMembership)
def assign_default_role(sender, instance, created, **kwargs):
    if created and not instance.role:
        default_role = ClubRole.objects.filter(club=instance.club, role_name="Member").first()
        if default_role:
            ClubMembership.objects.filter(pk=instance.pk).update(role=default_role)
            instance.role = default_role
