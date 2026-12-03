from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group

from users.domain.avatar import AVATAR_CATALOG
from users.models import UserProfile


class SignupForm(UserCreationForm):
    group_id = forms.ModelChoiceField(
        queryset=Group.objects.order_by("name", "pk"), required=False
    )

    class Meta(UserCreationForm.Meta):
        fields = ("username", "email", "group_id")


class UserProfileAdminForm(forms.ModelForm):
    avatar = forms.ChoiceField(
        choices=[(avatar.id, avatar.label) for avatar in AVATAR_CATALOG]
    )

    class Meta:
        model = UserProfile
        fields = "__all__"
