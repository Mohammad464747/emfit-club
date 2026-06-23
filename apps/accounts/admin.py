from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class EmfitUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Emfit", {"fields": ("role", "phone_number")}),)
    list_display = ("username", "email", "role", "is_staff", "is_active")
    list_filter = UserAdmin.list_filter + ("role",)
    search_fields = ("username", "email", "phone_number")
