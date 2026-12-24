from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.template.loader import render_to_string
from django.test import TestCase, override_settings

from polls.models import Poll, Vote

from .test_polls import make_poll

User = get_user_model()


class PageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ali = User.objects.create_user("ali", "ali@ornek.com", "mor-kedi-42")
        cls.poll = make_poll(cls.ali, 'Kedi mi "köpek" mi alsam?')

    def test_not_found_page(self):
        for url in ("/yok/", "/anket/999999/"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, "Bu sayfayı bulamadık.", status_code=404)

    def test_server_error_page_needs_no_context(self):
        self.assertIn("Bir şeyler ters gitti.", render_to_string("500.html"))

    def test_open_graph_tags(self):
        response = self.client.get(f"/anket/{self.poll.pk}/")
        self.assertContains(
            response, 'og:title" content="Kedi mi &quot;köpek&quot; mi alsam?"'
        )
        self.assertContains(response, 'og:description" content="Evet · Hayır. Sen de oy ver!"')
        self.assertContains(response, f'content="http://testserver/anket/{self.poll.pk}/"')

    def test_success_messages(self):
        self.client.force_login(self.ali)
        response = self.client.post(
            "/anket/yeni/",
            {"question": "Yeni bir soru sorsam mı?", "option_1": "Sor", "option_2": "Sorma"},
            follow=True,
        )
        self.assertContains(response, "Anketin yayında!")
        response = self.client.post(f"/anket/{self.poll.pk}/sil/", follow=True)
        self.assertContains(response, "Anketin silindi.")


class SeedDemoTests(TestCase):
    def test_refuses_to_run_in_production(self):
        with self.assertRaises(CommandError):
            call_command("seed_demo")
        self.assertFalse(User.objects.exists())

    @override_settings(DEBUG=True)
    def test_adds_polls_once(self):
        call_command("seed_demo", stdout=StringIO())
        counts = Poll.objects.count(), Vote.objects.count()
        self.assertEqual(counts[0], 5)
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual((Poll.objects.count(), Vote.objects.count()), counts)
        self.assertFalse(User.objects.get(username="ornek_ece").has_usable_password())
