from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.ProductListView.as_view(), name='list'),
    path('<int:pk>/', views.ProductDetailView.as_view(), name='detail'),
    path('<int:pk>/history/', views.ProductPriceHistoryView.as_view(), 
         name='price_history'),
    path('search/', views.ProductSearchView.as_view(), name='search'),
    path('dropshipping/', views.DropshippingView.as_view(), name='dropshipping'),
    path('dropshipping/config/', views.DropshippingConfigView.as_view(), 
         name='dropshipping_config'),
    
    # APIs
    path('api/<int:product_id>/history/', 
         views.product_history_detail, 
         name='api_product_history'),
    path('api/price-history-by-title/', 
         views.price_history_by_title, 
         name='api_price_history_by_title'),
]
