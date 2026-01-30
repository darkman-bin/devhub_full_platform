from django.contrib import admin
from .models import (
    Profile, Follow, Tag, Post, PostLike, Bookmark,
    Comment, Community, CommunityMembership,
    CommunityMessage, Conversation, DirectMessage, Notification
)

admin.site.register(Profile)
admin.site.register(Follow)
admin.site.register(Tag)
admin.site.register(Post)
admin.site.register(PostLike)
admin.site.register(Bookmark)
admin.site.register(Comment)
admin.site.register(Community)
admin.site.register(CommunityMembership)
admin.site.register(CommunityMessage)
admin.site.register(Conversation)
admin.site.register(DirectMessage)
admin.site.register(Notification)
