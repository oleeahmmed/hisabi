from django.db import migrations, models

from core.menu_modules import DEFAULT_ENABLED_MODULES


def enable_all_modules_for_existing(apps, schema_editor):
    Shop = apps.get_model('tenants', 'Shop')
    for shop in Shop.objects.all():
        shop.enabled_modules = DEFAULT_ENABLED_MODULES
        shop.modules_configured = True
        shop.save(update_fields=['enabled_modules', 'modules_configured'])


class Migration(migrations.Migration):

    dependencies = [
        ('tenants', '0003_remove_trial_default'),
    ]

    operations = [
        migrations.AddField(
            model_name='shop',
            name='enabled_modules',
            field=models.JSONField(blank=True, default=list, help_text='মালিক যে মডিউল চয়ন করেছেন', verbose_name='সক্রিয় মডিউল'),
        ),
        migrations.AddField(
            model_name='shop',
            name='modules_configured',
            field=models.BooleanField(default=False, verbose_name='মডিউল সেটআপ সম্পন্ন'),
        ),
        migrations.RunPython(enable_all_modules_for_existing, migrations.RunPython.noop),
    ]
