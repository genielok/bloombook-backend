import unittest
from unittest.mock import Mock, patch

from fastapi import HTTPException

from app.storage import _cloudinary_public_id, _upload_to_cloudinary


class CloudinaryStorageTests(unittest.TestCase):
    @patch("app.storage._cloudinary_uploader")
    def test_upload_returns_secure_url(self, get_uploader):
        uploader = Mock()
        uploader.upload.return_value = {
            "secure_url": (
                "https://res.cloudinary.com/demo/image/upload/"
                "v1/bloombook/image-id.jpg"
            )
        }
        get_uploader.return_value = uploader

        url = _upload_to_cloudinary(b"image bytes", "avatars")

        self.assertEqual(url, uploader.upload.return_value["secure_url"])
        _, options = uploader.upload.call_args
        self.assertEqual(options["resource_type"], "image")
        self.assertEqual(options["folder"], "bloombook/avatars")
        self.assertFalse(options["overwrite"])

    @patch("app.storage._cloudinary_uploader")
    def test_upload_rejects_a_missing_secure_url(self, get_uploader):
        uploader = Mock()
        uploader.upload.return_value = {"url": "http://example.com/image.jpg"}
        get_uploader.return_value = uploader

        with self.assertRaises(HTTPException) as raised:
            _upload_to_cloudinary(b"image bytes", "")

        self.assertEqual(raised.exception.status_code, 502)

    def test_extracts_public_id_from_generated_cloudinary_url(self):
        public_id = _cloudinary_public_id(
            "https://res.cloudinary.com/demo/image/upload/"
            "v1720000000/bloombook/avatars/image-id.webp"
        )

        self.assertEqual(public_id, "bloombook/avatars/image-id")

    def test_does_not_delete_unrelated_urls(self):
        self.assertIsNone(
            _cloudinary_public_id("https://example.com/uploads/image.jpg")
        )


if __name__ == "__main__":
    unittest.main()
