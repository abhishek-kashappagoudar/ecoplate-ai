from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0007_user_pincode'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='user',
            name='pincode',
        ),
    ]
