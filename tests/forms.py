from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User, Group
from .models import Test, Question, Answer, UserProfile

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    role = forms.ChoiceField(choices=UserProfile.ROLE_CHOICES, required=True)
    group = forms.ModelChoiceField(
        queryset=Group.objects.all(), 
        required=False,
        empty_label="Группаны таңдаңыз"
    )
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2', 'role', 'group']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['group'].queryset = Group.objects.all()

class TestForm(forms.ModelForm):
    class Meta:
        model = Test
        fields = ['title', 'description', 'group', 'test_type', 'duration_minutes', 'is_active']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }

class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['text', 'order']

class AnswerForm(forms.ModelForm):
    class Meta:
        model = Answer
        fields = ['text', 'is_correct']

class TestAssignmentForm(forms.Form):
    test = forms.ModelChoiceField(queryset=Test.objects.all())
    groups = forms.ModelMultipleChoiceField(queryset=Group.objects.all())

class SettingsForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['dark_mode']