from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase

from accounts.forms import looks_official


class OfficialNameTests(SimpleTestCase):
    def test_lookalikes(self):
        for name in ("admin", "admin_1", "4dmin", "adm1n", "a_d_m_i_n", "sistem_admin",
                     "admin_kararsizim", "kararsizim2", "d3st3k", "yonetici_ali"):
            self.assertTrue(looks_official(name), name)
        for name in ("ali", "badminton", "ornek_deniz", "kararsiz_ali", "ali_1990"):
            self.assertFalse(looks_official(name), name)


class SignupNameTests(TestCase):
    def test_signup_rejects_lookalike(self):
        response = self.client.post("/kayit/", {
            "email": "a@ornek.com", "username": "Kararsizim_Destek",
            "password1": "mor-kedi-42", "password2": "mor-kedi-42",
        })
        self.assertContains(response, "Bu kullanıcı adı kullanılamaz.")
        self.assertFalse(get_user_model().objects.exists())


class ContentSecurityPolicyTests(TestCase):
    def test_every_page_has_policy_and_no_inline_script(self):
        for url in ("/", "/giris/", "/kayit/", "/yonetim/login/", "/yok/"):
            response = self.client.get(url)
            self.assertIn("script-src 'self';", response["Content-Security-Policy"])
            self.assertNotRegex(response.content.decode(), r"<script(?![^>]*\ssrc=)|\son\w+=")
