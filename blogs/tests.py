import uuid

from django.test import TestCase

from blogs.models import Blog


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
