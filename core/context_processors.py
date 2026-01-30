from .models import Notification, DirectMessage, Conversation

def nav_counts(request):
    if not request.user.is_authenticated:
        return {"nav_unread_notifications": 0, "nav_unread_messages": 0}

    unread_notifications = Notification.objects.filter(user=request.user, is_read=False).count()

    # unread messages: messages not sent by user and not read
    convos = Conversation.objects.for_user(request.user)
    unread_messages = DirectMessage.objects.filter(conversation__in=convos, is_read=False).exclude(sender=request.user).count()

    return {
        "nav_unread_notifications": unread_notifications,
        "nav_unread_messages": unread_messages,
    }
