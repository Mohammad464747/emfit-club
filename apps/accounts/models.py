from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    class Role(models.TextChoices):
        SUPER_ADMIN = "super_admin", _("Super Admin")
        MANAGER = "manager", _("Manager")
        RECEPTIONIST = "receptionist", _("Receptionist")
        MASSAGE_STAFF = "massage_staff", _("Massage Staff")
        TRAINER = "trainer", _("Trainer")
        MEMBER = "member", _("Member")

    role = models.CharField(max_length=32, choices=Role.choices, default=Role.MEMBER)
    phone_number = models.CharField(max_length=32, blank=True)

    @property
    def is_internal(self):
        return self.role != self.Role.MEMBER or self.is_staff
