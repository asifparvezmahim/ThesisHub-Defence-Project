from django.db import models
from django.contrib.auth.models import User

class Profile(models.Model):
    USER_TYPE_CHOICES = (
        ('admin', 'Admin'),
        ('supervisor', 'Supervisor'),
        ('student', 'Student'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    user_type = models.CharField(max_length=20, choices=USER_TYPE_CHOICES, default='student')
    
    # Profile Info
    full_name = models.CharField(max_length=100, null=True, blank=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    institute = models.CharField(max_length=200, null=True, blank=True)
    
    # Extra Profile Info for Supervisors
    course_area = models.CharField(max_length=200, null=True, blank=True)
    thesis_area = models.CharField(max_length=200, null=True, blank=True)
    designation = models.CharField(max_length=100, null=True, blank=True)
    
    skills = models.TextField(null=True, blank=True)
    github_link = models.URLField(max_length=255, null=True, blank=True)
    linkedin_link = models.URLField(max_length=255, null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} - {self.user_type}"

class SupervisorRequest(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    )
    student = models.ForeignKey(User, related_name='sent_requests', on_delete=models.CASCADE)
    supervisor = models.ForeignKey(User, related_name='received_requests', on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    message = models.TextField(null=True, blank=True)
    cv = models.FileField(upload_to='cvs/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'supervisor')

    def __str__(self):
        return f"{self.student.username} -> {self.supervisor.username} ({self.status})"
