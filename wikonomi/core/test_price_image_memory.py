from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock

from django import forms
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from PIL import Image

from .models import _normalize_uploaded_image_orientation
from .views import _validate_price_image_dimensions


class PriceImageMemoryTests(SimpleTestCase):
    def test_existing_image_is_not_reopened(self):
        field = Mock(_committed=True)
        _normalize_uploaded_image_orientation(SimpleNamespace(image=field), 'image')
        field.open.assert_not_called()
        field.save.assert_not_called()

    def test_normalization_resizes_before_storage(self):
        with BytesIO() as source:
            with Image.new('RGB', (2400, 1800)) as image:
                image.save(source, format='JPEG')
            upload = SimpleUploadedFile('photo.jpg', source.getvalue())
        field = Mock(_committed=False, name='photo.jpg')
        # Pillow reads the file directly through the field interface.
        field = upload
        field._committed = False
        field.save = Mock()
        _normalize_uploaded_image_orientation(SimpleNamespace(image=field), 'image')
        field.save.assert_called_once()
        saved = field.save.call_args.args[1]
        with Image.open(saved) as image:
            self.assertLessEqual(max(image.size), 1000)

    def test_large_raster_rejected(self):
        photo = SimpleNamespace(image=SimpleNamespace(size=(8000, 6000)))
        with self.assertRaises(forms.ValidationError):
            _validate_price_image_dimensions(photo)

    def test_typical_phone_photo_accepted(self):
        photo = SimpleNamespace(image=SimpleNamespace(size=(4000, 3000)))
        _validate_price_image_dimensions(photo)
