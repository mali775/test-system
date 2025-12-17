from django.urls import path
from . import views

urlpatterns = [

    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    path('dashboard/', views.dashboard, name='dashboard'),
    path('profile/', views.profile, name='profile'),
    path('toggle-theme/', views.toggle_theme, name='toggle_theme'),

    path('admin/groups/', views.admin_groups, name='admin_groups'),
    path('admin/users/', views.admin_users, name='admin_users'),  
    path('admin/groups/create/', views.admin_groups, name='create_group'), 
    path('admin/groups/<int:group_id>/', views.group_detail, name='group_detail'),
    path('admin/groups/<int:group_id>/edit/', views.edit_group, name='edit_group'),
    path('admin/groups/<int:group_id>/delete/', views.delete_group, name='delete_group'),

    path('admin/users/create/', views.create_user, name='create_user'),
    path('admin/users/<int:user_id>/edit/', views.edit_user, name='edit_user'),
    path('admin/users/<int:user_id>/delete/', views.delete_user, name='delete_user'),

    path('creator/tests/', views.creator_tests, name='creator_tests'),
    path('creator/create-test/', views.create_test, name='create_test'),
    
    path('student/tests/', views.student_tests, name='student_tests'),
    path('student/results/', views.student_results, name='student_results'),
    path('test/<uuid:test_id>/', views.take_test, name='take_test'),
    path('result/<int:result_id>/', views.test_result, name='test_result'),
    path('creator/tests/', views.creator_tests, name='creator_tests'),
    path('creator/tests/<uuid:test_id>/', views.view_test, name='view_test'),
    path('creator/tests/<uuid:test_id>/edit/', views.edit_test, name='edit_test'),
    path('creator/tests/<uuid:test_id>/delete/', views.delete_test, name='delete_test'),
    path('creator/tests/<uuid:test_id>/results/', views.test_results, name='test_results'),
    
]