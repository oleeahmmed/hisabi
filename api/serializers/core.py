from rest_framework import serializers

from core.models import ProjectSettings, StoreSetup


class StoreSetupSerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField()

    class Meta:
        model = StoreSetup
        fields = [
            'id', 'store_name', 'proprietor', 'tagline', 'member_id', 'business_type',
            'address', 'phone', 'email', 'website', 'logo', 'logo_url',
            'tin_number', 'trade_license', 'bin_number', 'currency_symbol',
            'invoice_footer', 'copyright_text', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'logo_url']

    def get_logo_url(self, obj):
        if obj.logo:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.logo.url)
            return obj.logo.url
        return ''


class ProjectSettingsSerializer(serializers.ModelSerializer):
    bkash_steps_text = serializers.CharField(write_only=True, required=False, allow_blank=True)
    bkash_notes_text = serializers.CharField(write_only=True, required=False, allow_blank=True)
    nagad_steps_text = serializers.CharField(write_only=True, required=False, allow_blank=True)
    nagad_notes_text = serializers.CharField(write_only=True, required=False, allow_blank=True)
    rocket_steps_text = serializers.CharField(write_only=True, required=False, allow_blank=True)
    rocket_notes_text = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = ProjectSettings
        fields = [
            'id', 'platform_name',
            'bkash_merchant_number', 'nagad_number', 'rocket_number', 'dbbl_number',
            'default_subscription_amount', 'billing_footer_note',
            'bkash_intro_template', 'cid_reference_warning',
            'bkash_guide_title', 'bkash_guide_subtitle',
            'bkash_payment_steps', 'bkash_payment_notes', 'counter_number_hint',
            'nagad_intro_template', 'nagad_guide_title',
            'nagad_payment_steps', 'nagad_payment_notes',
            'rocket_intro_template', 'rocket_guide_title',
            'rocket_payment_steps', 'rocket_payment_notes',
            'support_phones', 'call_phones',
            'show_nagad', 'show_rocket', 'show_dbbl',
            'bkash_steps_text', 'bkash_notes_text',
            'nagad_steps_text', 'nagad_notes_text',
            'rocket_steps_text', 'rocket_notes_text',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['bkash_steps_text'] = '\n'.join(instance.bkash_payment_steps or ProjectSettings.default_steps())
        data['bkash_notes_text'] = '\n'.join(instance.bkash_payment_notes or ProjectSettings.default_notes())
        data['nagad_steps_text'] = '\n'.join(instance.nagad_payment_steps or ProjectSettings.default_nagad_steps())
        data['nagad_notes_text'] = '\n'.join(instance.nagad_payment_notes or ProjectSettings.default_notes())
        data['rocket_steps_text'] = '\n'.join(instance.rocket_payment_steps or ProjectSettings.default_rocket_steps())
        data['rocket_notes_text'] = '\n'.join(instance.rocket_payment_notes or ProjectSettings.default_notes())
        return data

    def _lines(self, text):
        """প্লেইন লাইন বা CKEditor HTML (<p>/<li>) থেকে তালিকা।"""
        import re
        from django.utils.html import strip_tags

        raw = (text or '').strip()
        if not raw:
            return []
        if '<' in raw and '>' in raw:
            blocks = re.findall(r'<(?:li|p)[^>]*>(.*?)</(?:li|p)>', raw, flags=re.I | re.S)
            if blocks:
                out = [strip_tags(b).replace('\xa0', ' ').strip() for b in blocks]
                return [x for x in out if x]
            plain = strip_tags(
                re.sub(r'<br\s*/?>', '\n', raw, flags=re.I)
            )
            return [ln.strip() for ln in plain.splitlines() if ln.strip()]
        return [ln.strip() for ln in raw.splitlines() if ln.strip()]

    def update(self, instance, validated_data):
        mapping = {
            'bkash_steps_text': 'bkash_payment_steps',
            'bkash_notes_text': 'bkash_payment_notes',
            'nagad_steps_text': 'nagad_payment_steps',
            'nagad_notes_text': 'nagad_payment_notes',
            'rocket_steps_text': 'rocket_payment_steps',
            'rocket_notes_text': 'rocket_payment_notes',
        }
        for text_key, json_key in mapping.items():
            if text_key in validated_data:
                validated_data[json_key] = self._lines(validated_data.pop(text_key))
        return super().update(instance, validated_data)
