from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import JsonResponse, HttpResponseForbidden, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import (
    RegisterForm, ProfileForm, PostForm, CommentForm,
    CommunityForm, DirectMessageForm, CommunityMessageForm
)
from .models import (
    Profile, Follow, Tag, Post, PostLike, Bookmark, Comment,
    Community, CommunityMembership, CommunityMessage,
    Conversation, DirectMessage, Notification
)

User = get_user_model()

def _is_member(user, community: Community) -> bool:
    if not user.is_authenticated:
        return False
    return CommunityMembership.objects.filter(community=community, user=user, status="approved").exists()

def home(request):
    if request.user.is_authenticated:
        return redirect("feed")
    return render(request, "home.html")

def register_view(request):
    if request.user.is_authenticated:
        return redirect("feed")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "تم إنشاء الحساب بنجاح ✅")
        return redirect("feed")
    return render(request, "auth/register.html", {"form": form})

def login_view(request):
    if request.user.is_authenticated:
        return redirect("feed")
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        return redirect(request.GET.get("next") or "feed")
    return render(request, "auth/login.html", {"form": form})

def logout_view(request):
    logout(request)
    return redirect("home")

def feed_view(request):
    qs = Post.objects.select_related("author").prefetch_related("tags").all()

    if request.user.is_authenticated:
        following_ids = list(
            Follow.objects.filter(follower=request.user).values_list("following_id", flat=True)
        )
        # community posts the user can see
        member_community_ids = list(
            CommunityMembership.objects.filter(user=request.user, status="approved").values_list("community_id", flat=True)
        )
        qs = qs.filter(
            Q(community__isnull=True) | Q(community_id__in=member_community_ids)
        ).filter(
            Q(author=request.user) | Q(author_id__in=following_ids) | Q(community__isnull=True)
        )
    else:
        qs = qs.filter(community__isnull=True)

    posts = qs.annotate(
        like_count=Count("likes", distinct=True),
        comment_count=Count("comments", distinct=True),
    )[:50]

    liked_ids = set()
    bookmarked_ids = set()
    if request.user.is_authenticated:
        liked_ids = set(PostLike.objects.filter(user=request.user, post__in=posts).values_list("post_id", flat=True))
        bookmarked_ids = set(Bookmark.objects.filter(user=request.user, post__in=posts).values_list("post_id", flat=True))

    trending_tags = Tag.objects.annotate(pc=Count("posts")).order_by("-pc")[:12]

    return render(request, "feed.html", {
        "posts": posts,
        "liked_ids": liked_ids,
        "bookmarked_ids": bookmarked_ids,
        "trending_tags": trending_tags,
    })

def explore_view(request):
    qs = Post.objects.select_related("author").prefetch_related("tags").all()
    if not request.user.is_authenticated:
        qs = qs.filter(community__isnull=True)

    q = (request.GET.get("q") or "").strip()
    kind = (request.GET.get("kind") or "").strip()
    difficulty = (request.GET.get("difficulty") or "").strip()

    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(body__icontains=q) | Q(code__icontains=q) | Q(author__username__icontains=q))
    if kind in {"text","code","tutorial","question"}:
        qs = qs.filter(kind=kind)
    if difficulty in {"beginner","intermediate","advanced"}:
        qs = qs.filter(difficulty=difficulty)

    posts = qs.annotate(like_count=Count("likes"), comment_count=Count("comments")).order_by("-created_at")[:80]
    trending_tags = Tag.objects.annotate(pc=Count("posts")).order_by("-pc")[:20]
    return render(request, "explore.html", {
        "posts": posts,
        "q": q,
        "kind": kind,
        "difficulty": difficulty,
        "trending_tags": trending_tags,
    })

def tag_view(request, slug):
    tag = get_object_or_404(Tag, slug=slug)
    posts = tag.posts.select_related("author").prefetch_related("tags").filter(community__isnull=True)[:100]
    return render(request, "tag.html", {"tag": tag, "posts": posts})

@login_required
def post_create(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user

        # community access check
        if post.community and not _is_member(request.user, post.community):
            messages.error(request, "لا يمكنك النشر داخل هذا المجتمع قبل الانضمام.")
            return redirect("community_detail", slug=post.community.slug)

        post.save()

        tags_csv = (form.cleaned_data.get("tags_csv") or "").strip()
        if tags_csv:
            tags = []
            for raw in tags_csv.split(","):
                name = raw.strip().lower()
                if not name:
                    continue
                tag_obj, _ = Tag.objects.get_or_create(name=name)
                tags.append(tag_obj)
            post.tags.set(tags)

        messages.success(request, "تم نشر المنشور ✅")
        return redirect("post_detail", pk=post.pk)

    return render(request, "post/create.html", {"form": form})

def _assert_can_view_post(request, post: Post):
    if post.community_id and not _is_member(request.user, post.community):
        # private or member-only posts
        raise Http404()

def post_detail(request, pk):
    post = get_object_or_404(Post.objects.select_related("author", "community").prefetch_related("tags"), pk=pk)
    _assert_can_view_post(request, post)

    comments = post.comments.select_related("author").all()
    form = CommentForm(request.POST or None)

    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect("login")
        if form.is_valid():
            Comment.objects.create(
                post=post,
                author=request.user,
                body=form.cleaned_data["body"],
            )
            # notify author
            if post.author != request.user:
                Notification.objects.create(user=post.author, actor=request.user, verb="commented", post=post)
            return redirect("post_detail", pk=post.pk)

    liked = False
    bookmarked = False
    if request.user.is_authenticated:
        liked = PostLike.objects.filter(user=request.user, post=post).exists()
        bookmarked = Bookmark.objects.filter(user=request.user, post=post).exists()

    return render(request, "post/detail.html", {
        "post": post,
        "comments": comments,
        "form": form,
        "liked": liked,
        "bookmarked": bookmarked,
        "like_count": post.likes.count(),
        "bookmark_count": post.bookmarked_by.count(),
    })

@login_required
def post_edit(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if post.author != request.user:
        return HttpResponseForbidden("Not allowed")
    form = PostForm(request.POST or None, request.FILES or None, instance=post)
    if request.method == "POST" and form.is_valid():
        post = form.save()
        tags_csv = (form.cleaned_data.get("tags_csv") or "").strip()
        if tags_csv:
            tags = []
            for raw in tags_csv.split(","):
                name = raw.strip().lower()
                if not name:
                    continue
                tag_obj, _ = Tag.objects.get_or_create(name=name)
                tags.append(tag_obj)
            post.tags.set(tags)
        messages.success(request, "تم تحديث المنشور ✅")
        return redirect("post_detail", pk=post.pk)
    return render(request, "post/edit.html", {"form": form, "post": post})

@login_required
def post_delete(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if post.author != request.user:
        return HttpResponseForbidden("Not allowed")
    if request.method == "POST":
        post.delete()
        messages.success(request, "تم حذف المنشور.")
        return redirect("feed")
    return render(request, "post/delete.html", {"post": post})

@login_required
@require_POST
def toggle_like(request, pk):
    post = get_object_or_404(Post, pk=pk)
    _assert_can_view_post(request, post)

    obj = PostLike.objects.filter(user=request.user, post=post).first()
    if obj:
        obj.delete()
        liked = False
    else:
        PostLike.objects.create(user=request.user, post=post)
        liked = True
        if post.author != request.user:
            Notification.objects.create(user=post.author, actor=request.user, verb="liked", post=post)

    return JsonResponse({"liked": liked, "like_count": post.likes.count()})

@login_required
@require_POST
def toggle_bookmark(request, pk):
    post = get_object_or_404(Post, pk=pk)
    _assert_can_view_post(request, post)

    obj = Bookmark.objects.filter(user=request.user, post=post).first()
    if obj:
        obj.delete()
        bookmarked = False
    else:
        Bookmark.objects.create(user=request.user, post=post)
        bookmarked = True

    return JsonResponse({"bookmarked": bookmarked})

def profile_view(request, username):
    user = get_object_or_404(User, username=username)
    profile, _ = Profile.objects.get_or_create(user=user)

    is_following = False
    if request.user.is_authenticated and request.user != user:
        is_following = Follow.objects.filter(follower=request.user, following=user).exists()

    posts = Post.objects.filter(author=user, community__isnull=True).prefetch_related("tags")[:50]
    followers_count = Follow.objects.filter(following=user).count()
    following_count = Follow.objects.filter(follower=user).count()

    return render(request, "profile/detail.html", {
        "profile_user": user,
        "profile": profile,
        "is_following": is_following,
        "posts": posts,
        "followers_count": followers_count,
        "following_count": following_count,
    })

@login_required
def profile_edit(request, username):
    if request.user.username != username:
        return HttpResponseForbidden("Not allowed")
    profile, _ = Profile.objects.get_or_create(user=request.user)
    form = ProfileForm(request.POST or None, request.FILES or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "تم حفظ التعديلات ✅")
        return redirect("profile", username=request.user.username)
    return render(request, "profile/edit.html", {"form": form})

@login_required
@require_POST
def toggle_follow(request, username):
    target = get_object_or_404(User, username=username)
    if target == request.user:
        return JsonResponse({"ok": False, "error": "cannot_follow_self"}, status=400)

    rel = Follow.objects.filter(follower=request.user, following=target).first()
    if rel:
        rel.delete()
        following = False
    else:
        Follow.objects.create(follower=request.user, following=target)
        following = True
        Notification.objects.create(user=target, actor=request.user, verb="followed")

    return JsonResponse({"following": following})

def communities_list(request):
    communities = Community.objects.all().order_by("-created_at")[:100]
    memberships = {}
    if request.user.is_authenticated:
        memberships = {
            m.community_id: m for m in CommunityMembership.objects.filter(user=request.user)
        }
    return render(request, "communities/list.html", {"communities": communities, "memberships": memberships})

@login_required
def community_create(request):
    form = CommunityForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        c = form.save(commit=False)
        c.owner = request.user
        c.save()
        # owner membership
        CommunityMembership.objects.get_or_create(community=c, user=request.user, defaults={"role": "owner", "status": "approved"})
        messages.success(request, "تم إنشاء المجتمع ✅")
        return redirect("community_detail", slug=c.slug)
    return render(request, "communities/create.html", {"form": form})

def community_detail(request, slug):
    community = get_object_or_404(Community, slug=slug)
    membership = None
    if request.user.is_authenticated:
        membership = CommunityMembership.objects.filter(community=community, user=request.user).first()

    can_view = (community.is_private is False) or (membership and membership.status == "approved") or (request.user == community.owner)

    # posts visible only to members if private, otherwise visible to all
    posts = community.posts.select_related("author").prefetch_related("tags").all()[:80] if can_view else []

    # chat
    chat_form = CommunityMessageForm(request.POST or None)
    if request.method == "POST" and request.POST.get("_chat") == "1":
        if not request.user.is_authenticated:
            return redirect("login")
        if not (membership and membership.status == "approved"):
            messages.error(request, "يجب الانضمام للمجتمع قبل المشاركة في الدردشة.")
            return redirect("community_detail", slug=community.slug)
        if chat_form.is_valid():
            CommunityMessage.objects.create(community=community, sender=request.user, body=chat_form.cleaned_data["body"])
            return redirect("community_detail", slug=community.slug)

    chat_messages = community.chat_messages.select_related("sender").all()[:50] if can_view else []

    return render(request, "communities/detail.html", {
        "community": community,
        "membership": membership,
        "can_view": can_view,
        "posts": posts,
        "chat_messages": chat_messages,
        "chat_form": chat_form,
    })

@login_required
def community_join(request, slug):
    community = get_object_or_404(Community, slug=slug)
    if CommunityMembership.objects.filter(community=community, user=request.user).exists():
        return redirect("community_detail", slug=slug)

    status = "pending" if community.is_private else "approved"
    CommunityMembership.objects.create(community=community, user=request.user, role="member", status=status)
    messages.success(request, "تم إرسال طلب الانضمام ✅" if status == "pending" else "تم الانضمام ✅")
    return redirect("community_detail", slug=slug)

@login_required
def community_leave(request, slug):
    community = get_object_or_404(Community, slug=slug)
    m = CommunityMembership.objects.filter(community=community, user=request.user).first()
    if not m:
        return redirect("community_detail", slug=slug)
    if m.role == "owner":
        messages.error(request, "لا يمكن للمالك مغادرة المجتمع.")
        return redirect("community_detail", slug=slug)
    m.delete()
    messages.success(request, "تمت المغادرة.")
    return redirect("communities")

@login_required
def community_manage_members(request, slug):
    community = get_object_or_404(Community, slug=slug)
    m = CommunityMembership.objects.filter(community=community, user=request.user).first()
    if not m or m.role not in {"owner","admin"}:
        return HttpResponseForbidden("Not allowed")

    if request.method == "POST":
        member_id = request.POST.get("member_id")
        action = request.POST.get("action")
        membership = CommunityMembership.objects.filter(id=member_id, community=community).first()
        if membership:
            if action == "approve":
                membership.status = "approved"
                membership.save()
            elif action == "remove":
                if membership.role == "owner":
                    messages.error(request, "لا يمكن حذف المالك.")
                else:
                    membership.delete()

    pending = CommunityMembership.objects.filter(community=community, status="pending").select_related("user")
    approved = CommunityMembership.objects.filter(community=community, status="approved").select_related("user")
    return render(request, "communities/manage_members.html", {
        "community": community,
        "pending": pending,
        "approved": approved,
    })

@login_required
def inbox_view(request):
    convos = Conversation.objects.for_user(request.user).order_by("-updated_at")
    items = []
    for c in convos:
        other = c.other(request.user)
        last = c.messages.order_by("-created_at").first()
        unread = c.messages.filter(is_read=False).exclude(sender=request.user).count()
        items.append({"convo": c, "other": other, "last": last, "unread": unread})
    return render(request, "messaging/inbox.html", {"items": items})

@login_required
def start_conversation(request, username):
    other = get_object_or_404(User, username=username)
    if other == request.user:
        return redirect("inbox")
    convo = Conversation.get_or_create_between(request.user, other)
    return redirect("conversation", pk=convo.pk)

@login_required
def conversation_view(request, pk):
    convo = get_object_or_404(Conversation, pk=pk)
    if request.user not in (convo.user1, convo.user2):
        return HttpResponseForbidden("Not allowed")

    other = convo.other(request.user)

    # mark received messages as read
    DirectMessage.objects.filter(conversation=convo, is_read=False).exclude(sender=request.user).update(is_read=True)

    form = DirectMessageForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        msg = form.save(commit=False)
        msg.conversation = convo
        msg.sender = request.user
        msg.save()
        convo.save()  # update updated_at
        if other != request.user:
            Notification.objects.create(user=other, actor=request.user, verb="messaged")
        return redirect("conversation", pk=convo.pk)

    msgs = convo.messages.select_related("sender").all()
    return render(request, "messaging/thread.html", {"convo": convo, "other": other, "messages": msgs, "form": form})

@login_required
def notifications_view(request):
    notifs = Notification.objects.filter(user=request.user).select_related("actor", "post")[:200]
    return render(request, "notifications/list.html", {"notifications": notifs})

@login_required
def notifications_read_all(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return redirect("notifications")
