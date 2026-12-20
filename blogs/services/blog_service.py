from collections.abc import Callable
import time
import uuid

from ai_pipeline.pipeline.blog_pipeline import BlogPipeline
from ai_pipeline.models.blog_request import BlogRequest

from blogs.repositories.blog_repository import BlogRepository
from blogs.services.image_service import ImageService


class BlogService:
    """
    Handles blog generation.
    """

    def __init__(self):

        self.pipeline = BlogPipeline()

        self.image_service = ImageService()

        self.repository = BlogRepository()

    def generate_content(
        self,
        request: BlogRequest,
        user_id: str,
        generation_uuid,
        progress_callback: Callable[[str, dict[str, object]], None] | None = None,
    ):
        """
        Generate the complete AI blog (content + images),
        but DO NOT save it to the database.
        """

        blog = self.pipeline.generate(
            request,
            progress_callback=progress_callback,
        )

        blog = self.image_service.generate_images(
            blog=blog,
            user_id=user_id,
            generation_uuid=generation_uuid,
            progress_callback=progress_callback,
        )

        return blog

    def generate(
        self,
        request: BlogRequest,
        user_id: str,
        progress_callback: Callable[[str, dict[str, object]], None] | None = None,
    ):

        generation_uuid = uuid.uuid4()

        start = time.perf_counter()

        generated_blog = self.generate_content(
            request=request,
            user_id=user_id,
            generation_uuid=generation_uuid,
            progress_callback=progress_callback,
        )

        end = time.perf_counter()

        db_blog = self.repository.create_blog(
            blog=generated_blog,
            user_id=user_id,
            generation_uuid=generation_uuid,
        )

        db_blog.generation_time = round(
            end - start,
            2,
        )

        db_blog.save(
            update_fields=[
                "generation_time",
            ]
        )

        return db_blog