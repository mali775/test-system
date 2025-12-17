from django.db import models
from django.contrib.auth.models import User, Group
from django.utils import timezone
import uuid
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Админ'),
        ('creator', 'Тест құраушы'),
        ('student', 'Студент'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='student')
    group = models.ForeignKey(Group, on_delete=models.SET_NULL, null=True, blank=True)
    dark_mode = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"

class Test(models.Model):
    TEST_TYPES = [
        ('open', 'Ашық тест'),
        ('closed', 'Жабық тест'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    description = models.TextField()
    creator = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'userprofile__role': 'creator'})
    group = models.ForeignKey(Group, on_delete=models.CASCADE)
    test_type = models.CharField(max_length=10, choices=TEST_TYPES, default='closed')
    duration_minutes = models.IntegerField(default=30)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.title
    
    @property
    def total_questions(self):
        return self.questions.count()

class Question(models.Model):
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    order = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return f"{self.test.title} - Сұрақ {self.order}"

class Answer(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='answers')
    text = models.TextField()
    is_correct = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.question.text[:50]} - {self.text[:50]}"

class TestResult(models.Model):
    test = models.ForeignKey(Test, on_delete=models.CASCADE)
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    score = models.FloatField(default=0)
    total_questions = models.IntegerField(default=0)
    correct_answers = models.IntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    time_taken = models.IntegerField(default=0)  
    
    def __str__(self):
        return f"{self.student.username} - {self.test.title} - {self.score}%"
    
    def calculate_score(self):
        total = self.test.total_questions
        if total > 0:
            self.score = (self.correct_answers / total) * 100
        else:
            self.score = 0

    
class StudentAnswer(models.Model):
    result = models.ForeignKey(TestResult, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    answer = models.ForeignKey(Answer, on_delete=models.CASCADE, null=True, blank=True)
    answer_text = models.TextField(blank=True, null=True) 
    is_correct = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.result.student.username} - {self.question.text[:50]}"
    