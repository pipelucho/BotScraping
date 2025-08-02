from django.urls import path
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'scraping_manager'

router = DefaultRouter()

urlpatterns = [
    path('tasks/', views.TaskListView.as_view(), name='task_list'),
    path('tasks/<int:task_id>/', views.TaskDetailView.as_view(), name='task_detail'),
    path('execute/', views.ExecuteBotView.as_view(), name='execute_bot'),
] + router.urls
