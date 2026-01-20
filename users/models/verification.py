from django.db import models


class VerificationToken(models.Model):
    """
    Manages verification tokens generation and lifetime
    """

    email = models.EmailField()
    otp = models.CharField(max_length=20)
    time_generated = models.DateTimeField()
    verified = models.BooleanField(default=False)
    last_modified = models.DateTimeField(auto_now=True)
    expiry_date = models.DateTimeField(null=True)

    def __str__(self):
        return f"{self.email}: {self.otp}"


class PasswordResetToken(models.Model):
    """
    Manages password reset token generation and lifetime
    """

    email = models.EmailField()
    otp = models.CharField(max_length=20)
    time_generated = models.DateTimeField()
    expiry_date = models.DateTimeField(null=True)

    def __str__(self):
        return f"{self.email}: {self.otp}"
