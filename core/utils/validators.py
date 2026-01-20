def is_psynthax_employee(email: str):
    allowed_list: list = ["psynthax.com"]
    return email.strip().split("@")[-1] in allowed_list


def validate_posted_data(data: dict, fields: list[str]):
    """Validate against missing fields in posted data"""
    is_valid: bool = True
    errors: dict = {}
    for field in fields:
        if not data.get(field):
            is_valid = False
            errors.update({field: ["this field is required"]})

    return is_valid, errors
