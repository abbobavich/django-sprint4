from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .models import Category, Post

POSTS_ON_INDEX = 5


def published_posts(posts=Post.objects):
    """Видимые посты: дата не в будущем, пост и категория опубликованы."""
    return posts.select_related(
        'author', 'category', 'location'
    ).filter(
        pub_date__lte=timezone.now(),
        is_published=True,
        category__is_published=True,
    )


def index(request):
    return render(
        request,
        'blog/index.html',
        {'post_list': published_posts()[:POSTS_ON_INDEX]},
    )


def post_detail(request, post_id):
    return render(
        request,
        'blog/detail.html',
        {'post': get_object_or_404(published_posts(), pk=post_id)},
    )


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True,
    )
    return render(
        request,
        'blog/category.html',
        {
            'category': category,
            'post_list': published_posts(category.posts),
        },
    )
