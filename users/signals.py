from django.db.models.signals import post_save

from django.dispatch import receiver

from .models import User, Profile


# ==========================================================
# AUTOMATIC PROFILE CREATION
# ==========================================================

@receiver(post_save, sender=User)

def create_user_profile(sender, instance, created, **kwargs):

    # Only create a profile when the user is first created
    if created:

        Profile.objects.get_or_create(

            user=instance,

            defaults={

                # Copy the user's phone into the profile
                "phone": instance.phone,

                # New accounts start as buyers by default
                "is_seller": False,

            },

        )