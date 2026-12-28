import logging
import random
from datetime import datetime, timedelta

from django.conf import settings
from django.core.management import BaseCommand
from django.db.models import Q

from posts.models.post import Post

log = logging.getLogger(__name__)


DELTA_DAYS = 5
MIN_POST_AGE_DAYS = 200


class Command(BaseCommand):
    help = "Move up one good old post on main page"

    def handle(self, *args, **options):
        now = datetime.utcnow()
        days_since_launch_date = (now - settings.LAUNCH_DATE).days
        random_day_in_the_past = random.randint(MIN_POST_AGE_DAYS, days_since_launch_date)

        eligible_posts = Post.visible_objects()\
            .exclude(type__in=[Post.TYPE_INTRO, Post.TYPE_WEEKLY_DIGEST])\
            .filter(Q(moderation_status=Post.MODERATION_APPROVED) | Q(upvotes__gte=settings.COMMUNITY_APPROVE_UPVOTES))

        random_good_post = eligible_posts.filter(
                published_at__gte=now - timedelta(days=random_day_in_the_past + DELTA_DAYS),
                published_at__lte=now - timedelta(days=random_day_in_the_past - DELTA_DAYS),
             )\
            .order_by("-upvotes")\
            .first()

        if random_good_post is None:
            random_good_post = eligible_posts.filter(
                published_at__lte=now - timedelta(days=MIN_POST_AGE_DAYS),
            ).order_by("-upvotes").first()

        if random_good_post is None:
            self.stdout.write("No eligible old post to promote")
            return

        self.stdout.write(f"Promoting post '{random_good_post.title}'")

        random_good_post.last_activity_at = datetime.utcnow()
        random_good_post.save()

        self.stdout.write("Done 🥙")
