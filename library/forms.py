from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Book, Category, BorrowRecord


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Email")
    first_name = forms.CharField(max_length=150, required=False, label="Họ và tên")

    class Meta:
        model = User
        fields = ("username", "first_name", "email", "password1", "password2")
        labels = {
            "username": "Tên đăng nhập",
            "first_name": "Họ và tên",
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data.get("first_name", "")
        if commit:
            user.save()
        return user


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = [
            "title", "author", "category", "isbn", "publisher",
            "published_year", "description", "cover_url",
            "total_copies", "available_copies",
        ]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "description"]


class BorrowForm(forms.ModelForm):
    class Meta:
        model = BorrowRecord
        fields = ["due_date", "note"]
        widgets = {"due_date": forms.DateInput(attrs={"type": "date"})}
        labels = {"due_date": "Hạn trả", "note": "Ghi chú (không bắt buộc)"}
