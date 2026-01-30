from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    path("feed/", views.feed_view, name="feed"),
    path("explore/", views.explore_view, name="explore"),
    path("tag/<slug:slug>/", views.tag_view, name="tag"),

    path("post/new/", views.post_create, name="post_create"),
    path("post/<int:pk>/", views.post_detail, name="post_detail"),
    path("post/<int:pk>/edit/", views.post_edit, name="post_edit"),
    path("post/<int:pk>/delete/", views.post_delete, name="post_delete"),
    path("post/<int:pk>/like/", views.toggle_like, name="toggle_like"),
    path("post/<int:pk>/bookmark/", views.toggle_bookmark, name="toggle_bookmark"),

    path("u/<str:username>/", views.profile_view, name="profile"),
    path("u/<str:username>/edit/", views.profile_edit, name="profile_edit"),
    path("u/<str:username>/follow/", views.toggle_follow, name="toggle_follow"),

    path("communities/", views.communities_list, name="communities"),
    path("communities/new/", views.community_create, name="community_create"),
    path("c/<slug:slug>/", views.community_detail, name="community_detail"),
    path("c/<slug:slug>/join/", views.community_join, name="community_join"),
    path("c/<slug:slug>/leave/", views.community_leave, name="community_leave"),
    path("c/<slug:slug>/members/", views.community_manage_members, name="community_manage_members"),

    path("messages/", views.inbox_view, name="inbox"),
    path("messages/start/<str:username>/", views.start_conversation, name="start_conversation"),
    path("messages/<int:pk>/", views.conversation_view, name="conversation"),

    path("notifications/", views.notifications_view, name="notifications"),
    path("notifications/readall/", views.notifications_read_all, name="notifications_read_all"),
]
