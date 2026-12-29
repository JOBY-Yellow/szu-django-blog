from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_safe, require_http_methods

from .forms import PostForm
from .models import BlogPost


@require_safe
def home(request):
    posts = BlogPost.objects.select_related("owner")
    return render(request, "home.html", {"posts": posts})


@require_http_methods(["GET", "POST"])
def signup(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = UserCreationForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        login(request, form.save())
        return redirect("home")
    return render(request, "form.html", {"form": form, "heading": "注册"})


@login_required
@require_http_methods(["GET", "POST"])
def write(request, pk=None):
    post = None
    if pk is not None:
        post = get_object_or_404(BlogPost, pk=pk)
        # Check both GET and POST before binding the form.
        if post.owner_id != request.user.pk:
            raise PermissionDenied
    form = PostForm(request.POST if request.method == "POST" else None, instance=post)
    if form.is_valid():
        saved = form.save(commit=False)
        saved.owner = request.user
        saved.save()
        messages.success(request, "修改已保存" if post else "文章已发布")
        return redirect("home")
    return render(request, "form.html", {
        "form": form, "heading": "编辑文章" if post else "写文章",
        "action": "保存修改" if post else "发布文章",
    })
