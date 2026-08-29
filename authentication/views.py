from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from .models import Profile, SupervisorRequest
from research.models import Task, ActivityLog, DraftUpload
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import timedelta

def register_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        user_type = request.POST.get('user_type', 'student')

        if not username or not password:
            messages.error(request, "Username and password are required.")
        elif password != confirm_password:
            messages.error(request, "Passwords do not match.")
        elif User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
        else:
            # Creation (Simple password as requested)
            user = User.objects.create_user(username=username, email=email, password=password)
            Profile.objects.create(user=user, user_type=user_type)
            messages.success(request, f"Welcome {username}! Account created. Please login.")
            return redirect('login')

    return render(request, 'authentication/register.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password.")

    return render(request, 'authentication/login.html')

def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('login')

from .models import Profile, SupervisorRequest

@login_required
def dashboard(request):
    try:
        profile = Profile.objects.get(user=request.user)
        # Auto-correct superusers who were assigned 'student'
        if request.user.is_superuser and profile.user_type != 'admin':
            profile.user_type = 'admin'
            profile.save()
    except Profile.DoesNotExist:
        user_type = 'admin' if request.user.is_superuser else 'student'
        profile = Profile.objects.create(user=request.user, user_type=user_type)
    
    context = {'profile': profile}
    
    if profile.user_type == 'admin':
        context['all_users'] = User.objects.all()
        from research.models import ResearchGroup, Task
        supervisors = Profile.objects.filter(user_type='supervisor')
        supervisor_data = []
        for sup in supervisors:
            # Get students under this supervisor via accepted requests
            accepted_requests = SupervisorRequest.objects.filter(supervisor=sup.user, status='accepted')
            students = [req.student for req in accepted_requests]
            
            # Also get students via active ResearchGroups just in case
            groups = ResearchGroup.objects.filter(supervisor=sup.user)
            for g in groups:
                 for m in g.members.all():
                     if m not in students:
                         students.append(m)
                         
            # Calculate thesis work completed (Using task completion as proxy for thesis work)
            tasks = Task.objects.filter(student__in=students)
            total_tasks = tasks.count()
            completed_tasks = tasks.filter(is_completed=True).count()
            progress = int((completed_tasks / total_tasks) * 100) if total_tasks > 0 else 0
            
            supervisor_data.append({
                'supervisor': sup.user,
                'students': students,
                'completed_tasks': completed_tasks,
                'total_tasks': total_tasks,
                'progress': progress,
                'active_groups': groups.count()
            })
            
        context['supervisor_data'] = supervisor_data
        template = 'authentication/admin_dashboard.html'
    elif profile.user_type == 'supervisor':
        from research.models import ResearchGroup, Task, ActivityLog
        # Supervised Groups
        s_groups = ResearchGroup.objects.filter(supervisor=request.user)
        for g in s_groups:
            g.has_plan = hasattr(g, 'plan')
        context['supervised_groups'] = s_groups
        # Students working under this supervisor (Accepted requests)
        context['working_students'] = SupervisorRequest.objects.filter(supervisor=request.user, status='accepted')
        # Incoming pending requests
        context['pending_requests'] = SupervisorRequest.objects.filter(supervisor=request.user, status='pending')
        # All students (to see their profiles)
        context['all_students'] = Profile.objects.filter(user_type='student')
        
        # Gather stats
        student_users = context['working_students'].values_list('student', flat=True)
        context['all_tasks'] = Task.objects.filter(student__in=student_users)
        
        completed = context['all_tasks'].filter(is_completed=True).count()
        total = context['all_tasks'].count()
        context['progress_percentage'] = int((completed / total) * 100) if total > 0 else 0
        context['completed_tasks'] = completed
        context['pending_tasks'] = total - completed
        
        # Timeline
        context['activities'] = ActivityLog.objects.filter(user__in=student_users).order_by('-created_at')[:20]
        
        # Flags / Notifications
        now = timezone.now()
        flags = []
        for stu in context['working_students']:
            student_user = stu.student
            
            # Missed deadlines
            missed_tasks = Task.objects.filter(student=student_user, is_completed=False, deadline__lt=now)
            for t in missed_tasks:
                flags.append({'student': student_user, 'type': 'Missed Deadline', 'msg': f"Missed deadline for task '{t.title}'"})
                
            # No activity for 7 days
            last_activity = ActivityLog.objects.filter(user=student_user).order_by('-created_at').first()
            if not last_activity or (now - last_activity.created_at) > timedelta(days=7):
                flags.append({'student': student_user, 'type': 'No Activity', 'msg': "No activity recorded for over 7 days."})
                
        context['flags'] = flags
        context['draft_uploads'] = DraftUpload.objects.filter(task__student__in=student_users).order_by('-uploaded_at')[:30]
        
        template = 'authentication/supervisor_dashboard.html'
    else:
        # Supervisors available to be requested
        context['supervisors'] = Profile.objects.filter(user_type='supervisor')
        # Current student's sent requests
        context['my_requests'] = SupervisorRequest.objects.filter(student=request.user)
        # Accepted supervisor (if any)
        context['my_supervisor'] = SupervisorRequest.objects.filter(student=request.user, status='accepted').first()
        template = 'authentication/student_dashboard.html'
    
    return render(request, template, context)

@login_required
def edit_profile(request):
    profile, created = Profile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        avatar = request.FILES.get('avatar')
        institute = request.POST.get('institute')
        skills = request.POST.get('skills')
        github_link = request.POST.get('github_link')
        linkedin_link = request.POST.get('linkedin_link')
        
        # New supervisor fields
        course_area = request.POST.get('course_area')
        thesis_area = request.POST.get('thesis_area')
        designation = request.POST.get('designation')

        if avatar:
            profile.avatar = avatar
        
        profile.full_name = full_name
        profile.institute = institute
        profile.skills = skills
        profile.github_link = github_link
        profile.linkedin_link = linkedin_link
        
        profile.course_area = course_area
        profile.thesis_area = thesis_area
        profile.designation = designation
        
        profile.save()

        messages.success(request, "Profile updated successfully!")
        return redirect('dashboard')

    return render(request, 'authentication/edit_profile.html', {'profile': profile})

from notifications.models import Notification

@login_required
def send_request(request, supervisor_id):
    supervisor = User.objects.get(id=supervisor_id)
    if request.user.profile.user_type != 'student':
        messages.error(request, "Only students can send requests.")
        return redirect('dashboard')
    
    if request.method == 'POST':
        cv = request.FILES.get('cv')
        if not cv:
            messages.error(request, "Please upload your CV to send a request.")
            return redirect('view_profile', username=supervisor.username)
            
        req, created = SupervisorRequest.objects.get_or_create(student=request.user, supervisor=supervisor)
        if created:
            req.cv = cv
            req.save()
            Notification.objects.create(
                user=supervisor,
                message=f"New supervision request with CV from {request.user.username}",
                link='/dashboard/'
            )
            messages.success(request, f"Request sent to {supervisor.username}!")
        else:
            messages.warning(request, "You have already sent a request to this supervisor.")
        
        return redirect('dashboard')
    
    return redirect('view_profile', username=supervisor.username)

@login_required
def handle_request(request, request_id, action):
    req = SupervisorRequest.objects.get(id=request_id, supervisor=request.user)
    if action == 'accept':
        req.status = 'accepted'
        
        # Check if it is a group request
        if req.message and 'From the group ' in req.message:
            from research.models import ResearchGroup
            import re
            match = re.search(r'From the group (.*?),', req.message)
            if match:
                grp_name = match.group(1).strip()
                grp = ResearchGroup.objects.filter(name=grp_name, creator=req.student).first()
                if grp:
                    grp.status = 'active'
                    grp.save()
                    
        Notification.objects.create(
            user=req.student,
            message=f"Supervisor {request.user.username} accepted your request!",
            link='/dashboard/'
        )
        messages.success(request, f"Accepted {req.student.username}'s request!")
    elif action == 'reject':
        req.status = 'rejected'
        Notification.objects.create(
            user=req.student,
            message=f"Supervisor {request.user.username} rejected your request.",
            link='/dashboard/'
        )
        messages.success(request, f"Rejected {req.student.username}'s request.")
    req.save()
    return redirect('dashboard')

@login_required
def view_profile(request, username):
    user_to_view = User.objects.get(username=username)
    profile_to_view = Profile.objects.get(user=user_to_view)
    
    # Check if a pending request exists between current user (supervisor) and viewed user (student)
    pending_request = None
    if request.user.profile.user_type == 'supervisor' and profile_to_view.user_type == 'student':
        pending_request = SupervisorRequest.objects.filter(
            student=user_to_view, 
            supervisor=request.user, 
            status='pending'
        ).first()
    
    return render(request, 'authentication/view_profile.html', {
        'view_user': user_to_view,
        'view_profile': profile_to_view,
        'pending_request': pending_request
    })
