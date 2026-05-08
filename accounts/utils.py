from django.core.mail import send_mail
from django.core.mail import EmailMessage
from django.conf import settings


def send_otp_email(email, otp):
    send_mail(
        subject="Your OTP Code",
        message=f"Your OTP is {otp}",
        from_email=f"<{settings.EMAIL_HOST_USER}>",
        recipient_list=[email],
        fail_silently=False,
    )


def send_reset_email(email, reset_link):
    msg = EmailMessage(
        subject="Reset your password",
        body=f"Click this link to reset your password:\n\n{reset_link}\n\nThis link expires in 30 minutes.",
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[email],
    )
    msg.encoding = "utf-8"          # ← forces plain utf-8, no quoted-printable
    msg.send(fail_silently=False)

