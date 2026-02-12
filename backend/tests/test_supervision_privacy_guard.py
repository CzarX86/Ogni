import unittest

from app.services.supervision_privacy_guard import inspect_case_payload


class SupervisionPrivacyGuardTest(unittest.TestCase):
    def test_blocks_email_and_phone(self):
        payload = {
            "presenting_context": "Paciente relatou crise e pediu retorno pelo email maria.teste@example.com.",
            "supervision_goal": "Definir plano para próxima sessão.",
            "questions": ["Posso ligar para (11) 99999-8888 para confirmar?"],
        }

        result = inspect_case_payload(payload)
        self.assertTrue(result["blocked"])
        self.assertIn("email", result["finding_types"])
        self.assertIn("phone", result["finding_types"])

    def test_accepts_anonymized_payload(self):
        payload = {
            "presenting_context": "Pessoa adulta com queixas de ansiedade em situações de avaliação.",
            "supervision_goal": "Refinar intervenção focada em regulação emocional.",
            "questions": ["Quais técnicas de exposição graduada priorizar?"],
        }

        result = inspect_case_payload(payload)
        self.assertFalse(result["blocked"])
        self.assertEqual(result["finding_count"], 0)


if __name__ == "__main__":
    unittest.main()
