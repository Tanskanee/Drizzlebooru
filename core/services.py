from . import repository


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