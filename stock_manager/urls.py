from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ItemViewSet,
    ShopItemViewSet,
    TransferItemViewSet,
    app_config,  # Add this import
    complete_transfer,
    export_data_excel,
    get_edit_lock_status,
    get_user,
    import_data_excel,
    index,
    manage_shop_users,
    set_edit_lock_status,
    submit_transfer_request,
    transfer_item,
)


class PathRouter(DefaultRouter):
    def get_lookup_regex(self, viewset, lookup_prefix=''):
        # Use path converter for detail routes
        lookup_field = getattr(viewset, 'lookup_field', 'pk')
        return r'(?P<%s>.+)' % (lookup_prefix + lookup_field)

# Use PathRouter instead of DefaultRouter
router = PathRouter()
router.register(r"items", ItemViewSet)
router.register(r"shop_items", ShopItemViewSet)
router.register(r"transfer_items", TransferItemViewSet)

urlpatterns = [
    path("", index, name="index"),
    path("api/", include(router.urls)),
    path("auth/user/", get_user, name="get_user"),  # Custom user endpoint
    path("api/transfer/", transfer_item, name="transfer_item"),
    path(
        "api/submit-transfer-request/",
        submit_transfer_request,
        name="submit-transfer-request",
    ),
    path("api/complete-transfer/", complete_transfer, name="complete_transfer"),
    path(
        "api/set_edit_lock_status/", set_edit_lock_status, name="set_edit_lock_status"
    ),
    path(
        "api/get_edit_lock_status/", get_edit_lock_status, name="get_edit_lock_status"
    ),
    path("api/export_data/", export_data_excel, name="export_data_excel"),
    path("api/import_data/", import_data_excel, name="import_data_excel"),
    path("api/app_config/", app_config, name="app_config"),  # Register the endpoint
    path("api/shop-users/", manage_shop_users, name="manage_shop_users"),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
