from django.contrib.auth import get_user_model
from django.core.signing import get_cookie_signer
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings

from polls.models import Vote
from polls.services import percentage

from .test_polls import make_poll

User = get_user_model()

PASSWORD = "mor-kedi-42"
ALREADY = "Bu ankette zaten oy verdin."


class VoteTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ali = User.objects.create_user("ali", "ali@ornek.com", PASSWORD)
        cls.veli = User.objects.create_user("veli", "veli@ornek.com", PASSWORD)
        cls.poll = make_poll(cls.ali, "Kedi mi köpek mi alsam?")
        cls.yes, cls.no = cls.poll.options.all()

    def vote(self, option, poll=None, fetch=True, client=None, **data):
        headers = {"X-Requested-With": "fetch"} if fetch else {}
        return (client or self.client).post(
            f"/anket/{(poll or self.poll).pk}/oy/",
            {"option": getattr(option, "pk", option)} | data,
            headers=headers,
        )

    def login(self, email="veli@ornek.com"):
        return self.client.post("/giris/", {"username": email, "password": PASSWORD})


class CastVoteTests(VoteTestCase):
    def test_member_votes_once(self):
        self.client.force_login(self.veli)
        response = self.vote(self.yes)
        self.assertContains(response, "%100")
        self.assertContains(response, "Senin oyun")
        self.assertNotContains(response, ALREADY)
        self.assertNotIn("voter_id", response.cookies)

        self.assertContains(self.vote(self.no), ALREADY)
        vote = Vote.objects.get()
        self.assertEqual((vote.user, vote.voter_key, vote.option), (self.veli, "", self.yes))

    def test_guest_votes_once(self):
        response = self.vote(self.yes)
        self.assertContains(response, "%100")
        self.assertContains(self.vote(self.no), ALREADY)
        vote = Vote.objects.get()
        self.assertIsNone(vote.user)
        self.assertEqual(len(vote.voter_key), 36)
        self.assertEqual(vote.option, self.yes)
        # Sayfa yenilenince sonuç hâlâ görünür.
        self.assertContains(self.client.get("/"), "%100")

    def test_guest_uses_same_identity_for_other_polls(self):
        self.vote(self.yes)
        other = make_poll(self.ali)
        self.vote(other.options.first(), poll=other)
        self.assertEqual(Vote.objects.values("voter_key").distinct().count(), 1)

    def test_different_guests_can_vote(self):
        self.vote(self.yes)
        response = self.vote(self.no, client=self.client_class())
        self.assertContains(response, "%50", count=2)
        self.assertContains(response, "2 oy")

    def test_author_can_vote(self):
        self.client.force_login(self.ali)
        self.vote(self.no)
        self.assertEqual(Vote.objects.get().user, self.ali)

    def test_without_javascript_redirects_to_poll(self):
        url = f"/anket/{self.poll.pk}/"
        self.assertRedirects(self.vote(self.yes, fetch=False), url)
        response = self.vote(self.no, fetch=False)
        self.assertRedirects(response, url, fetch_redirect_response=False)
        self.assertContains(self.client.get(url), ALREADY)
        self.assertEqual(Vote.objects.count(), 1)

    def test_invalid_option(self):
        other = make_poll(self.ali)
        for option in (other.options.first(), "", "abc", 999999):
            with self.subTest(option=option):
                self.assertEqual(self.vote(option).status_code, 404)
        self.assertFalse(Vote.objects.exists())

    def test_hidden_and_missing_poll(self):
        hidden = make_poll(self.ali, is_hidden=True)
        self.assertEqual(self.vote(hidden.options.first(), poll=hidden).status_code, 404)
        self.assertEqual(self.client.post("/anket/999999/oy/").status_code, 404)
        self.assertFalse(Vote.objects.exists())

    def test_get_is_not_allowed(self):
        response = self.client.get(f"/anket/{self.poll.pk}/oy/?option={self.yes.pk}")
        self.assertEqual(response.status_code, 405)
        self.assertFalse(Vote.objects.exists())

    def test_csrf_is_required(self):
        client = self.client_class(enforce_csrf_checks=True)
        self.assertEqual(self.vote(self.yes, client=client).status_code, 403)

    def test_database_rejects_second_or_ownerless_vote(self):
        Vote.objects.create(poll=self.poll, option=self.yes, user=self.veli)
        Vote.objects.create(poll=self.poll, option=self.yes, voter_key="k")
        for owner in (
            {"user": self.veli},
            {"voter_key": "k"},
            {},
            {"user": self.ali, "voter_key": "x"},
        ):
            with self.subTest(owner), self.assertRaises(IntegrityError), transaction.atomic():
                Vote.objects.create(poll=self.poll, option=self.no, **owner)


class VoterCookieTests(VoteTestCase):
    def test_cookie_attributes(self):
        cookie = self.vote(self.yes).cookies["voter_id"]
        self.assertTrue(cookie["httponly"])
        self.assertTrue(cookie["secure"])
        self.assertEqual(cookie["samesite"], "Lax")
        self.assertEqual(cookie["max-age"], 60 * 60 * 24 * 365)

    @override_settings(DEBUG=True)
    def test_cookie_works_over_http_in_development(self):
        self.assertFalse(self.vote(self.yes).cookies["voter_id"]["secure"])

    def test_cookie_is_not_set_before_voting(self):
        self.assertNotIn("voter_id", self.client.get("/").cookies)

    def test_tampered_cookie_is_ignored(self):
        self.vote(self.yes)
        key = Vote.objects.get().voter_key
        for value in (key, f"{key}:sahte:imza", "bozuk", ""):
            with self.subTest(value=value):
                self.client.cookies["voter_id"] = value
                self.assertNotContains(self.client.get("/"), "%")
        self.client.cookies["voter_id"] = "bozuk"
        self.assertNotContains(self.vote(self.no), ALREADY)
        self.assertEqual(Vote.objects.count(), 2)

    def test_empty_signed_key_does_not_match_member_votes(self):
        Vote.objects.create(poll=self.poll, option=self.yes, user=self.veli)
        self.client.cookies["voter_id"] = get_cookie_signer(salt="voter_id").sign("")
        self.assertNotContains(self.client.get("/"), "%")


class ResultsTests(VoteTestCase):
    def setUp(self):
        for key in ("a", "b", "c"):
            Vote.objects.create(poll=self.poll, option=self.yes, voter_key=key)

    def test_results_are_hidden_before_voting(self):
        for user in (None, self.veli):
            if user:
                self.client.force_login(user)
            for url in ("/", f"/anket/{self.poll.pk}/"):
                with self.subTest(user=user, url=url):
                    response = self.client.get(url)
                    self.assertContains(response, "3 oy")
                    self.assertNotContains(response, "%")
                    self.assertNotContains(response, "Senin oyun")
                    for option in response.context["poll"].option_list:
                        self.assertFalse(hasattr(option, "percent"))

    def test_author_sees_results_and_can_still_vote(self):
        self.client.force_login(self.ali)
        for url in ("/", f"/anket/{self.poll.pk}/", "/anketlerim/"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, "%100")
                self.assertContains(response, "%0")
                self.assertContains(response, 'name="option"', count=2)

    def test_vote_buttons_disappear_after_voting(self):
        self.assertContains(self.client.get("/"), 'name="option"', count=2)
        self.assertNotContains(self.vote(self.yes), 'name="option"')
        self.assertNotContains(self.client.get("/"), 'name="option"')

    def test_hidden_poll_shows_owner_results_without_buttons(self):
        self.poll.is_hidden = True
        self.poll.save()
        self.client.force_login(self.ali)
        response = self.client.get("/anketlerim/")
        self.assertContains(response, "%100")
        self.assertNotContains(response, 'name="option"')

    def test_card_keeps_heading_level(self):
        self.assertContains(self.vote(self.yes, detail="1"), "<h1")
        self.assertContains(self.vote(self.yes), "<h2")

    def test_voters_are_not_shown(self):
        Vote.objects.create(poll=self.poll, option=self.no, user=self.veli)
        response = self.vote(self.yes)
        self.assertNotContains(response, "veli")
        self.assertNotContains(response, "ornek.com")

    def test_percentage(self):
        for count, total, expected in (
            (0, 0, 0), (0, 3, 0), (1, 3, 33), (2, 3, 67), (1, 8, 13), (1, 1, 100),
        ):
            with self.subTest(count=count, total=total):
                self.assertEqual(percentage(count, total), expected)


class TransferTests(VoteTestCase):
    def test_guest_votes_move_to_account_on_login(self):
        self.vote(self.yes)
        self.login()
        vote = Vote.objects.get()
        self.assertEqual((vote.user, vote.voter_key), (self.veli, ""))
        self.assertContains(self.client.get("/"), "Senin oyun")
        self.assertContains(self.vote(self.no), ALREADY)

    def test_guest_votes_move_to_account_on_signup(self):
        self.vote(self.yes)
        self.client.post(
            "/kayit/",
            {
                "email": "yeni@ornek.com",
                "username": "yeni_uye",
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
        )
        self.assertEqual(Vote.objects.get().user.username, "yeni_uye")

    def test_account_vote_wins_on_conflict(self):
        other = make_poll(self.ali)
        Vote.objects.create(poll=self.poll, option=self.yes, user=self.veli)
        self.vote(self.no)
        self.vote(other.options.first(), poll=other)
        stranger = Vote.objects.create(poll=self.poll, option=self.no, voter_key="baskasi")

        self.login()

        self.assertEqual(Vote.objects.get(poll=self.poll, user=self.veli).option, self.yes)
        self.assertTrue(Vote.objects.filter(poll=other, user=self.veli).exists())
        self.assertEqual(list(Vote.objects.filter(user=None)), [stranger])

    def test_login_with_tampered_cookie(self):
        self.vote(self.yes)
        self.client.cookies["voter_id"] = Vote.objects.get().voter_key
        self.assertRedirects(self.login(), "/")
        self.assertIsNone(Vote.objects.get().user)
