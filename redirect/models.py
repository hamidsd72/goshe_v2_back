import re
from urllib.parse import quote, unquote

from django.core.exceptions import ValidationError
from django.db import models


REDIRECT_PATH_MAX_LENGTH = 255


def normalize_redirect_path(path):
    invalid_path = 'مسیر را بدون دامنه، پارامتر یا بخش جداگانه وارد کنید. مثال: /category/first'
    too_long = 'طول مسیر پس از کدگذاری نباید بیشتر از ۲۵۵ نویسه باشد.'
    if not isinstance(path, str):
        raise ValidationError(invalid_path)
    if len(path) > REDIRECT_PATH_MAX_LENGTH:
        raise ValidationError(too_long)
    if (
        not path.startswith('/')
        or path.startswith('//')
        or re.search(r'[\x00-\x20\x7f\\?#]|%(?![a-fA-F0-9]{2})', path)
        or any(unquote(part) in ('.', '..') for part in path.split('/'))
    ):
        raise ValidationError(invalid_path)

    # Store the encoded pathname used by the browser, including for Persian slugs.
    path = quote(path, safe="/!$&'()*+,-.:;=@_~%[]|^")
    path = re.sub(r'%[a-fA-F0-9]{2}', lambda match: match[0].upper(), path)
    if len(path) > REDIRECT_PATH_MAX_LENGTH:
        raise ValidationError(too_long)
    return path


class RedirectRoute(models.Model):
    source_path = models.CharField('مسیر ورودی', max_length=REDIRECT_PATH_MAX_LENGTH, unique=True)
    destination_path = models.CharField('مسیر خروجی', max_length=REDIRECT_PATH_MAX_LENGTH)

    class Meta:
        verbose_name = 'ریدایرکت مسیر'
        verbose_name_plural = 'ریدایرکت مسیرها'

    def clean(self):
        errors = {}
        for field in ('source_path', 'destination_path'):
            try:
                setattr(self, field, normalize_redirect_path(getattr(self, field)))
            except ValidationError as error:
                errors[field] = error
        if not errors and self.source_path == self.destination_path:
            errors['destination_path'] = 'مسیر خروجی باید با مسیر ورودی متفاوت باشد.'
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.source_path
