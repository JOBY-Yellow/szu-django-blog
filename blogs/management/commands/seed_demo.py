from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from blogs.models import BlogPost


class Command(BaseCommand):
    help = "Populate an empty feed with two read-only sample profiles."

    @transaction.atomic
    def handle(self, *args, **options):
        if BlogPost.objects.exists():
            self.stdout.write("Feed already contains posts. Skipped.")
            return
        samples = [
            ("lake", "文山湖的清晨", "七点半，白鹭从栈道下钻出来。"),
            ("leaf", "雨后的荔枝林", "石板路湿了，树下落了一地红果。"),
        ]
        if User.objects.filter(username__in=[s[0] + "_demo" for s in samples]).exists():
            self.stdout.write("Demo usernames are taken. Skipped.")
            return
        for name, title, text in samples:
            owner = User.objects.create_user(name + "_demo", is_active=False)
            BlogPost.objects.create(owner=owner, title=title, text=text)
        self.stdout.write("Created two posts.")
