import uuid

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("blogs", "0007_blog_length"),
    ]

    operations = [
        migrations.AlterField(
            model_name="blog",
            name="image_provider",
            field=models.CharField(
                default="cloudflare_flux_schnell",
                max_length=50,
            ),
        ),
        migrations.CreateModel(
            name="GenerationProgress",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("user_id", models.UUIDField(db_index=True)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("running", "Running"),
                            ("completed", "Completed"),
                            ("failed", "Failed"),
                        ],
                        default="running",
                        max_length=20,
                    ),
                ),
                (
                    "stage",
                    models.CharField(
                        choices=[
                            ("starting", "Starting"),
                            ("writing", "Writing"),
                            ("images", "Generating images"),
                            ("saving", "Saving images"),
                            ("completed", "Completed"),
                            ("failed", "Failed"),
                        ],
                        default="starting",
                        max_length=20,
                    ),
                ),
                ("percent", models.PositiveSmallIntegerField(default=5)),
                (
                    "message",
                    models.CharField(
                        default="Preparing your brief...",
                        max_length=255,
                    ),
                ),
                ("llm_model", models.CharField(blank=True, max_length=120)),
                ("image_model", models.CharField(blank=True, max_length=120)),
                ("paragraphs_generated", models.PositiveIntegerField(default=0)),
                ("images_generated", models.PositiveIntegerField(default=0)),
                ("images_total", models.PositiveIntegerField(default=0)),
                ("images_saved", models.PositiveIntegerField(default=0)),
                ("redirect_url", models.CharField(blank=True, max_length=500)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
        ),
    ]
