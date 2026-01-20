from django.db import models


class APIDocumentationAccess(models.Model):
    """Model for managing access for those who can access the API"""

    email = models.EmailField(max_length=100, unique=True)
    access_key = models.CharField(max_length=50)

    def __str__(self) -> str:
        return f"{self.email}: {self.access_key}"
