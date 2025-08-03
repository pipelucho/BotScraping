from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.ProductListView.as_view(), name='list'),
    path('<int:pk>/', views.ProductDetailView.as_view(), name='detail'),
    path('<int:pk>/history/', views.ProductPriceHistoryView.as_view(), 
         name='price_history'),
    path('search/', views.ProductSearchView.as_view(), name='search'),
]
