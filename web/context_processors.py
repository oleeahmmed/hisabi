from django.conf import settings


def api_config(request):
    return {
        'API_BASE_URL': settings.API_BASE_URL,
    }
