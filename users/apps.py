from django.apps import AppConfig


class UsersConfig(AppConfig):

    default_auto_field = "django.db.models.BigAutoField"

    name = "users"

    def ready(self):
        # Load signals when Django starts.
        # This ensures profiles are automatically created.
        import users.signals