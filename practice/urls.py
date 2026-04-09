from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('student/<str:username>/', views.student_page, name='student_page'),
    path('teacher/', views.teacher_page, name='teacher_page'),
    path('register/', views.register_page, name='register_page'),
    path('api/login/', views.student_login, name='student_login'),
    path('api/add_user/', views.add_user, name='add_user'),
    path('api/delete_users/', views.delete_users, name='delete_users'),
    path('api/updates/', views.get_updates, name='get_updates'),
    path('api/update/', views.update_data, name='update_data'),
    path('api/execute/', views.execute_code, name='execute_code'),
    path('api/export_student/<str:username>/', views.export_student_code, name='export_student_code'),
    path('api/export_label/', views.export_label_code, name='export_label_code'),
]