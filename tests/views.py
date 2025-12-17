from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
import json
from datetime import timedelta

from .models import *
from .forms import *

from django.contrib.auth.models import User
from django.contrib.auth.models import Group
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import get_object_or_404

from django.db.models import Count, Avg, Max, Min, Q

def is_admin(user):
    return hasattr(user, 'userprofile') and user.userprofile.role == 'admin'

def is_creator(user):
    return hasattr(user, 'userprofile') and user.userprofile.role == 'creator'

def is_student(user):
    return hasattr(user, 'userprofile') and user.userprofile.role == 'student'

def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'tests/index.html')

from django.contrib.auth.models import Group

def register_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Сіз сәтті тіркелдіңіз!')
            return redirect('dashboard')
    else:
        form = CustomUserCreationForm()
    
    groups = Group.objects.all()
    
    return render(request, 'tests/auth/register.html', {
        'form': form,
        'groups': groups
    })

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, 'Қош келдіңіз!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Қате логин немесе пароль')
    
    return render(request, 'tests/auth/login.html')

@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'Сіз жүйеден шықтыңыз')
    return redirect('home')

@login_required
def dashboard(request):
    user_profile, created = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={'role': 'student', 'dark_mode': False}
    )

    if request.user.is_superuser and user_profile.role != 'admin':
        user_profile.role = 'admin'
        user_profile.save()
    
    role = user_profile.role or 'student'
    
    if role == 'admin':
        from django.db.models import Count, Q
        from datetime import datetime, timedelta
        
        total_users = User.objects.count()
        total_groups = Group.objects.count()
        total_tests = Test.objects.count()
        total_results = TestResult.objects.count()
        
        role_distribution = UserProfile.objects.values('role').annotate(
            count=Count('id')
        ).order_by('role')
        
        thirty_days_ago = datetime.now() - timedelta(days=30)
        registration_data = []
        for i in range(30):
            date = thirty_days_ago + timedelta(days=i)
            count = User.objects.filter(
                date_joined__date=date.date()
            ).count()
            registration_data.append({
                'date': date.strftime('%d.%m'),
                'count': count
            })
        
        test_stats = {
            'total': total_tests,
            'active': Test.objects.filter(is_active=True).count(),
            'closed': Test.objects.filter(test_type='closed').count(),
            'open': Test.objects.filter(test_type='open').count(),
        }
        
        week_ago = datetime.now() - timedelta(days=7)
        daily_results = []
        for i in range(7):
            date = week_ago + timedelta(days=i)
            count = TestResult.objects.filter(
                completed_at__date=date.date()
            ).count()
            daily_results.append({
                'date': date.strftime('%d.%m'),
                'count': count
            })
        
        context = {
            'total_users': total_users,
            'total_groups': total_groups,
            'total_tests': total_tests,
            'total_results': total_results,
            'role_distribution': list(role_distribution),
            'registration_data': registration_data,
            'test_stats': test_stats,
            'daily_results': daily_results,
            'week_dates': [item['date'] for item in daily_results],
            'week_counts': [item['count'] for item in daily_results],
            'reg_dates': [item['date'] for item in registration_data],
            'reg_counts': [item['count'] for item in registration_data],
        }
        return render(request, 'tests/admin/dashboard.html', context)
    
    elif role == 'creator':
        my_tests = Test.objects.filter(creator=request.user)
        context = {
            'my_tests': my_tests,
            'total_tests': my_tests.count(),
            'active_tests': my_tests.filter(is_active=True).count(),
        }
        return render(request, 'tests/creator/dashboard.html', context)
    
    elif role == 'student':
        group = user_profile.group
        
        available_tests = Test.objects.filter(
            is_active=True
        )
        
        if group:
            available_tests = available_tests.filter(group=group)
        
        completed_test_ids = TestResult.objects.filter(
            student=request.user
        ).values_list('test_id', flat=True)
        
        available_tests = available_tests.exclude(id__in=completed_test_ids)
        
        completed_tests = TestResult.objects.filter(student=request.user)
        
        avg_score = completed_tests.aggregate(Avg('score'))['score__avg'] or 0
        
        context = {
            'available_tests': available_tests,
            'completed_tests': completed_tests,
            'average_score': avg_score,
        }
        return render(request, 'tests/student/dashboard.html', context)
    
    else:
        messages.warning(request, 'Рөліңіз анықталмады, студент ретінде көрсетілуде')
        context = {
            'available_tests': Test.objects.none(),
            'completed_tests': TestResult.objects.none(),
            'average_score': 0,
        }
        return render(request, 'tests/student/dashboard.html', context)
    
@login_required
def toggle_theme(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_profile = request.user.userprofile
            user_profile.dark_mode = data.get('dark_mode', False)
            user_profile.save()
            return JsonResponse({'status': 'success'})
        except:
            return JsonResponse({'status': 'error'})
    return JsonResponse({'status': 'error'})

@login_required
@user_passes_test(is_admin)
def admin_groups(request):
    if request.method == 'POST':
        group_name = request.POST.get('group_name')
        if group_name:
            Group.objects.create(name=group_name)
            messages.success(request, 'Группа сәтті құрылды')
    
    groups = Group.objects.all().annotate(
        user_count=Count('user'),
        test_count=Count('test')
    )
    
    return render(request, 'tests/admin/groups.html', {'groups': groups})

@login_required
@user_passes_test(is_creator)
def create_test(request):
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            group_id = data.get('group')
            if not group_id:
                return JsonResponse({
                    'success': False,
                    'message': 'Группа таңдаңыз!'
                })
            
            try:
                group = Group.objects.get(id=group_id)
            except Group.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'message': 'Группа табылмады!'
                })
            
            test = Test.objects.create(
                title=data.get('title', 'Жаңа тест'),
                description=data.get('description', ''),
                creator=request.user,
                group=group,
                test_type=data.get('test_type', 'closed'),
                duration_minutes=int(data.get('duration_minutes', 30)),
                is_active=data.get('is_active', True)
            )
            
            questions = data.get('questions', [])
            for i, q_data in enumerate(questions):
                question = Question.objects.create(
                    test=test,
                    text=q_data.get('text', ''),
                    order=i
                )
                
                if test.test_type == 'closed':
                    answers = q_data.get('answers', [])
                    for a_data in answers:
                        Answer.objects.create(
                            question=question,
                            text=a_data.get('text', ''),
                            is_correct=a_data.get('is_correct', False)
                        )
            
            return JsonResponse({
                'success': True,
                'message': 'Тест сәтті құрылды!',
                'test_id': str(test.id),
                'redirect_url': '/creator/tests/'
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Қате: {str(e)}'
            })

    user_groups = request.user.groups.all()
    
    if not user_groups.exists():
        user_groups = Group.objects.all()
    
    return render(request, 'tests/creator/create_test.html', {
        'groups': user_groups
    })

@login_required
@user_passes_test(is_creator)
def creator_tests(request):
    tests = Test.objects.filter(creator=request.user)
    return render(request, 'tests/creator/my_tests.html', {'tests': tests})

@login_required
@user_passes_test(is_student)
def student_tests(request):
    user_profile = request.user.userprofile
    available_tests = Test.objects.filter(
        group=user_profile.group,
        is_active=True
    ).exclude(
        testresult__student=request.user
    )
    
    return render(request, 'tests/student/test_list.html', {'tests': available_tests})

@login_required
@user_passes_test(is_student)
def take_test(request, test_id):
    test = get_object_or_404(Test, id=test_id, is_active=True)
    
    existing_result = TestResult.objects.filter(test=test, student=request.user).first()
    if existing_result:
        messages.warning(request, 'Сіз бұл тестті бұрын өттіңіз')
        return redirect('student_results')
    
    duration = test.duration_minutes * 60  
    
    if request.method == 'POST':
        result = TestResult.objects.create(
            test=test,
            student=request.user,
            total_questions=test.total_questions
        )
        
        correct_answers = 0
        
        for question in test.questions.all():
            answer_id = request.POST.get(f'question_{question.id}')
            
            if answer_id:
                if test.test_type == 'closed':
                    answer = get_object_or_404(Answer, id=answer_id)
                    is_correct = answer.is_correct
                    
                    StudentAnswer.objects.create(
                        result=result,
                        question=question,
                        answer=answer,
                        is_correct=is_correct
                    )
                    
                    if is_correct:
                        correct_answers += 1
                else:
                    answer_text = request.POST.get(f'question_{question.id}')
                    is_correct = False  
                    
                    StudentAnswer.objects.create(
                        result=result,
                        question=question,
                        answer_text=answer_text,
                        is_correct=is_correct
                    )
        
        result.correct_answers = correct_answers
        result.calculate_score()
        result.completed_at = timezone.now()
        result.time_taken = duration - int(request.POST.get('time_remaining', 0))
        result.save()
        
        messages.success(request, f'Тест аяқталды! Нәтижеңіз: {result.score:.1f}%')
        return redirect('test_result', result_id=result.id)
    
    questions = test.questions.all().prefetch_related('answers')
    return render(request, 'tests/student/take_test.html', {
        'test': test,
        'questions': questions,
        'duration': duration
    })

@login_required
@user_passes_test(is_student)
def student_results(request):
    results = TestResult.objects.filter(student=request.user).select_related('test')
    
    labels = [result.test.title for result in results]
    scores = [result.score for result in results]
    
    return render(request, 'tests/student/results.html', {
        'results': results,
        'labels': json.dumps(labels),
        'scores': json.dumps(scores)
    })

@login_required
def test_result(request, result_id):
    result = get_object_or_404(TestResult, id=result_id, student=request.user)
    
    chart_data = {
        'correct': result.correct_answers,
        'incorrect': result.total_questions - result.correct_answers
    }
    
    return render(request, 'tests/student/result_detail.html', {
        'result': result,
        'chart_data': json.dumps(chart_data)
    })

@login_required
def profile(request):
    user_profile = request.user.userprofile
    
    if request.method == 'POST':
        form = SettingsForm(request.POST, instance=user_profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Баптаулар сақталды')
            return redirect('profile')
    else:
        form = SettingsForm(instance=user_profile)
    
    return render(request, 'tests/profile.html', {'form': form})

@login_required
@user_passes_test(is_admin)
def admin_users(request):
    users = User.objects.all().select_related('userprofile')
    
    role_filter = request.GET.get('role', '')
    if role_filter:
        users = users.filter(userprofile__role=role_filter)
    
    search_query = request.GET.get('search', '')
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )
    
    context = {
        'users': users,
        'groups': Group.objects.all(),
        'roles': UserProfile.ROLE_CHOICES,
    }

    return render(request, 'tests/admin/users.html', context)

@login_required
@user_passes_test(is_admin)
def edit_group(request, group_id):
    from django.contrib.auth.models import Group
    from django.shortcuts import get_object_or_404
    
    group = get_object_or_404(Group, id=group_id)
    
    if request.method == 'POST':
        group_name = request.POST.get('group_name')
        if group_name:
            group.name = group_name
            group.save()
            messages.success(request, 'Группа сәтті өңделді!')
            return redirect('admin_groups')
    
    return render(request, 'tests/admin/edit_group.html', {'group': group})

@login_required
@user_passes_test(is_admin)
def delete_group(request, group_id):
    from django.contrib.auth.models import Group
    from django.shortcuts import get_object_or_404
    
    group = get_object_or_404(Group, id=group_id)
    
    if request.method == 'POST':
        group_name = group.name
        group.delete()
        messages.success(request, f'"{group_name}" группасы жойылды!')
        return redirect('admin_groups')
    
    return render(request, 'tests/admin/delete_group.html', {'group': group})

@login_required
@user_passes_test(is_admin)
def group_detail(request, group_id):
    from django.contrib.auth.models import Group
    from django.shortcuts import get_object_or_404
    
    group = get_object_or_404(Group, id=group_id)
    
    students = group.user_set.filter(userprofile__role='student')
    tests = group.test_set.all()
    
    context = {
        'group': group,
        'students': students,
        'tests': tests,
        'student_count': students.count(),
        'test_count': tests.count(),
    }
    return render(request, 'tests/admin/group_detail.html', context)

@login_required
@user_passes_test(is_admin)
def create_user(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        role = request.POST.get('role')
        group_id = request.POST.get('group')
        
        if username and password:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password
            )
            
            group = None
            if group_id:
                try:
                    group = Group.objects.get(id=group_id)
                except Group.DoesNotExist:
                    pass
            
            UserProfile.objects.create(
                user=user,
                role=role or 'student',
                group=group
            )
            
            messages.success(request, f'{username} пайдаланушысы құрылды!')
            return redirect('admin_users')
        else:
            messages.error(request, 'Логин мен құпия сөзді енгізу керек!')
    
    return redirect('admin_users')

@login_required
@user_passes_test(is_admin)
def edit_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        role = request.POST.get('role')
        group_id = request.POST.get('group')
        
        if username:
            user.username = username
        if email:
            user.email = email
        if first_name:
            user.first_name = first_name
        if last_name:
            user.last_name = last_name
        
        user.save()
        
        profile = user.userprofile
        if role:
            profile.role = role
        
        if group_id:
            try:
                group = Group.objects.get(id=group_id)
                profile.group = group
            except Group.DoesNotExist:
                pass
        else:
            profile.group = None
        
        profile.save()
        
        messages.success(request, f'{user.username} пайдаланушысы өңделді!')
        return redirect('admin_users')
    
    return JsonResponse({
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'first_name': user.first_name or '',
        'last_name': user.last_name or '',
        'role': user.userprofile.role,
        'group_id': user.userprofile.group.id if user.userprofile.group else None,
    })

@login_required
@user_passes_test(is_admin)
def delete_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        username = user.username
        
        if user == request.user:
            messages.error(request, 'Өзіңізді жоя алмайсыз!')
            return redirect('admin_users')
        
        user.delete()
        messages.success(request, f'{username} пайдаланушысы жойылды!')
        return redirect('admin_users')
    
    return JsonResponse({'username': user.username})

@login_required
@user_passes_test(is_admin)
def change_user_password(request, user_id):
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if new_password and new_password == confirm_password:
            user.set_password(new_password)
            user.save()
            messages.success(request, f'{user.username} құпия сөзі өзгертілді!')
        else:
            messages.error(request, 'Құпия сөздер сәйкес келмейді!')
    
    return redirect('admin_users')

@login_required
@user_passes_test(is_creator)
def view_test(request, test_id):
    """Тестті толық көру"""
    test = get_object_or_404(Test, id=test_id, creator=request.user)
    
    results = TestResult.objects.filter(test=test)
    total_results = results.count()
    avg_score = results.aggregate(Avg('score'))['score__avg'] or 0
    
    context = {
        'test': test,
        'questions': test.questions.all().prefetch_related('answers'),
        'total_results': total_results,
        'avg_score': avg_score,
        'results': results[:10]  
    }
    return render(request, 'tests/creator/view_test.html', context)

@login_required
@user_passes_test(is_creator)
def edit_test(request, test_id):
    """Тестті өңдеу"""
    test = get_object_or_404(Test, id=test_id, creator=request.user)
    
    if request.method == 'POST':
        test.title = request.POST.get('title', test.title)
        test.description = request.POST.get('description', test.description)
        test.duration_minutes = int(request.POST.get('duration', test.duration_minutes))
        test.is_active = request.POST.get('is_active') == 'true'
        test.save()
        
        messages.success(request, f'"{test.title}" тесті өңделді!')
        return redirect('creator_tests')
    
    return JsonResponse({
        'id': str(test.id),
        'title': test.title,
        'description': test.description,
        'duration_minutes': test.duration_minutes,
        'is_active': test.is_active,
        'test_type': test.test_type,
        'group_id': test.group.id if test.group else None,
        'group_name': test.group.name if test.group else None
    })

@login_required
@user_passes_test(is_creator)
def delete_test(request, test_id):
    """Тестті жою"""
    test = get_object_or_404(Test, id=test_id, creator=request.user)
    
    if request.method == 'POST':
        test_title = test.title
        test.delete()
        
        messages.success(request, f'"{test_title}" тесті жойылды!')
        return redirect('creator_tests')
    
    return JsonResponse({
        'title': test.title
    })

@login_required
@user_passes_test(is_creator)
def test_results(request, test_id):
    """Тест нәтижелерін көру"""
    from django.db.models import Max, Min, Avg, Q
    
    test = get_object_or_404(Test, id=test_id, creator=request.user)
    results = TestResult.objects.filter(test=test).select_related('student')
    
    # Статистика
    total_results = results.count()
    avg_score = results.aggregate(Avg('score'))['score__avg'] or 0
    best_score = results.aggregate(Max('score'))['score__max'] or 0
    worst_score = results.aggregate(Min('score'))['score__min'] or 0
    
    search_query = request.GET.get('search', '')
    if search_query:
        results = results.filter(
            Q(student__username__icontains=search_query) |
            Q(student__first_name__icontains=search_query) |
            Q(student__last_name__icontains=search_query)
        )
    
    sort_by = request.GET.get('sort', '-completed_at')
    results = results.order_by(sort_by)
    
    context = {
        'test': test,
        'results': results,
        'total_results': total_results,
        'avg_score': avg_score,
        'best_score': best_score,
        'worst_score': worst_score,
        'search_query': search_query,
        'sort_by': sort_by
    }
    return render(request, 'tests/creator/test_results.html', context)