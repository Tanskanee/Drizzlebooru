from .models import Post, Tag, db


def get_post(post_id):
    return db.session.get(Post, post_id)


def get_or_create_tag(name):
    tag = Tag.query.filter_by(name=name).first()

    if tag is None:
        tag = Tag(name=name)
        db.session.add(tag)

    return tag


def save_changes():
    db.session.commit()