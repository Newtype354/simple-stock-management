import os

from django.contrib.auth.management import create_permissions
from django.contrib.auth.models import Group, Permission, User
from django.contrib.contenttypes.models import ContentType
from django.db import connection
from django.db.models.signals import post_migrate, post_save
from django.dispatch import receiver

from .models import Admin


def is_test_env():
    return os.environ.get("DJANGO_SETTINGS_MODULE", "").endswith("settings_test")

@receiver(post_migrate)
def create_default_groups_and_config(sender, **kwargs):
    if is_test_env() or sender.name != "stock_manager":
        return
    create_permissions(sender, verbosity=0)
    managers_group, _ = Group.objects.get_or_create(name="managers")
    shop_group, _ = Group.objects.get_or_create(name="shop_users")
    Group.objects.get_or_create(name="receive_mail")
    admin_ct = ContentType.objects.get_for_model(Admin)
    perms = Permission.objects.filter(content_type=admin_ct)
    managers_group.permissions.add(*perms)
    if Admin._meta.db_table in connection.introspection.table_names():
        Admin.objects.get_or_create(id=1)

    su_user = os.getenv("DJANGO_SUPERUSER_USERNAME")
    su_email = os.getenv("DJANGO_SUPERUSER_EMAIL", "admin@example.com")
    su_pass = os.getenv("DJANGO_SUPERUSER_PASSWORD")
    if su_user and su_pass and not User.objects.filter(username=su_user).exists():
        su = User.objects.create_superuser(
            username=su_user,
            email=su_email,
            password=su_pass,
        )
        su.groups.add(managers_group)

    shop_user = os.getenv("DEFAULT_SHOP_USERNAME")
    shop_email = os.getenv("DEFAULT_SHOP_EMAIL", "")
    shop_pass = os.getenv("DEFAULT_SHOP_PASSWORD")
    if shop_user and shop_pass and not User.objects.filter(username=shop_user).exists():
        u_shop = User.objects.create_user(
            username=shop_user,
            email=shop_email,
            password=shop_pass,
        )
        u_shop.groups.add(shop_group)

    for superuser in User.objects.filter(is_superuser=True):
        if not superuser.groups.exists():
            superuser.groups.add(managers_group)


@receiver(post_save, sender=User)
def auto_assign_superuser_to_managers(sender, instance, created, **kwargs):
    if is_test_env():
        return
    if created and instance.is_superuser:
        managers_group, _ = Group.objects.get_or_create(name="managers")
        instance.groups.add(managers_group)
