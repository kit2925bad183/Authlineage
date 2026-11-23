"""Real Django application integration package."""
import os
import django
import django.conf


def setup_django():
    """Initializes Django standalone settings if not already configured."""
    import integrations.django_app.settings as app_settings
    settings_dict = {k: getattr(app_settings, k) for k in dir(app_settings) if k.isupper()}

    if not django.conf.settings.configured:
        django.conf.settings.configure(**settings_dict)
        django.setup()
    else:
        for k, v in settings_dict.items():
            if not hasattr(django.conf.settings, k):
                setattr(django.conf.settings, k, v)


__all__ = ["setup_django"]
