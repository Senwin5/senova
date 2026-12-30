
import cloudinary.models
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('senova', '0005_alter_profilephoto_image_and_more'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='profilephoto',
            options={},
        ),
        migrations.RemoveField(
            model_name='profilephoto',
            name='is_approved',
        ),
        migrations.AlterField(
            model_name='profilephoto',
            name='image',
            field=cloudinary.models.CloudinaryField(
                blank=True,
                max_length=255,
                null=True,
                verbose_name='image',
            ),
        ),
    ]
