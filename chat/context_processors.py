from .models import ChatMessage

def chat_unread_count(request):
    if request.user.is_authenticated:
        count = ChatMessage.objects.filter(receiver=request.user, is_read=False).count()
        return {'unread_msg_count': count}
    return {'unread_msg_count': 0}
