from django.apps import AppConfig


class StockManagerConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'stock_manager'
    verbose_name = "SSM"
    
    def ready(self):
        import stock_manager.signals # noqa: F401: