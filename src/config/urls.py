from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from django.contrib.auth import views as auth_views
from iris_app import views as iris_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", RedirectView.as_view(pattern_name="iris_app:sample_list"), name="home"),
    path("iris/", include("iris_app.urls")),
    path("api/", include("iris_app.api_urls")),  # REST API (Kişi 5)

    # Kullanıcı Yönetimi (Register, Login, Logout, Access Denied)
    path("register/", iris_views.register_view, name="register"),
    path("login/", auth_views.LoginView.as_view(template_name="auth_pages/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("access-denied/", iris_views.access_denied_view, name="access_denied"),

    # Şifre Sıfırlama (4 Aşamalı Tam Akış)
    path("password-reset/",
         auth_views.PasswordResetView.as_view(template_name="auth_pages/password_reset_form.html"),
         name="password_reset"),
    path("password-reset/done/",
         auth_views.PasswordResetDoneView.as_view(template_name="auth_pages/password_reset_done.html"),
         name="password_reset_done"),
    path("reset/<uidb64>/<token>/",
         auth_views.PasswordResetConfirmView.as_view(template_name="auth_pages/password_reset_confirm.html"),
         name="password_reset_confirm"),
    path("reset/done/",
         auth_views.PasswordResetCompleteView.as_view(template_name="auth_pages/password_reset_complete.html"),
         name="password_reset_complete"),
]