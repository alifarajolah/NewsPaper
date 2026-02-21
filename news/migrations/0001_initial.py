# Generated manually for NewsSphere3D
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone
import uuid

class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Category',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(choices=[('Technology', 'فناوری'), ('Politics', 'سیاست'), ('Economics', 'اقتصاد'), ('Sports', 'ورزش'), ('Health', 'سلامت')], max_length=32, unique=True)),
                ('title_fa', models.CharField(max_length=64)),
                ('description', models.CharField(blank=True, max_length=160)),
                ('icon', models.CharField(default='sparkles', max_length=32)),
            ],
            options={
                'verbose_name': 'Category',
                'verbose_name_plural': 'Categories',
            },
        ),
        migrations.CreateModel(
            name='NewsItem',
            fields=[
                ('id', models.BigAutoField(primary_key=True, serialize=False)),
                ('title', models.CharField(max_length=300)),
                ('body', models.TextField()),
                ('view_counter', models.PositiveIntegerField(default=0)),
                ('slug', models.SlugField(blank=True, max_length=380, unique=True)),
                ('published_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('source_name', models.CharField(default='خبرگزاری فارس', max_length=64)),
                ('source_url', models.URLField(blank=True)),
                ('external_id', models.CharField(blank=True, help_text='e.g. Telegram post id', max_length=128)),
                ('image', models.ImageField(blank=True, null=True, upload_to='news_images/')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('category', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='news', to='news.category')),
            ],
            options={
                'ordering': ['-published_at', '-id'],
            },
        ),
        migrations.CreateModel(
            name='Bookmark',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('news', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='bookmarked_by', to='news.newsitem')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='bookmarks', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-created_at'],
                'unique_together': {('user', 'news')},
            },
        ),
    ]
