from django.db import migrations, models


def add_categories(apps, schema_editor):
    categories = apps.get_model('blog', 'Category').objects.using(
        schema_editor.connection.alias
    )
    # New databases receive these categories with the demo fixture.
    if not categories.exists() and not apps.get_model(
        'auth', 'User'
    ).objects.using(schema_editor.connection.alias).exists():
        return
    for slug, title, description in (
        ('entertainment', 'Развлечение', 'Кино, игры, музыка и досуг.'),
        ('anime', 'Аниме', 'Обсуждения аниме, обзоры и рекомендации.'),
    ):
        categories.get_or_create(
            slug=slug, defaults={'title': title,
                                 'description': description}
        )


class Migration(migrations.Migration):
    dependencies = [('blog', '0006_post_image_comment')]
    operations = [
        migrations.AddField(
            model_name='post', name='archived_at',
            field=models.DateTimeField('В архиве с', null=True, blank=True, default=None, editable=False),
        ),
        migrations.RunPython(add_categories, migrations.RunPython.noop),
    ]
