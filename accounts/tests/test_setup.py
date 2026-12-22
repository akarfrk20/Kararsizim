from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class SetupTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="Yonetici@Ornek.com", username="Kaptan", password="deneme-parola-1"
        )

    def test_email_and_username_are_stored_lowercase(self):
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.email, "yonetici@ornek.com")
        self.assertEqual(self.admin.username, "kaptan")

    def test_home_page_opens(self):
        response = self.client.get("/")
        self.assertContains(response, '<html lang="tr">')
        self.assertContains(response, "Kararsız mısın?")

    def test_admin_login_with_email(self):
        response = self.client.post(
            "/yonetim/login/?next=/yonetim/",
            {"username": "yonetici@ornek.com", "password": "deneme-parola-1"},
        )
        self.assertRedirects(response, "/yonetim/")

    def test_admin_can_add_user_with_email(self):
        self.client.force_login(self.admin)
        self.client.post(
            reverse("admin:accounts_user_add"),
            {
                "email": "ayse@ornek.com",
                "username": "ayse",
                "usable_password": "true",
                "password1": "deneme-parola-2",
                "password2": "deneme-parola-2",
            },
        )
        self.assertTrue(User.objects.filter(email="ayse@ornek.com").exists())
        self.assertEqual(self.client.get(reverse("admin:accounts_user_changelist")).status_code, 200)
