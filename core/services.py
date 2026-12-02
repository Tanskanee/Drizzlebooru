from . import repository
from sqlalchemy import func, select
from core.models import db, Post, Tag

class PostNotFoundError(Exception):
    pass


class PermissionDeniedError(Exception):
    pass


def replace_post_tags(post_id, tags_input, user_id, is_admin):
    post = repository.get_post(post_id)

    if post is None:
        raise PostNotFoundError

    if post.user_id != user_id and not is_admin:
        raise PermissionDeniedError

    post.tags.clear()
    skipped_tags = []
    added_tag_names = set()

    for tag_name in tags_input.replace(",", " ").split():
        if len(tag_name) > 50:
            skipped_tags.append(tag_name)
            continue

        if tag_name in added_tag_names:
            continue

        post.tags.append(repository.get_or_create_tag(tag_name))
        added_tag_names.add(tag_name)

    repository.save_changes()
    return skipped_tags

def get_tag_counts(posts, limit=30):
    """Tags used by the given posts, as (name, total_post_count) pairs, most used first."""
    post_ids = [post.id for post in posts]
    if not post_ids:
        return []

    # Which tags appear on the posts currently shown...
    tags_in_view = select(Tag.id).join(Tag.posts).where(Post.id.in_(post_ids))

    # ...and how many posts in the whole gallery use each of them.
    rows = (
        db.session.query(Tag.name, func.count(Post.id))
        .join(Tag.posts)
        .filter(Tag.id.in_(tags_in_view))
        .group_by(Tag.id, Tag.name)
        .order_by(func.count(Post.id).desc(), Tag.name)
        .limit(limit)
        .all()
    )
    return [(name, count) for name, count in rows]