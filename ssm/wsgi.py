"""
WSGI config for ssm project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.1/howto/deployment/wsgi/
"""

import importlib
import logging
import os

from django.core.wsgi import get_wsgi_application
from django.db import DatabaseError

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ssm.settings")

application = get_wsgi_application()

try:
    importlib.import_module("stock_manager.signals").sync_env_users()
except DatabaseError:
    logging.getLogger(__name__).warning("Skipped env user sync on WSGI startup.")


