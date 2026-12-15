import os

from axes.models import AccessAttempt
from django.contrib.auth.management import create_permissions
from django.contrib.auth.models import Group, Permission, User
from django.contrib.contenttypes.models import ContentType
from django.db import DatabaseError, connection
from django.db.models.signals import post_migrate, post_save
from django.dispatch import receiver

from .models import Admin


def is_test_env():
    return os.environ.get("DJANGO_SETTINGS_MODULE", "").endswith("settings_test")


def _reset_axes_for_usernames(usernames):
    if not usernames:
        return
    try:
        AccessAttempt.objects.filter(username__in=usernames).delete()
    except DatabaseError:
        return


def sync_env_users():
    if is_test_env():
        return
    table_names = set(connection.introspection.table_names())
    if User._meta.db_table not in table_names or Group._meta.db_table not in table_names:
        return

    managers_group, _ = Group.objects.get_or_create(name="managers")
    shop_group, _ = Group.objects.get_or_create(name="shop_users")
    Group.objects.get_or_create(name="receive_mail")
    if Admin._meta.db_table in table_names:
        Admin.objects.get_or_create(id=1)

    synced_usernames = []

    su_user = os.getenv("DJANGO_SUPERUSER_USERNAME")
    su_email = os.getenv("DJANGO_SUPERUSER_EMAIL", "admin@example.com")
    su_pass = os.getenv("DJANGO_SUPERUSER_PASSWORD")
    if su_user and su_pass:
        su = User.objects.filter(username=su_user).first()
        if su is None:
            su = User.objects.create_superuser(
                username=su_user,
                email=su_email,
                password=su_pass,
            )
        else:
            changed = False
            if not su.check_password(su_pass):
                su.set_password(su_pass)
                changed = True
            if not su.is_superuser or not su.is_staff or not su.is_active:
                su.is_superuser = True
                su.is_staff = True
                su.is_active = True
                changed = True
            if su_email and su.email != su_email:
                su.email = su_email
                changed = True
            if changed:
                su.save()
        su.groups.add(managers_group)
        synced_usernames.append(su_user)

    shop_user = os.getenv("DEFAULT_SHOP_USERNAME")
    shop_email = os.getenv("DEFAULT_SHOP_EMAIL", "")
    shop_pass = os.getenv("DEFAULT_SHOP_PASSWORD")
    if shop_user and shop_pass:
        u_shop = User.objects.filter(username=shop_user).first()
        if u_shop is None:
            u_shop = User.objects.create_user(
                username=shop_user,
                email=shop_email,
                password=shop_pass,
            )
        else:
            changed = False
            if not u_shop.check_password(shop_pass):
                u_shop.set_password(shop_pass)
                changed = True
            if not u_shop.is_active:
                u_shop.is_active = True
                changed = True
            if changed:
                u_shop.save()
        u_shop.groups.add(shop_group)
        synced_usernames.append(shop_user)

    _reset_axes_for_usernames(synced_usernames)


@receiver(post_migrate)
def create_default_groups_and_config(sender, **kwargs):
    if is_test_env() or sender.name != "stock_manager":
        return
    create_permissions(sender, verbosity=0)
    managers_group, _ = Group.objects.get_or_create(name="managers")
    Group.objects.get_or_create(name="shop_users")
    Group.objects.get_or_create(name="receive_mail")
    admin_ct = ContentType.objects.get_for_model(Admin)
    perms = Permission.objects.filter(content_type=admin_ct)
    managers_group.permissions.add(*perms)
    sync_env_users()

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
