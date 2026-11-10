def mask_phone(phone):
    """Show only the country code and the last four digits, e.g. +91******1234."""
    if not phone:
        return ""
    return f"{phone[:3]}******{phone[-4:]}"


def mask_email(email):
    if not email:
        return ""
    local, _, domain = email.partition("@")
    return f"{local[:1]}***@{domain}"
