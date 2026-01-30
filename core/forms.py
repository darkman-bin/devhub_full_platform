from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from .models import Profile, Post, Comment, Community, DirectMessage, CommunityMessage

User = get_user_model()

class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=False, label="البريد الإلكتروني")

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")

class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ("avatar", "headline", "bio", "skills", "github", "website", "location")

class PostForm(forms.ModelForm):
    tags_csv = forms.CharField(required=False, label="Tags", help_text="افصل بين الوسوم بفاصلة: django, python, beginner")

    class Meta:
        model = Post
        fields = ("community", "kind", "difficulty", "title", "body", "code", "code_language", "image")
        widgets = {
            "body": forms.Textarea(attrs={"rows": 8}),
            "code": forms.Textarea(attrs={"rows": 8, "dir": "ltr", "style": "font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;"}),
        }

class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ("body",)
        widgets = {"body": forms.Textarea(attrs={"rows": 3})}

class CommunityForm(forms.ModelForm):
    class Meta:
        model = Community
        fields = ("name", "description", "is_private")
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

class DirectMessageForm(forms.ModelForm):
    class Meta:
        model = DirectMessage
        fields = ("body",)
        widgets = {"body": forms.Textarea(attrs={"rows": 2, "placeholder": "اكتب رسالة...", "dir": "rtl"})}

class CommunityMessageForm(forms.ModelForm):
    class Meta:
        model = CommunityMessage
        fields = ("body",)
        widgets = {"body": forms.Textarea(attrs={"rows": 2, "placeholder": "رسالة للجروب...", "dir": "rtl"})}
