from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, UpdateView

from .forms import CommentForm, PostForm, UserForm
from .models import Category, Comment, Post

User = get_user_model()

POSTS_ON_PAGE = 10


def get_related(posts=Post.objects):
    return posts.select_related('author', 'category', 'location')


def count_comments(posts):
    return posts.annotate(
        comment_count=Count('comments')
    ).order_by('-pub_date')


def published_posts(posts=Post.objects):
    return get_related(posts).filter(
        pub_date__lte=timezone.now(),
        is_published=True,
        category__is_published=True,
    )


def get_visible_post(user, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author != user:
        post = get_object_or_404(published_posts(), pk=post_id)
    return post


def get_page(request, posts):
    paginator = Paginator(posts, POSTS_ON_PAGE)
    return paginator.get_page(request.GET.get('page'))


def index(request):
    return render(
        request,
        'blog/index.html',
        {'page_obj': get_page(request, count_comments(published_posts()))},
    )


def post_detail(request, post_id):
    post = get_visible_post(request.user, post_id)
    return render(
        request,
        'blog/detail.html',
        {
            'post': post,
            'form': CommentForm(),
            'comments': post.comments.select_related('author'),
        },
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
            'page_obj': get_page(
                request,
                count_comments(published_posts(category.posts)),
            ),
        },
    )


def profile(request, username):
    profile = get_object_or_404(User, username=username)
    if profile == request.user:
        posts = get_related(profile.posts)
    else:
        posts = published_posts(profile.posts)
    return render(
        request,
        'blog/profile.html',
        {
            'profile': profile,
            'page_obj': get_page(request, count_comments(posts)),
        },
    )


@login_required
def edit_profile(request):
    form = UserForm(request.POST or None, instance=request.user)
    if form.is_valid():
        form.save()
        return redirect('blog:profile', request.user.username)
    return render(request, 'blog/user.html', {'form': form})


class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = 'blog/create.html'

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('blog:profile', args=(self.request.user.username,))


class PostMixin(LoginRequiredMixin):
    model = Post
    template_name = 'blog/create.html'
    pk_url_kwarg = 'post_id'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        post = get_object_or_404(Post, pk=kwargs['post_id'])
        if post.author != request.user:
            return redirect('blog:post_detail', post_id=post.id)
        return super().dispatch(request, *args, **kwargs)


class PostUpdateView(PostMixin, UpdateView):
    form_class = PostForm

    def get_success_url(self):
        return reverse('blog:post_detail', args=(self.object.id,))


class PostDeleteView(PostMixin, DeleteView):

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = PostForm(instance=self.object)
        return context

    def get_success_url(self):
        return reverse('blog:profile', args=(self.request.user.username,))


@login_required
def add_comment(request, post_id):
    post = get_visible_post(request.user, post_id)
    form = CommentForm(request.POST or None)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(
        request,
        'blog/detail.html',
        {
            'post': post,
            'form': form,
            'comments': post.comments.select_related('author'),
        },
    )


class CommentMixin(LoginRequiredMixin):
    model = Comment
    template_name = 'blog/comment.html'
    pk_url_kwarg = 'comment_id'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        comment = get_object_or_404(
            Comment,
            pk=kwargs['comment_id'],
            post_id=kwargs['post_id'],
        )
        if comment.author != request.user:
            return redirect('blog:post_detail', post_id=kwargs['post_id'])
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        return reverse('blog:post_detail', args=(self.kwargs['post_id'],))


class CommentUpdateView(CommentMixin, UpdateView):
    form_class = CommentForm


class CommentDeleteView(CommentMixin, DeleteView):
    pass
