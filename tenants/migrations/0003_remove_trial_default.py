# Generated manually — trial removal / credit-only subscription

from django.db import migrations, models


def clear_all_trials(apps, schema_editor):
    Shop = apps.get_model('tenants', 'Shop')
    Shop.objects.filter(on_trial=True).update(on_trial=False)


class Migration(migrations.Migration):

    dependencies = [
        ('tenants', '0002_shop_auto_renew_shop_auto_renew_plan'),
    ]

    operations = [
        migrations.AlterField(
            model_name='shop',
            name='on_trial',
            field=models.BooleanField(default=False, verbose_name='ট্রায়াল (বন্ধ)'),
        ),
        migrations.RunPython(clear_all_trials, migrations.RunPython.noop),
    ]
