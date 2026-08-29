from django.db import models
from django.contrib.auth.models import User

class Task(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    student = models.ForeignKey(User, related_name='tasks', on_delete=models.CASCADE)
    deadline = models.DateTimeField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.title} - {self.student.username}'

class Document(models.Model):
    task = models.ForeignKey(Task, related_name='documents', on_delete=models.CASCADE, null=True, blank=True)
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to='documents/')
    student = models.ForeignKey(User, related_name='uploaded_documents', on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)

class DraftUpload(models.Model):
    task = models.ForeignKey(Task, related_name='drafts', on_delete=models.CASCADE)
    file = models.FileField(upload_to='drafts/')
    uploaded_by = models.ForeignKey(User, related_name='draft_uploads', on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    version = models.PositiveIntegerField(default=1)

class Feedback(models.Model):
    draft = models.ForeignKey(DraftUpload, related_name='feedbacks', on_delete=models.CASCADE)
    supervisor = models.ForeignKey(User, related_name='feedbacks', on_delete=models.CASCADE)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

class ActivityLog(models.Model):
    ACTION_CHOICES = (
        ('created', 'Created'),
        ('updated', 'Updated'),
        ('submitted', 'Submitted'),
    )
    user = models.ForeignKey(User, related_name='activities', on_delete=models.CASCADE)
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f'{self.user.username} {self.action} - {self.created_at}'

class ResearchGroup(models.Model):
    name = models.CharField(max_length=255)
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_groups')
    members = models.ManyToManyField(User, related_name='research_groups')
    supervisor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='supervised_groups')
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, default='forming') # forming, pending_supervisor, active

    def __str__(self):
        return self.name

class GroupInvite(models.Model):
    group = models.ForeignKey(ResearchGroup, on_delete=models.CASCADE, related_name='invites')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_group_invites')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_group_invites')
    expires_at = models.DateTimeField()
    status = models.CharField(max_length=50, default='pending') # pending, accepted, rejected, expired
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.sender.username} invites {self.receiver.username} to {self.group.name}'

class ProjectPlan(models.Model):
    group = models.OneToOneField(ResearchGroup, on_delete=models.CASCADE, related_name='plan')
    supervisor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='given_plans')
    message = models.TextField(default="Dear Students, complete the tasks according to the milestones.")
    num_milestones = models.PositiveIntegerField()
    days_per_milestone = models.PositiveIntegerField(default=0)
    seconds_per_milestone = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Plan for {self.group.name}"

class Milestone(models.Model):
    plan = models.ForeignKey(ProjectPlan, on_delete=models.CASCADE, related_name='milestones')
    milestone_number = models.PositiveIntegerField()
    start_date = models.DateTimeField()
    deadline = models.DateTimeField()
    is_approved = models.BooleanField(default=False, verbose_name="Approved by Supervisor")

    def __str__(self):
        return f"{self.plan.group.name} - Milestone {self.milestone_number}"

class MilestoneSubmission(models.Model):
    milestone = models.OneToOneField(Milestone, on_delete=models.CASCADE, related_name='submission')
    submitted_by = models.ForeignKey(User, on_delete=models.CASCADE)
    file = models.FileField(upload_to='milestone_submissions/', null=True, blank=True)
    link = models.URLField(max_length=500, null=True, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Submission for {self.milestone}"

class MilestoneComment(models.Model):
    milestone = models.ForeignKey(Milestone, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment by {self.author.username} on {self.milestone}"
