from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from apps.products import views as product_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.dashboard.urls')),
    path('products/', include('apps.products.urls')),
    path('api/scraping/', include('apps.scraping_manager.urls')),
    # APIs específicas de productos
    path('api/products/<int:product_id>/history/', 
         product_views.product_history_detail, 
         name='api_product_history'),
    path('api/price-history-by-title/', 
         product_views.price_history_by_title, 
         name='api_price_history_by_title'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
