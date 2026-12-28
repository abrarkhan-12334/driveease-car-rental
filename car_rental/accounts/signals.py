from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import CustomerProfile, User


@receiver(post_save, sender=User)
def create_or_update_customer_profile(sender, instance, created, **kwargs):
    """Ensure every user automatically has a CustomerProfile record."""
    if created:
        CustomerProfile.objects.get_or_create(user=instance)
