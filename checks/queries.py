from django.contrib.auth.models import User
from django.db import connection, transaction
from django.test.utils import CaptureQueriesContext
from blogs.models import BlogPost

with transaction.atomic():
    user = User.objects.create_user("query_sample")
    for n in (1, 10, 50):
        user.posts.all().delete()
        BlogPost.objects.bulk_create([
            BlogPost(owner=user, title=str(i), text="sample") for i in range(n)
        ])
        rows = user.posts.all()
        counts = []
        for qs in (rows, rows.select_related("owner")):
            with CaptureQueriesContext(connection) as queries:
                names = [post.owner.username for post in qs]
            assert len(names) == n
            counts.append(len(queries))
        print(n, *counts)
    transaction.set_rollback(True)
