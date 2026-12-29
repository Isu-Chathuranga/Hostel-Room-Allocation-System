from housing.exceptions import NotFoundDomainError


def parse_pk(value):
    try:
        pk = int(value)
    except (TypeError, ValueError) as exc:
        raise NotFoundDomainError("Record not found.") from exc
    if pk <= 0:
        raise NotFoundDomainError("Record not found.")
    return pk


def selector_scope(validated_data, keys):
    return {key: validated_data[key] for key in keys if key in validated_data}
