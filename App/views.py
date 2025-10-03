from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.urls import reverse
from django.contrib.auth.models import User
from .models import Task

# REST framework imports
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework import status
from .serializers import TaskSerializer

# ---------- Web Views (templates) ----------

def login_view(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            auth_login(request, user)
            return redirect('dashboard') 
        messages.error(request, "Invalid credentials")
    return render(request, 'login.html')

def logout_view(request):
    auth_logout(request)
    return redirect('home')

def home(request):
    return render(request, 'home.html')

@login_required
def dashboard(request):
    user = request.user
    if user.is_superuser:
        total_users = User.objects.count()
        total_tasks = Task.objects.count()
        return render(request, 'dashboard.html', {'total_users':total_users,'total_tasks':total_tasks})
    elif user.is_staff:
        # Admin: show tasks assigned to admin's users — for simplicity admin sees all tasks (or you can manage relation)
        tasks = Task.objects.filter(assigned_to__is_staff=False)  # sample rule: admin manages non-admin users
        return render(request, 'dashboard.html', {'tasks':tasks})
    else:
        tasks = Task.objects.filter(assigned_to=user)
        return render(request, 'dashboard.html', {'tasks':tasks})

@login_required
def tasks_view(request):
    user = request.user
    if user.is_superuser:
        tasks = Task.objects.all()
    elif user.is_staff:
        tasks = Task.objects.filter(assigned_to__is_staff=False)
    else:
        tasks = Task.objects.filter(assigned_to=user)
    return render(request, 'tasks.html', {'tasks': tasks})

@login_required
def task_detail(request, pk):
    task = get_object_or_404(Task, pk=pk)
    # permission: user can only view their tasks (or admins/superadmin)
    if not (request.user.is_superuser or request.user.is_staff or task.assigned_to == request.user):
        messages.error(request, "Not authorized")
        return redirect('tasks')

    if request.method == "POST":
        # update status and require report/hours when marking completed
        status_val = request.POST.get('status')
        report = request.POST.get('completion_report', '').strip()
        worked_hours = request.POST.get('worked_hours', '').strip()
        task.status = status_val
        if status_val == Task.STATUS_COMPLETED:
            if not report or not worked_hours:
                messages.error(request, "Completion report and worked hours are required when completing a task.")
                return redirect('task_detail', pk=pk)
            task.completion_report = report
            try:
                task.worked_hours = float(worked_hours)
            except:
                messages.error(request, "Invalid worked hours value")
                return redirect('task_detail', pk=pk)
        task.save()
        messages.success(request, "Task updated")
        return redirect('tasks')

    return render(request, 'task_detail.html', {'task': task})

# SuperAdmin-only user management view (simple)
@login_required
@user_passes_test(lambda u: u.is_superuser)
def manage_users(request):
    users = User.objects.exclude(pk=request.user.pk)
    return render(request, 'manage_users.html', {'users': users})

@login_required
@user_passes_test(lambda u: u.is_superuser)
def reports_view(request):
    return render(request, "reports.html")
def reports_view(request):
    completed_tasks = Task.objects.filter(status=Task.STATUS_COMPLETED)
    return render(request, 'reports.html', {'tasks': completed_tasks})

# ---------- API Views ----------

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_get_tasks(request):
    # GET /api/tasks/ -> tasks assigned to logged-in user; admin/superadmin can pass ?all=true to view more
    user = request.user
    if user.is_superuser:
        queryset = Task.objects.all()
    elif user.is_staff:
        # admin: tasks of their assigned users (for simplicity we show non-admin users' tasks)
        queryset = Task.objects.filter(assigned_to__is_staff=False)
    else:
        queryset = Task.objects.filter(assigned_to=user)
    serializer = TaskSerializer(queryset, many=True)
    return Response(serializer.data)

@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def api_update_task(request, pk):
    user = request.user
    try:
        # ensure user can update the task: they must be assigned_to or be admin/superadmin (admins only for their users)
        task = Task.objects.get(pk=pk)
    except Task.DoesNotExist:
        return Response({'detail':'Not found'}, status=status.HTTP_404_NOT_FOUND)

    # permission check:
    if not (user.is_superuser or user.is_staff or task.assigned_to == user):
        return Response({'detail':'Forbidden'}, status=status.HTTP_403_FORBIDDEN)

    data_status = request.data.get('status', task.status)
    task.status = data_status
    if data_status == Task.STATUS_COMPLETED:
        completion_report = request.data.get('completion_report')
        worked_hours = request.data.get('worked_hours')
        if completion_report is None or worked_hours is None:
            return Response({'detail':'completion_report and worked_hours are required when completing a task.'}, status=status.HTTP_400_BAD_REQUEST)
        task.completion_report = completion_report
        try:
            task.worked_hours = float(worked_hours)
        except:
            return Response({'detail':'worked_hours must be numeric.'}, status=status.HTTP_400_BAD_REQUEST)
    task.save()
    return Response(TaskSerializer(task).data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_get_task_report(request, pk):
    # Admins and superadmins can view report for a completed task
    user = request.user
    try:
        task = Task.objects.get(pk=pk)
    except Task.DoesNotExist:
        return Response({'detail':'Not found'}, status=status.HTTP_404_NOT_FOUND)

    if task.status != Task.STATUS_COMPLETED:
        return Response({'detail':'Task not completed yet.'}, status=status.HTTP_400_BAD_REQUEST)

    if not (user.is_superuser or user.is_staff):
        return Response({'detail':'Forbidden'}, status=status.HTTP_403_FORBIDDEN)

    serializer = TaskSerializer(task)
    return Response(serializer.data)