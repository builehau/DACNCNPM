import unicodedata


def normalize_vietnamese(value):
    value = unicodedata.normalize('NFD', str(value or '').casefold())
    return ''.join(char for char in value if unicodedata.category(char) != 'Mn').replace('đ', 'd')
