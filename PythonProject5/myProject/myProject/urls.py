"""
URL configuration for myProject project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from myApp import views
from django.contrib.auth.decorators import login_required, user_passes_test

urlpatterns = [
    # Авторизация
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    path('profile/', views.user_profile, name='user_profile'),

    # Главная страница
    path('', views.home, name='home'),

    # Клиенты
    path('clients/', views.client_list, name='client_list'),
    path('clients/create/', views.client_create, name='client_create'),
    path('clients/<int:pk>/edit/', views.client_edit, name='client_edit'),
    path('clients/<int:pk>/delete/', views.client_delete, name='client_delete'),

    # Продюсеры
    path('producers/', views.producer_list, name='producer_list'),
    path('producers/create/', views.producer_create, name='producer_create'),
    path('producers/<int:pk>/edit/', views.producer_edit, name='producer_edit'),
    path('producers/<int:pk>/delete/', views.producer_delete, name='producer_delete'),

    # Сессии
    path('sessions/', views.session_list, name='session_list'),
    path('sessions/create/', views.session_create, name='session_create'),
    path('sessions/<int:pk>/edit/', views.session_edit, name='session_edit'),
    path('sessions/<int:pk>/delete/', views.session_delete, name='session_delete'),

    # Треки
    path('tracks/', views.track_list, name='track_list'),
    path('tracks/create/', views.track_create, name='track_create'),
    path('tracks/<int:pk>/edit/', views.track_edit, name='track_edit'),
    path('tracks/<int:pk>/delete/', views.track_delete, name='track_delete'),

    # Платежи
    path('payments/', views.payment_list, name='payment_list'),
    path('payments/create/', views.payment_create, name='payment_create'),
    path('payments/<int:pk>/edit/', views.payment_edit, name='payment_edit'),
    path('payments/<int:pk>/delete/', views.payment_delete, name='payment_delete'),

    # Авторские права
    path('copyrights/', views.copyright_list, name='copyright_list'),
    path('copyrights/create/', views.copyright_create, name='copyright_create'),
    path('copyrights/<int:copyright_id>/edit/', views.copyright_edit, name='copyright_edit'),
    path('copyrights/<int:copyright_id>/delete/', views.copyright_delete, name='copyright_delete'),

    # Панель администратора
    path('admin-panel/', views.admin_panel, name='admin_panel'),
    path('admin-panel/user/<int:user_id>/delete/', views.admin_delete_user, name='admin_delete_user'),
    path('admin-panel/user/<int:user_id>/delete-records/', views.admin_delete_all_user_records, name='admin_delete_all_user_records'),
]