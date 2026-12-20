from django.conf import settings
from django.shortcuts import render
from blogs.models import Blog

from core.decorators import login_required


@login_required
def dashboard_view(request):
    blogs = (
        Blog.objects.filter(
            user_id=request.user["id"],
            is_deleted=False,
        )
        .prefetch_related("chapters")
    )
    blogs_created = blogs.count()
    draft_blogs = blogs.filter(status="draft").count()
    published_blogs = blogs.filter(status="published").count()
    images_generated = 0

    for blog in blogs:
        for section in (blog.hero, blog.conclusion):
            if (
                isinstance(section, dict)
                and isinstance(section.get("image"), dict)
                and section["image"].get("path")
            ):
                images_generated += 1
        images_generated += sum(
            1
            for chapter in blog.chapters.all()
            if isinstance(chapter.image, dict) and chapter.image.get("path")
        )

    context = {
        "email": request.email,
        "user_id": request.user_id,
        "blogs_created": blogs_created,
        "draft_blogs": draft_blogs,
        "published_blogs": published_blogs,
        "images_generated": images_generated,
        "total_blogs": blogs_created,
        "total_images": images_generated,
        "recent_blogs": blogs.order_by("-created_at")[:6],
        "storage_used": "Calculating...",
        "SUPABASE_URL": settings.SUPABASE_URL,
        "SUPABASE_ANON_KEY": settings.SUPABASE_ANON_KEY,
    }
    return render(
        request,
        "blogs/dashboard.html",
        context
    )