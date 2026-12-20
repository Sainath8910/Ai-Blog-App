import uuid

from django.test import TestCase

from blogs.models import Blog, BlogChapter, GenerationProgress, Notification
from blogs.views import _create_generation_notification


class BlogAccessControlTests(TestCase):
    def setUp(self):
        self.owner_id = uuid.uuid4()
        self.other_user_id = uuid.uuid4()
        self.blog = Blog.objects.create(
            user_id=self.owner_id,
            topic="Private topic",
            title="Private blog",
            slug=f"private-blog-{self.owner_id}",
            description="Private content",
            category="Test",
            hero={},
            conclusion={},
        )

    def authenticate_as(self, user_id):
        session = self.client.session
        session["user"] = {
            "id": str(user_id),
            "email": "user@example.com",
        }
        session.save()

    def test_blog_detail_is_not_available_to_another_user(self):
        self.authenticate_as(self.other_user_id)

        response = self.client.get(f"/blogs/{self.blog.pk}/")

        self.assertEqual(response.status_code, 404)

    def test_exports_require_login_and_blog_ownership(self):
        paths = (
            f"/export/markdown/{self.blog.pk}/",
            f"/export/html/{self.blog.pk}/",
            f"/export/docx/{self.blog.pk}/",
        )

        for path in paths:
            with self.subTest(path=path):
                self.client.cookies.clear()
                response = self.client.get(path)
                self.assertEqual(response.status_code, 302)

        self.authenticate_as(self.other_user_id)

        for path in paths:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 404)

    def test_generation_progress_is_scoped_to_its_owner(self):
        progress = GenerationProgress.objects.create(user_id=self.owner_id)
        path = f"/blogs/generation/{progress.pk}/progress/"

        response = self.client.get(path)
        self.assertEqual(response.status_code, 401)

        self.authenticate_as(self.other_user_id)
        response = self.client.get(path)
        self.assertEqual(response.status_code, 404)

        self.authenticate_as(self.owner_id)
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "running")


    def test_deleted_blog_recovery_only_exposes_and_restores_owned_blogs(self):
        self.blog.is_deleted = True
        self.blog.save(update_fields=["is_deleted"])
        other_blog = Blog.objects.create(
            user_id=self.other_user_id,
            topic="Other private topic",
            title="Other private blog",
            slug=f"other-private-blog-{self.other_user_id}",
            description="Other private content",
            category="Test",
            hero={},
            conclusion={},
            is_deleted=True,
        )
        self.authenticate_as(self.owner_id)

        response = self.client.get("/blogs/deleted/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [blog.pk for blog in response.context["page_obj"]],
            [self.blog.pk],
        )

        response = self.client.post(f"/blogs/{other_blog.pk}/restore/")
        self.assertEqual(response.status_code, 404)
        other_blog.refresh_from_db()
        self.assertTrue(other_blog.is_deleted)

        response = self.client.post(f"/blogs/{self.blog.pk}/restore/")
        self.assertEqual(response.status_code, 200)
        self.blog.refresh_from_db()
        self.assertFalse(self.blog.is_deleted)

    def test_blog_editor_renders_rich_chapter_fields(self):
        chapter = BlogChapter.objects.create(
            blog=self.blog,
            order=1,
            purpose="Example",
            title="Example chapter",
            examples=[{"title": "Sample", "description": "A useful example"}],
        )
        self.authenticate_as(self.owner_id)

        response = self.client.get(f"/blogs/{self.blog.pk}/edit/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["edit_data"]["chapters"][0]["examples"],
            [{"title": "Sample", "description": "A useful example"}],
        )

    def test_blog_update_saves_rich_content_fields(self):
        chapter = BlogChapter.objects.create(
            blog=self.blog,
            order=1,
            purpose="Example",
            title="Example chapter",
        )
        self.authenticate_as(self.owner_id)

        response = self.client.post(
            f"/blogs/{self.blog.pk}/update/",
            data={
                "title": "Updated title",
                "description": "Updated description",
                "category": "Updated",
                "language": "English",
                "tone": "Professional",
                "target_audience": "Readers",
                "status": "draft",
                "keywords": ["sample"],
                "tags": ["updated"],
                "key_takeaways": ["A takeaway"],
                "resources": {"official_docs": ["https://example.com"]},
                "chapters": [
                    {
                        "id": chapter.pk,
                        "title": "Updated chapter",
                        "paragraphs": ["Updated paragraph"],
                        "bullet_points": ["Updated point"],
                        "examples": [{"title": "Sample", "description": "Details"}],
                    }
                ],
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.blog.refresh_from_db()
        chapter.refresh_from_db()
        self.assertEqual(self.blog.keywords, ["sample"])
        self.assertEqual(self.blog.resources, {"official_docs": ["https://example.com"]})
        self.assertEqual(
            chapter.examples,
            [{"title": "Sample", "description": "Details"}],
        )

    def test_dashboard_metrics_are_complete_and_user_scoped(self):
        self.blog.hero = {"image": {"path": "hero.png"}}
        self.blog.conclusion = {"image": {"path": "conclusion.png"}}
        self.blog.save(update_fields=["hero", "conclusion"])
        BlogChapter.objects.create(
            blog=self.blog,
            order=1,
            purpose="Example",
            title="Owned chapter",
            image={"path": "chapter.png"},
        )
        Blog.objects.create(
            user_id=self.other_user_id,
            topic="Other topic",
            title="Other blog",
            slug=f"other-blog-{self.other_user_id}",
            description="Other content",
            category="Test",
            hero={"image": {"path": "other-hero.png"}},
            conclusion={},
        )
        self.authenticate_as(self.owner_id)

        for path in ("/blogs/", "/dashboard/"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.context["total_blogs"], 1)
                self.assertEqual(response.context["total_images"], 3)


    def test_authenticated_generation_library_and_detail_pages_render(self):
        BlogChapter.objects.create(
            blog=self.blog,
            order=1,
            purpose="Example",
            title="Example chapter",
            examples=[{"title": "Sample", "description": "A useful example"}],
            quotes=[{"text": "A useful quote", "author": "Writer"}],
        )
        self.authenticate_as(self.owner_id)

        for path in (
            "/blogs/generate/",
            "/blogs/my/",
            f"/blogs/{self.blog.pk}/",
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)


class NotificationAccessTests(TestCase):
    def setUp(self):
        self.owner_id = uuid.uuid4()
        self.other_user_id = uuid.uuid4()
        self.owner_notification = Notification.objects.create(
            user_id=self.owner_id,
            notification_type="generation_success",
            title="Your blog is ready",
            message="A blog is ready to read.",
            url="/blogs/1/",
        )
        self.other_notification = Notification.objects.create(
            user_id=self.other_user_id,
            notification_type="generation_failure",
            title="Blog generation failed",
            message="Please try again.",
            url="/blogs/generate/",
        )

    def authenticate_as(self, user_id):
        session = self.client.session
        session["user"] = {
            "id": str(user_id),
            "email": "user@example.com",
        }
        session.save()

    def test_notification_list_only_returns_current_users_notifications(self):
        response = self.client.get("/blogs/notifications/")
        self.assertEqual(response.status_code, 401)

        self.authenticate_as(self.owner_id)
        response = self.client.get("/blogs/notifications/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["unread_count"], 1)
        self.assertEqual(
            [item["id"] for item in response.json()["notifications"]],
            [str(self.owner_notification.pk)],
        )

    def test_notification_actions_only_mark_current_users_notifications(self):
        self.authenticate_as(self.owner_id)
        response = self.client.post(
            "/blogs/notifications/actions/",
            data={"id": str(self.other_notification.pk)},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)

        response = self.client.post(
            "/blogs/notifications/actions/",
            data={"id": str(self.owner_notification.pk)},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.owner_notification.refresh_from_db()
        self.assertIsNotNone(self.owner_notification.read_at)

        response = self.client.post(
            "/blogs/notifications/actions/",
            data={"mark_all": True},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["unread_count"], 0)
        self.other_notification.refresh_from_db()
        self.assertIsNone(self.other_notification.read_at)

    def test_generation_notifications_include_the_owned_blog_link(self):
        blog = Blog.objects.create(
            user_id=self.owner_id,
            topic="Completed topic",
            title="Completed blog",
            slug=f"completed-blog-{self.owner_id}",
            description="Completed content",
            category="Test",
            hero={},
            conclusion={},
        )

        _create_generation_notification(self.owner_id, blog=blog)
        _create_generation_notification(self.owner_id)
        notification = Notification.objects.get(
            user_id=self.owner_id,
            notification_type="generation_success",
            message="Completed blog is ready to read.",
        )
        failure = Notification.objects.get(
            user_id=self.owner_id,
            notification_type="generation_failure",
        )

        self.assertEqual(notification.title, "Your blog is ready")
        self.assertEqual(notification.url, f"/blogs/{blog.pk}/")
        self.assertEqual(failure.url, "/blogs/generate/")
