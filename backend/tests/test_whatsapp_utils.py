import unittest

from app.services.whatsapp_service import WhatsAppService


class WhatsAppUtilsTest(unittest.TestCase):
    def test_normalize_e164_br_local(self):
        self.assertEqual(WhatsAppService.normalize_phone_to_e164_like("(11) 99810-2185"), "5511998102185")

    def test_normalize_e164_international(self):
        self.assertEqual(WhatsAppService.normalize_phone_to_e164_like("+55 11 99810-2185"), "5511998102185")

    def test_normalize_rejects_invalid(self):
        with self.assertRaises(ValueError):
            WhatsAppService.normalize_phone_to_e164_like("123")

    def test_sanitize_provider_response(self):
        payload = {
            "status": "PENDING",
            "messageType": "conversation",
            "key": {"id": "abc123", "remoteJid": "5511999999999@s.whatsapp.net"},
        }
        sanitized = WhatsAppService.sanitize_provider_response(payload)
        self.assertEqual(sanitized["provider_message_id"], "abc123")
        self.assertEqual(sanitized["messageType"], "conversation")
        self.assertNotIn("message", sanitized)


if __name__ == "__main__":
    unittest.main()
