from django.db import models
from django.contrib.auth.models import User
import os

class ChatMessage(models.Model):
    sender = models.ForeignKey(User, related_name='sent_messages', on_delete=models.CASCADE)
    receiver = models.ForeignKey(User, related_name='received_messages', on_delete=models.CASCADE)
    message = models.TextField(blank=True, null=True)
    attachment = models.FileField(upload_to='chat_attachments/', blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.sender} -> {self.receiver} @ {self.timestamp}"

    @property
    def filename(self):
        return os.path.basename(self.attachment.name) if self.attachment else ""

    @property
    def is_image(self):
        if not self.attachment:
            return False
        return self.attachment.name.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp'))

    @property
    def is_pdf(self):
        if not self.attachment:
            return False
        return self.attachment.name.lower().endswith('.pdf')

    @property
    def is_word(self):
        if not self.attachment:
            return False
        return self.attachment.name.lower().endswith(('.doc', '.docx'))

    @property
    def is_audio(self):
        if not self.attachment:
            return False
        return self.attachment.name.lower().endswith(('.mp3', '.ogg', '.wav', '.webm', '.m4a'))
