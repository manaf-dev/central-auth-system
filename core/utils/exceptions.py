from rest_framework import status
from rest_framework.exceptions import APIException


class UnprocessableEntityException(APIException):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = "Action cannot be continued"
    default_code = "unprocessable_entity"


class ExternalResource(APIException):
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "External resource"
    default_code = "external_resource"


class UnverifiedAccount(APIException):
    """Exception for accounts that are not verified"""

    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "This account is not verified"
    default_code = "unverified_account"


class ValidationException(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Invalid input data supplied"
    default_code = "invalid_data"


class BadRequest(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Invalid input data supplied"
    default_code = "invalid_data"


class ForbiddenOperation(APIException):
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "This operation is not allow"
    default_code = "forbidden_operation"


class AlreadyReported(APIException):
    status_code = status.HTTP_208_ALREADY_REPORTED
    default_detail = "This resource has already been reported"
    default_code = "already_reported"


class ContentFound(APIException):
    status_code = status.HTTP_302_FOUND
    default_detail = "Resources found"
    default_code = "found"


class PartialContent(APIException):
    status_code = status.HTTP_206_PARTIAL_CONTENT
    default_detail = "Partial content"
    default_code = "partial_content"


class UnknownSignature(APIException):
    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = "The signature provided is invalid. Falsification detected."
    default_code = "unknown_signature"
