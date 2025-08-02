from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.ProductListView.as_view(), name='list'),
    path('<int:pk>/', views.ProductDetailView.as_view(), name='detail'),
    path('<int:pk>/history/', views.ProductPriceHistoryView.as_view(), 
         name='price_history'),
    path('api/history/<int:product_id>/', views.price_history_api, 
         name='price_history_api'),
    path('price-history-by-title/', views.price_history_by_title,
         name='price_history_by_title'),
]
