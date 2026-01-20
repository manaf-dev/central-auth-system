import sib_api_v3_sdk
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from sib_api_v3_sdk.rest import ApiException

from users.models.accounts import UserAccount


def initialize_brevo_client():
    configuration = sib_api_v3_sdk.Configuration()
    configuration.api_key["api-key"] = settings.BREVO_API_KEY
    return sib_api_v3_sdk.TransactionalEmailsApi(
        sib_api_v3_sdk.ApiClient(configuration)
    )


class CoreEmailUtils:
    """Base email utils class for sending emails"""

    def __init__(self):
        self.brevo_client = initialize_brevo_client()
        self.sender = {"email": settings.BREVO_EMAIL, "name": "Veryfy CAS"}


class DocumentationEmailUtils(CoreEmailUtils):
    def email_documentation_access_key(self, email_addr: str, access_key: str):
        """
        Send CAS API Documentation Access Key
        """

        subject = "CAS API Documentation Access Key"
        receiver = [{"email": email_addr}]
        html_content = render_to_string(
            "core/emails/access_key.html",
            {"access_key": access_key, "name": email_addr.split("@")[0].capitalize()},
        )
        text_content = strip_tags(html_content)
        send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
            to=receiver,
            sender=self.sender,
            subject=subject,
            text_content=text_content,
            html_content=html_content,
        )

        try:
            self.brevo_client.send_transac_email(send_smtp_email)
            return True
        except ApiException:
            return False


class AuthenticationEmailUtils(CoreEmailUtils):

    def email_verification(self, user: UserAccount, otp: int):
        """
        Send email verification code to user
        """

        subject = "Email Verification Code"

        receiver = [{"email": user.email}]
        html_content = render_to_string(
            "core/emails/email_verification.html",
            {"otp": otp, "name": user.first_name},
        )
        text_content = strip_tags(html_content)
        send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
            to=receiver,
            sender=self.sender,
            subject=subject,
            text_content=text_content,
            html_content=html_content,
        )
        try:
            self.brevo_client.send_transac_email(send_smtp_email)
            return True
        except ApiException:
            return False

    def email_verified_confirmation(self, user: UserAccount):
        """
        Confirm email address verification
        """
        subject = "Email Address Verification Confirmation"

        receiver = [{"email": user.email}]

        html_content = render_to_string(
            "core/emails/email_verified_confirmation.html",
            {"name": user.first_name},
        )
        text_content = strip_tags(html_content)

        send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
            to=receiver,
            sender=self.sender,
            subject=subject,
            text_content=text_content,
            html_content=html_content,
        )
        try:
            self.brevo_client.send_transac_email(send_smtp_email)
            return True
        except ApiException:
            return False

    def password_reset_request(self, user: UserAccount, otp: int):
        """
        Send password reset code to new user
        """

        subject = "Password Reset Verification Token"

        receiver = [{"email": user.email}]

        html_content = render_to_string(
            "core/emails/password_reset_request.html",
            {"otp": otp, "name": user.first_name},
        )

        text_content = strip_tags(html_content)

        send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
            to=receiver,
            sender=self.sender,
            subject=subject,
            text_content=text_content,
            html_content=html_content,
        )
        try:
            self.brevo_client.send_transac_email(send_smtp_email)
            return True
        except ApiException:
            return False

    def password_reset_confirmation(self, user: UserAccount):
        """
        Send password reset confirmation notice to user
        """

        subject = "Password Reset Confirmation"
        receiver = [{"email": user.email}]

        html_content = render_to_string(
            "core/emails/password_reset_confirmation.html",
            {"name": user.first_name},
        )

        text_content = strip_tags(html_content)

        send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
            to=receiver,
            sender=self.sender,
            subject=subject,
            text_content=text_content,
            html_content=html_content,
        )
        try:
            self.brevo_client.send_transac_email(send_smtp_email)
            return True
        except ApiException:
            return False
