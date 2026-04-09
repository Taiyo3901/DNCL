from django.urls import path, include

urlpatterns = [
    path('', include('practice.urls')), # practiceアプリのURLを読み込む
]