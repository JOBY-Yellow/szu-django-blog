from datetime import timedelta
from unittest.mock import patch

from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from .models import BlogPost


class BlogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user("lin")
        cls.other = User.objects.create_user("chen")
        cls.post = BlogPost.objects.create(owner=cls.author, title="雨后", text="石板路湿了。")
        cls.edit = reverse("edit", args=[cls.post.pk])
        cls.data = {"title": "雨后的荔枝林", "text": "新正文", "owner": cls.other.pk}

    def test_public_chronology_and_ties(self):
        for name in ("先写", "同刻"):
            item = BlogPost.objects.create(owner=self.other, title=name, text="公开")
            BlogPost.objects.filter(pk=item.pk).update(
                date_added=self.post.date_added - timedelta(days=1))
        response = self.client.get("/")
        self.assertContains(response, "石板路湿了。")
        self.assertNotContains(response, self.edit)
        self.assertEqual([p.title for p in response.context["posts"]], ["先写", "同刻", "雨后"])

    def test_single_query_for_feed_and_authors(self):
        BlogPost.objects.create(owner=self.other, title="二", text="公开")
        with self.assertNumQueries(1):
            self.assertContains(self.client.get("/"), "@chen")

    def test_empty_feed(self):
        BlogPost.objects.all().delete()
        self.assertContains(self.client.get("/"), "还没有文章")

    def test_guest_cannot_write(self):
        for path in (reverse("new"), self.edit):
            for send in (self.client.get, self.client.post):
                self.assertRedirects(send(path), "/accounts/login/?next=" + path)
        self.assertEqual(BlogPost.objects.count(), 1)

    def test_signup_logout_login(self):
        password = "Local-Test-Example-82"
        r = self.client.post(reverse("signup"), {
            "username": "newreader", "password1": password, "password2": password})
        self.assertRedirects(r, "/")
        self.assertContains(self.client.get("/"), "@newreader")
        self.assertRedirects(self.client.post(reverse("logout")), "/")
        self.assertRedirects(self.client.post(reverse("login"), {
            "username": "newreader", "password": password}), "/")

    def test_create_ignores_forged_owner(self):
        self.client.force_login(self.author)
        self.assertRedirects(self.client.post(reverse("new"), self.data), "/")
        self.assertEqual(BlogPost.objects.get(text="新正文").owner, self.author)

    def test_edit_preserves_author_and_date(self):
        self.client.force_login(self.author)
        self.assertContains(self.client.get(self.edit), "石板路湿了。")
        self.assertRedirects(self.client.post(self.edit, self.data), "/")
        saved = BlogPost.objects.get()
        self.assertEqual((saved.owner, saved.date_added), (self.author, self.post.date_added))
        self.assertEqual((saved.title, saved.text), ("雨后的荔枝林", "新正文"))

    @patch("blogs.views.PostForm")
    def test_nonowner_rejected_before_form(self, form):
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get("/"), self.edit)
        self.assertEqual(self.client.get(self.edit).status_code, 403)
        self.assertEqual(self.client.post(self.edit, self.data).status_code, 403)
        form.assert_not_called()
        self.post.refresh_from_db()
        self.assertEqual((self.post.title, self.post.text), ("雨后", "石板路湿了。"))

    def test_missing_post(self):
        self.client.force_login(self.author)
        self.assertEqual(self.client.get(reverse("edit", args=[999])).status_code, 404)

    def test_blank_and_oversize(self):
        self.client.force_login(self.author)
        for field, value in (("title", " "), ("text", " "), ("title", "字" * 121),
                             ("text", "字" * 10001)):
            r = self.client.post(self.edit, {**self.data, field: value})
            self.assertIn(field, r.context["form"].errors)
        self.assertEqual(BlogPost.objects.get().title, "雨后")

    def test_escaped_text(self):
        BlogPost.objects.update(text="<script>alert(1)</script>")
        self.assertContains(self.client.get("/"), "&lt;script&gt;")

    def test_missing_csrf(self):
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.author)
        self.assertEqual(c.post(self.edit, self.data).status_code, 403)
        self.assertEqual(BlogPost.objects.get().title, "雨后")

    def test_admin_add_and_ownership(self):
        admin = User.objects.create_superuser("editor")
        self.client.force_login(admin)
        for title in ("清晨", "窗边"):
            r = self.client.post(reverse("admin:blogs_blogpost_add"),
                                 {**self.data, "title": title, "_save": "保存"})
            self.assertEqual(r.status_code, 302)
        self.assertEqual(admin.posts.count(), 2)
        self.assertEqual(LogEntry.objects.filter(action_flag=1).count(), 2)
        change = reverse("admin:blogs_blogpost_change", args=[self.post.pk])
        self.assertEqual(self.client.post(change, self.data).status_code, 403)

    def test_demo_repeat(self):
        from django.core.management import call_command

        BlogPost.objects.all().delete()
        call_command("seed_demo")
        call_command("seed_demo")
        self.assertEqual(BlogPost.objects.count(), 2)
        self.assertFalse(BlogPost.objects.filter(owner__is_active=True).exists())
