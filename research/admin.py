from django.contrib import admin
from .models import Task, Document, DraftUpload, Feedback, ActivityLog

admin.site.register(Task)
admin.site.register(Document)
admin.site.register(DraftUpload)
admin.site.register(Feedback)
admin.site.register(ActivityLog)
