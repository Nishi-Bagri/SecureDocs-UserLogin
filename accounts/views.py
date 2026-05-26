from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework import viewsets
from rest_framework.parsers import MultiPartParser, FormParser
from django.contrib.auth import get_user_model
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.db import transaction
from django.db.models import Q
import re
import random

from .models import PasswordResetToken, EmailOTP, Document
from .serializers import DocumentSerializer, EmailTokenObtainPairSerializer
from .utils import send_otp_email, send_reset_email

from django.conf import settings
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

User = get_user_model()


class EmailTokenObtainPairView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)

        try:
            serializer.is_valid(raise_exception=True)
        except Exception:
            return Response({"error": "Invalid email or password"}, status=400)

        user = serializer.user
        refresh = serializer.validated_data

        return Response({
            "access": str(refresh["access"]),
            "refresh": str(refresh["refresh"]),
            "user": {
                "email": user.email,
                "profile_complete": user.profile_complete,
                "first_name": user.first_name,
            }
        })


def get_user(email):
    try:
        return User.objects.get(email=email)
    except User.DoesNotExist:
        return None


class SendOTPView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        try:
            print("=== SendOTPView called ===")
            print("Request data:", request.data)

            email = request.data.get("email", "").strip().lower()

            print("EMAIL:", repr(email))
        
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


        try:
            
            count = User.objects.count()
            print("User count:", count)
        except Exception as e:
            print("DB ERROR:", e)
            return Response({"error": str(e)}, status=500)

       
        if not email:
            return Response(
                {"error": "Email is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

   
        User.objects.filter(
            email=email,
            is_verified=False,
            is_active=False,
            profile_complete=False
        ).delete()

       
        existing_user = User.objects.filter(email=email).first()

        if existing_user:
           
            if existing_user.profile_complete:
                return Response(
                    {"error": "Email already registered."},
                    status=status.HTTP_400_BAD_REQUEST
                )

           
            if existing_user.is_verified and not existing_user.profile_complete:
                return Response({
                    "redirect": "complete_signup",
                    "message": "Please complete your signup.",
                }, status=status.HTTP_200_OK)

       
        otp = str(random.randint(100000, 999999))

     
        try:
            with transaction.atomic():
                user = User.objects.create(
                    email=email,
                    username=email,  
                    is_active=False,
                    is_verified=False,
                    auth_provider="email",
                    profile_complete=False
                )
                EmailOTP.objects.create(
                    user=user,
                    email=email,
                    otp=otp
                )
        except Exception as e:
            print("DB error:", e)
            return Response(
                {"error": "Failed to create user"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

       
        try:
            send_otp_email(email, otp)
        except Exception as e:
            print("Email error:", e)
            user.delete()
            return Response(
                {"error": "Failed to send OTP"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        return Response(
            {"message": "OTP sent successfully"},
            status=status.HTTP_200_OK
        )


class VerifyOTPView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email", "").strip().lower()
        otp = request.data.get("otp")

        user = User.objects.filter(email=email).first()

        if not user:
            return Response(
                {"error": "User not found"},
                status=status.HTTP_400_BAD_REQUEST
            )

        otp_obj = EmailOTP.objects.filter(user=user, is_used=False).first()

        if not otp_obj:
            return Response(
                {"error": "OTP not found"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if str(otp_obj.otp) != str(otp):
            return Response(
                {"error": "Invalid OTP"},
                status=status.HTTP_400_BAD_REQUEST
            )

        otp_obj.is_used = True
        otp_obj.save()

        user.is_verified = True
        user.is_active = True
        user.save()

        return Response(
            {"message": "OTP verified successfully"},
            status=status.HTTP_200_OK
        )


class CompleteSignupView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email", "").strip().lower()
        username = request.data.get("username", "").strip()
        password = request.data.get("password")
        first_name = request.data.get("first_name")
        last_name = request.data.get("last_name")
        phone = request.data.get("phone")
        age = request.data.get("age")
        address = request.data.get("address")

       
        if not email or not password or not first_name:
            return Response(
                {"error": "Email, first name and password are required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if len(password) < 8:
            return Response(
                {"error": "Password must be at least 8 characters"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not username or len(username) < 3:
            return Response(
                {"error": "Username must be at least 3 characters"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not re.match(r'^[a-zA-Z0-9_]{3,20}$', username):
            return Response(
                {"error": "Username must be 3-20 chars, letters/numbers/_ only"},
                status=status.HTTP_400_BAD_REQUEST
            )

       
        user = get_user(email)

        if not user:
            return Response(
                {"error": "User not found"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not user.is_verified:
            return Response(
                {"error": "OTP not verified"},
                status=status.HTTP_400_BAD_REQUEST
            )

       
        if User.objects.filter(username=username).exclude(email=email).exists():
            return Response(
                {"error": "Username already taken"},
                status=status.HTTP_400_BAD_REQUEST
            )

        user.username = username
        user.set_password(password)
        user.first_name = first_name or ""
        user.last_name = last_name or ""
        user.phone = phone or ""
        user.age = age or None
        user.address = address or ""
        user.is_active = True
        user.profile_complete = True    
        user.save()

        return Response({
            "message": "Signup complete",
            "user": user.email
        }, status=status.HTTP_200_OK)


class ForgotPasswordView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email", "").strip().lower()

        user = User.objects.filter(email=email, is_active=True).first()

        if not user:
            return Response(
                {"error": "This email is not registered. Please sign up first."},
                status=404
            )
        
        if not user.profile_complete:
            return Response(
                {"error": "Please complete your signup before resetting your password."},
                status=403
            )
        

        PasswordResetToken.objects.filter(user=user, is_used=False).update(is_used=True)
        token_obj = PasswordResetToken.objects.create(user=user)
        token = str(token_obj.token)

        frontend_url = getattr(settings, "FRONTEND_URL", "http://localhost:3000")
        reset_link = f"{frontend_url}/reset-password?token={token}"
        message = f"Click this link to reset your password: {reset_link}"

        print("RESET LINK GENERATED:", reset_link)
        
        try:
            send_reset_email(email, message)
            print("Email sent successfully to:", email)
        except Exception as e:
            print(f"Email send error: {e}")
            return Response(
                {"error": "Failed to send reset email. Please try again."},
                status=500
            )

        return Response(
            {"message": "If email exists, reset link sent"},
            status=200
        )


class ResetPasswordView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get("token")
        new_password = request.data.get("new_password")
        confirm_password = request.data.get("confirm_password")

        if new_password != confirm_password:
            return Response(
                {"error": "Passwords do not match"},
                status=400
            )

        try:
            token_obj = PasswordResetToken.objects.get(token=token, is_used=False)
        except PasswordResetToken.DoesNotExist:
            return Response(
                {"error": "Invalid or expired token"},
                status=400
            )

        user = token_obj.user

        if not user.profile_complete:
            return Response(
                {"error": "Please complete your signup before resetting your password."},
                status=403
            )
        
        user.set_password(new_password)
        user.save()

        token_obj.is_used = True
        token_obj.save()

        return Response({"message": "Password reset successful","profile_complete": user.profile_complete}, status=200)


class DocumentViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = DocumentSerializer
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return Document.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def get_serializer_context(self):
        return {'request': self.request}


class GoogleLoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get_or_link_user(self, email, name):
        print(f"GOOGLE LOGIN EMAIL: {repr(email)}")

        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                'username': email,
                'first_name': name or '',
                'is_verified': True,
                'is_active': True,
                'auth_provider': 'google',
                'profile_complete': False,
            }
        )

        if created:
            user.set_unusable_password()
            user.save()
            return user

        
        if name and user.first_name != name:
            user.first_name = name
            user.save()

        return user

    def post(self, request):
        access_token = request.data.get("access_token")

        if not access_token:
            return Response(
                {"error": "Token is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            import requests as http_requests

            userinfo = http_requests.get(
                "https://www.googleapis.com/oauth2/v3/userinfo",
                headers={"Authorization": f"Bearer {access_token}"}
            ).json()

            email = userinfo.get("email", "").strip().lower()
            name = userinfo.get("name")

            if not email:
                return Response(
                    {"error": "Email not found"},
                    status=status.HTTP_400_BAD_REQUEST
                )

        except Exception as e:
            print(f"Google login error: {e}")
            return Response(
                {"error": "Google login failed"},
                status=400
            )

        user = self.get_or_link_user(email, name)
        refresh = RefreshToken.for_user(user)

        return Response({
            "message": "Login successful",
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "needs_completion": not user.profile_complete,  # ✅ correct flag
            "email": user.email,
        })