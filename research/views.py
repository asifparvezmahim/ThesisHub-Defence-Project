from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from .models import ResearchGroup, GroupInvite, ProjectPlan, Milestone, MilestoneSubmission, MilestoneComment
from authentication.models import Profile, SupervisorRequest
from django.contrib.auth.models import User
from django.contrib import messages
from datetime import timedelta

def home(request):
    return render(request, 'research/home.html')

@login_required
def create_group(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        if name:
            group = ResearchGroup.objects.create(name=name, creator=request.user)
            group.members.add(request.user)
            messages.success(request, 'Research group created!')
            return redirect('group_detail', group_id=group.id)
    return render(request, 'research/create_group.html')

@login_required
def group_detail(request, group_id):
    group = get_object_or_404(ResearchGroup, id=group_id)
    invites = group.invites.filter(status='pending')
    
    # Check expired
    for inv in invites:
        if timezone.now() > inv.expires_at:
            inv.status = 'expired'
            inv.save()
            
    # Need to find the specific request made for THIS group.
    # We can filter by message containing the group name, or simply only show if group.status is not 'forming'
    sup_request = None
    if group.status in ['pending_supervisor', 'active']:
        # To be safe, try to get the request explicitly created for this group
        msg = f'Group "{group.name}" is requesting your supervision.'
        sup_request = SupervisorRequest.objects.filter(student=group.creator, message=msg).last()
        
    context = {
        'group': group,
        'invites': group.invites.filter(status='pending'),
        'is_member': request.user in group.members.all(),
        'sup_request': sup_request,
        'has_plan': hasattr(group, 'plan')
    }
    return render(request, 'research/group_detail.html', context)

@login_required
def search_students(request):
    query = request.GET.get('q', '')
    students = Profile.objects.filter(user_type='student', user__username__icontains=query).exclude(user=request.user)
    data = [{'id': s.user.id, 'username': s.user.username} for s in students]
    return JsonResponse({'students': data})

@login_required
def search_supervisors(request):
    query = request.GET.get('q', '')
    supervisors = Profile.objects.filter(user_type='supervisor', user__username__icontains=query)
    data = [{'id': s.user.id, 'username': s.user.username} for s in supervisors]
    return JsonResponse({'supervisors': data})

@login_required
def send_invite(request, group_id):
    group = get_object_or_404(ResearchGroup, id=group_id)
    if request.method == 'POST' and request.user == group.creator:
        receiver_id = request.POST.get('receiver_id')
        minutes = int(request.POST.get('minutes', 60))
        receiver = get_object_or_404(User, id=receiver_id)
        
        expires_at = timezone.now() + timedelta(minutes=minutes)
        GroupInvite.objects.create(
            group=group,
            sender=request.user,
            receiver=receiver,
            expires_at=expires_at
        )
        messages.success(request, f'Invite sent to {receiver.username}!')
    return redirect('group_detail', group_id=group.id)

@login_required
def handle_invite(request, invite_id, action):
    invite = get_object_or_404(GroupInvite, id=invite_id, receiver=request.user)
    if timezone.now() > invite.expires_at:
        invite.status = 'expired'
        invite.save()
        messages.error(request, 'This invite has expired.')
    elif invite.status == 'pending':
        if action == 'accept':
            invite.status = 'accepted'
            invite.group.members.add(request.user)
            messages.success(request, 'You joined the group!')
        elif action == 'reject':
            invite.status = 'rejected'
            messages.info(request, 'You rejected the group invite.')
        invite.save()
    return redirect('dashboard')

@login_required
def request_supervisor(request, group_id):
    group = get_object_or_404(ResearchGroup, id=group_id)
    if request.method == 'POST' and request.user == group.creator:
        supervisor_id = request.POST.get('supervisor_id')
        cv_file = request.FILES.get('cv')
        supervisor = get_object_or_404(User, id=supervisor_id)
        
        existing_request = SupervisorRequest.objects.filter(student=group.creator, supervisor=supervisor).first()
        if existing_request:
            messages.error(request, "You are already under this supervisor")
        else:
            SupervisorRequest.objects.create(
                student=group.creator,
                supervisor=supervisor,
                message=f'From the group {group.name}, {group.creator.username} gives you a request to be their supervisor',
                cv=cv_file
            )
            group.supervisor = supervisor
            group.status = 'pending_supervisor'
            group.save()
            messages.success(request, 'Request is sent to the supervisor')
    return redirect('group_detail', group_id=group.id)

@login_required
def create_plan(request, group_id):
    group = get_object_or_404(ResearchGroup, id=group_id)
    # Check if user is the supervisor
    if getattr(request.user, 'profile', None) and request.user.profile.user_type == 'supervisor' and group.supervisor == request.user:
        if request.method == 'POST':
            num_milestones = int(request.POST.get('num_milestones', 0))
            days_per_milestone = int(request.POST.get('days_per_milestone', 0))
            seconds_per_milestone = int(request.POST.get('seconds_per_milestone', 0))
            message = request.POST.get('message', 'Dear Students, complete the tasks with the provided milestones.')

            if num_milestones > 0 and (days_per_milestone > 0 or seconds_per_milestone > 0):
                # If plan already exists we might want to delete it or update, let's just create or overwrite
                if hasattr(group, 'plan'):
                    group.plan.delete()
                
                plan = ProjectPlan.objects.create(
                    group=group,
                    supervisor=request.user,
                    message=message,
                    num_milestones=num_milestones,
                    days_per_milestone=days_per_milestone,
                    seconds_per_milestone=seconds_per_milestone
                )
                start_date = timezone.now()
                total_seconds_per_milestone = (days_per_milestone * 86400) + seconds_per_milestone

                for i in range(1, num_milestones + 1):
                    Milestone.objects.create(
                        plan=plan,
                        milestone_number=i,
                        start_date=start_date + timedelta(seconds=(i-1)*total_seconds_per_milestone),
                        deadline=start_date + timedelta(seconds=i*total_seconds_per_milestone)
                    )
                messages.success(request, 'Plan notice created successfully.')
                return redirect('group_detail', group_id=group.id)
        return render(request, 'research/create_plan.html', {'group': group})
    else:
        messages.error(request, "Only the active supervisor can create a plan.")
        return redirect('group_detail', group_id=group.id)

@login_required
def plan_detail(request, group_id):
    group = get_object_or_404(ResearchGroup, id=group_id)
    plan = getattr(group, 'plan', None)
    if not plan:
        messages.info(request, "No plan notice created yet.")
        return redirect('group_detail', group_id=group.id)
    
    if request.method == 'POST' and request.user in group.members.all():
        milestone_id = request.POST.get('milestone_id')
        milestone = get_object_or_404(Milestone, id=milestone_id, plan=plan)
        
        if timezone.now() >= milestone.start_date:
            file = request.FILES.get('file')
            link = request.POST.get('link')
            
            # Check if submission already exists
            if hasattr(milestone, 'submission'):
                messages.error(request, "Submission already exists for this milestone.")
            else:
                MilestoneSubmission.objects.create(
                    milestone=milestone,
                    submitted_by=request.user,
                    file=file,
                    link=link
                )
                messages.success(request, "Submitted successfully.")
        else:
            messages.error(request, "Cannot submit before the start date.")
            
        return redirect('plan_detail', group_id=group.id)

    return render(request, 'research/plan_detail.html', {'group': group, 'plan': plan, 'now': timezone.now()})

@login_required
def add_milestone_comment(request, group_id, milestone_id):
    if request.method == 'POST':
        group = get_object_or_404(ResearchGroup, id=group_id)
        milestone = get_object_or_404(Milestone, id=milestone_id, plan__group=group)
        
        # Check permissions: supervisor or group member
        if request.user == group.supervisor or request.user in group.members.all():
            text = request.POST.get('text')
            if text:
                MilestoneComment.objects.create(
                    milestone=milestone,
                    author=request.user,
                    text=text
                )
                messages.success(request, "Comment added successfully.")
            else:
                messages.error(request, "Comment cannot be empty.")
        else:
            messages.error(request, "You don't have permission to comment on this milestone.")
            
    return redirect('plan_detail', group_id=group_id)

@login_required
def approve_milestone(request, group_id, milestone_id):
    group = get_object_or_404(ResearchGroup, id=group_id)
    if request.user == group.supervisor:
        milestone = get_object_or_404(Milestone, id=milestone_id, plan__group=group)
        milestone.is_approved = True
        milestone.save()
        
        # Check if all milestones are approved
        if not milestone.plan.milestones.filter(is_approved=False).exists():
            group.status = 'completed'
            group.save()
            messages.success(request, "All milestones have been OK'd. The research is now fully completed!")
        else:
            messages.success(request, f"Milestone {milestone.milestone_number} marked as OK.")
    else:
        messages.error(request, "Only the supervisor can approve milestones.")
    return redirect('plan_detail', group_id=group.id)

