from rest_framework.serializers import ModelSerializer

from core.models.documentation import APIDocumentationAccess


class APIDocumentationAccessSerializer(ModelSerializer):
    class Meta:
        model = APIDocumentationAccess
        fields = "__all__"

    def validate(self, attrs):
        return super().validate(attrs)

    def to_representation(self, instance):
        return super().to_representation(instance)
