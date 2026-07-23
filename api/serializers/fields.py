from rest_framework import serializers


def _is_empty_upload(data):
    if data in ('', None):
        return True
    size = getattr(data, 'size', None)
    name = (getattr(data, 'name', None) or '').strip()
    if size == 0 and not name:
        return True
    return False


class OptionalFileField(serializers.FileField):
    """খালি multipart ফাইল ফিল্ড — DRF-এর 'not a file' এরর এড়ায়।"""

    def to_internal_value(self, data):
        if _is_empty_upload(data):
            return serializers.empty
        return super().to_internal_value(data)


class OptionalImageField(serializers.ImageField):
    def to_internal_value(self, data):
        if _is_empty_upload(data):
            return serializers.empty
        return super().to_internal_value(data)
