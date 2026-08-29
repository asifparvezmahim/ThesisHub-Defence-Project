from .models import Notification

def notifications_processor(request):
    if request.user.is_authenticated:
        unread_notifications = Notification.objects.filter(user=request.user, is_read=False)
        unread_count = unread_notifications.count()
        return {
            'global_unread_notifications': unread_notifications,
            'global_unread_count': unread_count
        }
    return {
        'global_unread_notifications': [],
        'global_unread_count': 0
    }
