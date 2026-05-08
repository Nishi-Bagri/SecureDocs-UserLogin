from django.urls import path,include
from .views import *
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework.routers import DefaultRouter



router = DefaultRouter()
router.register(r'documents',DocumentViewSet, basename='upload-pdf')

urlpatterns = [
    path('send-otp/',SendOTPView.as_view()),
    path('verify-otp/',VerifyOTPView.as_view()),
    path('complete-signup/',CompleteSignupView.as_view()),
   

    path("login/", EmailTokenObtainPairView.as_view()),
    path("refresh/", TokenRefreshView.as_view()),

    path("forgot-password/", ForgotPasswordView.as_view()),
    path("reset-password/", ResetPasswordView.as_view()),

    path("google-login/", GoogleLoginView.as_view()),
    path('',include(router.urls)),

   
]