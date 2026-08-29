from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from .models import ChatMessage
from django.db.models import Q
from notifications.models import Notification

@login_required
def chat_list(request):
    """Lists users that the current user has chatted with, showing the last message."""
    messages = ChatMessage.objects.filter(Q(sender=request.user) | Q(receiver=request.user)).order_by('-timestamp')
    partners_with_last_msg = {}
    
    for m in messages:
        partner = m.receiver if m.sender == request.user else m.sender
        if partner not in partners_with_last_msg:
            # Check if it was an attachment
            if m.attachment:
                if m.is_audio:
                    last_msg_snippet = f"🎤 Voice Message"
                else:
                    last_msg_snippet = f"📎 {m.filename}"
            elif m.message:
                last_msg_snippet = m.message[:30] + ('...' if len(m.message) > 30 else '')
            else:
                last_msg_snippet = "Sent a message"
            
            partners_with_last_msg[partner] = {
                'last_message': last_msg_snippet,
                'timestamp': m.timestamp,
                'is_read': m.is_read if m.receiver == request.user else True
            }
    
    return render(request, 'chat/chat_list.html', {'partners_with_last_msg': partners_with_last_msg})

@login_required
def conversation(request, username):
    """Shows the conversation with a specific user."""
    other_user = get_object_or_404(User, username=username)
    messages = ChatMessage.objects.filter(
        (Q(sender=request.user) & Q(receiver=other_user)) |
        (Q(sender=other_user) & Q(receiver=request.user))
    ).order_by('timestamp')
    
    # Mark messages as read
    ChatMessage.objects.filter(sender=other_user, receiver=request.user, is_read=False).update(is_read=True)
    
    if request.method == "POST":
        message_text = request.POST.get('message', '').strip()
        attachment = request.FILES.get('attachment')
        
        if message_text or attachment:
            msg = ChatMessage.objects.create(
                sender=request.user,
                receiver=other_user,
                message=message_text,
                attachment=attachment
            )
            
            # Send notification to receiver
            Notification.objects.create(
                user=other_user,
                message=f"New message from {request.user.username}",
                link=f"/chat/{request.user.username}/"
            )
            
            return redirect('conversation', username=username)

    return render(request, 'chat/conversation.html', {
        'other_user': other_user,
        'chat_messages': messages
    })
