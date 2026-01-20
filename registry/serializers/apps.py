from rest_framework import serializers

from registry.models.apps import Application


class ApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = [
            "app_name",
            "client_id",
            "status",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "client_id",
            "status",
            "is_active",
            "created_at",
            "updated_at",
        ]

    def validate_app_name(self, value):
        if Application.objects.filter(app_name=value).exists():
            raise serializers.ValidationError(
                "Application with this name already exists"
            )
        return value

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        return representation
