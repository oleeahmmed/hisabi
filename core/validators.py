import re

from django.core.exceptions import ValidationError

BD_PHONE_RE = re.compile(r'^01[3-9]\d{8}$')
NID_RE = re.compile(r'^(\d{10}|\d{13}|\d{17})$')


def validate_bd_phone(value):
    if value and not BD_PHONE_RE.match(str(value)):
        raise ValidationError('সঠিক বাংলাদেশি মোবাইল নম্বর দিন (01XXXXXXXXX)')


def validate_nid(value):
    if value and not NID_RE.match(str(value)):
        raise ValidationError('NID নম্বর ১০, ১৩ বা ১৭ সংখ্যার হতে হবে')
