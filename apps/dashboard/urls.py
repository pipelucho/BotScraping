from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.DashboardView.as_view(), name='home'),
    path('bots/', views.BotsManagementView.as_view(), name='bots'),
    path('task/<int:task_id>/', views.TaskDetailView.as_view(), name='task_detail'),
    path('api/task/<int:task_id>/products/', views.ProductsListView.as_view(), name='task_products'),
    path('execute-bot/<str:bot_name>/', 
         views.ExecuteBotView.as_view(), name='execute_bot'),
    path('bot-status/<int:task_id>/', 
         views.BotStatusView.as_view(), name='bot_status'),
]
