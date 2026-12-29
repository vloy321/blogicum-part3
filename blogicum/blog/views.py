from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now
from django.views.decorators.http import require_POST

from core.constants import POSTS_BY_PAGE
from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post, User


def visible_posts(posts, owner=None):
    condition = Q(archived_at__isnull=True, is_published=True,
                  category__is_published=True,
                  pub_date__lte=now())
    if owner and owner.is_authenticated:
        condition |= Q(author=owner)
    return posts.filter(condition).select_related(
        'author', 'category', 'location'
    ).annotate(comment_count=Count('comments')).order_by(*Post._meta.ordering)


def paginate(request, posts):
    return Paginator(posts, POSTS_BY_PAGE).get_page(request.GET.get('page'))


def feed(request, template, queryset, **context):
    context['page_obj'] = paginate(request, queryset)
    return render(request, 'blog/' + template, context)


def index(request):
    return feed(request, 'index.html', visible_posts(Post.objects.all()))


def category_posts(request, category_slug):
    category = get_object_or_404(Category, slug=category_slug, is_published=True)
    return feed(request, 'category.html',
                visible_posts(category.posts.all()), category=category)


def profile(request, username):
    author = get_object_or_404(User, username=username)
    count = archived_posts(author).count() if author == request.user else 0
    return feed(request, 'profile.html',
                visible_posts(Post.objects.all(), request.user).filter(
                    author=author, archived_at__isnull=True
                ), profile=author, archive_count=count)


def archived_posts(user):
    return Post.objects.filter(author=user, archived_at__isnull=False)


@login_required
def archive(request):
    posts = archived_posts(request.user).select_related('category').order_by(
        '-archived_at', '-pk'
    )
    page = paginate(request, posts)
    return render(request, 'blog/archive.html', {'page_obj': page})


@login_required
@require_POST
def archive_post(request, post_id, restore=False):
    post = get_object_or_404(Post, pk=post_id, author=request.user)
    if restore:
        Post.objects.filter(pk=post.pk).update(archived_at=None)
        return redirect('blog:post_detail', post.pk)
    Post.objects.filter(pk=post.pk, archived_at__isnull=True).update(
        archived_at=now()
    )
    return redirect('blog:archive')


@login_required
def edit_profile(request):
    form = ProfileForm(request.POST if request.method == 'POST' else None,
                       instance=request.user)
    if form.is_valid():
        return redirect('blog:profile', form.save().username)
    return render(request, 'blog/user.html', {'form': form})


def post_detail(request, post_id, form=None):
    post = get_object_or_404(Post, pk=post_id)
    if post.author_id != request.user.pk:
        post = get_object_or_404(
            visible_posts(Post.objects.all()), pk=post_id
        )
    return render(request, 'blog/detail.html', {
        'post': post, 'form': form if form is not None else CommentForm(),
        'comments': post.comments.select_related('author'),
    })


@login_required
def save_post(request, post_id=None):
    post = None
    if post_id is not None:
        post = get_object_or_404(Post, pk=post_id)
        if post.author_id != request.user.pk:
            return redirect('blog:post_detail', post_id)
    form = PostForm(request.POST or None,
                    request.FILES or None, instance=post)
    if form.is_valid():
        form.instance.author = request.user
        form.save()
        if post is not None:
            return redirect('blog:post_detail', post_id)
        return redirect('blog:profile', request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id, author=request.user)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', request.user.username)
    return render(request, 'blog/create.html', {'post': post})


@login_required
@require_POST
def add_comment(request, post_id):
    post = get_object_or_404(visible_posts(Post.objects.all(), request.user), pk=post_id)
    form = CommentForm(request.POST)
    if not form.is_valid():
        return post_detail(request, post_id, form)
    form.instance.author = request.user
    form.instance.post = post
    form.save()
    return redirect('blog:post_detail', post_id)


@login_required
def change_comment(request, post_id, comment_id, delete=False):
    get_object_or_404(visible_posts(Post.objects.all(), request.user), pk=post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post_id=post_id,
                                author=request.user)
    if delete:
        if request.method == 'POST':
            comment.delete()
            return redirect('blog:post_detail', post_id)
        return render(request, 'blog/comment.html', {'comment': comment})
    form = CommentForm(request.POST if request.method == 'POST' else None,
                       instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id)
    return render(request, 'blog/comment.html',
                  {'form': form, 'comment': comment})
