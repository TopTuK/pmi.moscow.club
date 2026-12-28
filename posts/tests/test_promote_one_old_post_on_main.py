from datetime import datetime, timedelta
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase

from posts.models.post import Post
from users.models.user import User


class PromoteOneOldPostOnMainCommandTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(
            email="promote@xx.com",
            full_name="Promote User",
            membership_started_at=datetime.now() - timedelta(days=5),
            membership_expires_at=datetime.now() + timedelta(days=5),
            moderation_status=User.MODERATION_STATUS_APPROVED,
            slug="promote_user",
        )

    def _create_post(self, **kwargs):
        defaults = dict(
            author=self.user,
            type=Post.TYPE_POST,
            visibility=Post.VISIBILITY_EVERYWHERE,
            moderation_status=Post.MODERATION_APPROVED,
            text="test",
            upvotes=10,
        )
        defaults.update(kwargs)
        return Post.objects.create(**defaults)

    def test_empty_database_does_not_crash(self):
        out = StringIO()

        call_command("promote_one_old_post_on_main", stdout=out)

        self.assertIn("No eligible old post to promote", out.getvalue())

    def test_promotes_eligible_old_post(self):
        old_activity = datetime.utcnow() - timedelta(days=30)
        post = self._create_post(
            slug="old_good_post",
            title="Old Good Post",
            published_at=datetime.utcnow() - timedelta(days=250),
        )
        Post.objects.filter(id=post.id).update(last_activity_at=old_activity)

        call_command("promote_one_old_post_on_main", stdout=StringIO())

        post.refresh_from_db()
        self.assertGreater(post.last_activity_at, old_activity)

    def test_falls_back_when_random_window_is_empty(self):
        old_activity = datetime.utcnow() - timedelta(days=30)
        post = self._create_post(
            slug="fallback_old_post",
            title="Fallback Old Post",
            published_at=datetime.utcnow() - timedelta(days=400),
        )
        Post.objects.filter(id=post.id).update(last_activity_at=old_activity)

        with patch(
            "posts.management.commands.promote_one_old_post_on_main.random.randint",
            return_value=220,
        ):
            call_command("promote_one_old_post_on_main", stdout=StringIO())

        post.refresh_from_db()
        self.assertGreater(post.last_activity_at, old_activity)

    def test_recent_post_is_not_promoted(self):
        old_activity = datetime.utcnow() - timedelta(days=1)
        post = self._create_post(
            slug="recent_post",
            title="Recent Post",
            published_at=datetime.utcnow() - timedelta(hours=2),
        )
        Post.objects.filter(id=post.id).update(last_activity_at=old_activity)
        out = StringIO()

        call_command("promote_one_old_post_on_main", stdout=out)

        post.refresh_from_db()
        self.assertEqual(post.last_activity_at, old_activity)
        self.assertIn("No eligible old post to promote", out.getvalue())
