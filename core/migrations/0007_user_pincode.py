from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0006_inventoryitems_category'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='pincode',
            field=models.CharField(blank=True, help_text='Pincode used to verify password reset requests', max_length=10),
        ),
    ]
