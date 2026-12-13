"""Tests of accounts, sign-in and permissions (web-app: Accounts and
sign-in, Permissions)."""

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from . import (PASSWORD, done_days, edit_data, field_value, make_order,
               make_user, order_form_data, order_url, page, substance_for)

User = get_user_model()
LOGIN = "/accounts/login/"


def validation_errors(user) -> dict:
    try:
        user.full_clean()
    except ValidationError as exc:
        return exc.message_dict
    return {}


class InitialsTests(TestCase):

    def candidate(self, name: str, initials: str):
        user = User(username=name, initials=initials)
        user.set_unusable_password()
        return user

    def test_initials_are_stored_in_upper_case(self) -> None:
        """Scenario: Initials."""
        first = make_user("first", "kl")
        first.refresh_from_db()
        self.assertEqual(first.initials, "KL")

    def test_the_same_initials_in_another_case_fail_validation(self) -> None:
        """Scenario: Initials (second user)."""
        make_user("first", "kl")
        for initials in ("KL", "kl", "Kl"):
            with self.subTest(initials=initials):
                errors = validation_errors(self.candidate("second", initials))
                self.assertIn("initials", errors)

    def test_save_and_clean_normalise(self) -> None:
        user = self.candidate("saved", "ab1")
        user.save()
        user.refresh_from_db()
        self.assertEqual(user.initials, "AB1")
        other = self.candidate("cleaned", "xy")
        other.clean()
        self.assertEqual(other.initials, "XY")

    def test_the_database_refuses_initials_regardless_of_case(self) -> None:
        make_user("first", "KL")
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.candidate("second", "kl").save()

    def test_one_to_five_letters_or_digits(self) -> None:
        for initials in ("A", "ab", "a1b2c"):
            with self.subTest(initials=initials):
                self.assertNotIn(
                    "initials",
                    validation_errors(self.candidate("ok", initials)))
        for initials in ("", "ABCDEF", "A B", "K-L", "K.L"):
            with self.subTest(initials=initials):
                self.assertIn(
                    "initials",
                    validation_errors(self.candidate("bad", initials)))


VALID_USER_NAMES = ["ab", "a", "7", "a.example", "ae.mueller", "A.B",
                    "klehmann", "lab-worker-kl", "a_b-c.d", "x" * 40,
                    "a1.b2-c3_d4"]
INVALID_USER_NAMES = ["a..b", "-ab", "ab-", ".ab", "ab.", "_ab", "ab_",
                      "a--b", "a._b", "a-_b", "a__b", "Ä.müller", "ä", "a b",
                      "a@b", "a+b", "a/b", "a,b", "ab\n", "x" * 41, ""]


class UserNameTests(TestCase):
    """Requirement: Accounts and sign-in (a user name of at most 40
    letters and digits, single `.`, `-` or `_` allowed between them)."""

    def candidate(self, name: str):
        user = User(username=name, initials="UN")
        user.set_unusable_password()
        return user

    def test_the_names_the_rule_allows(self) -> None:
        """Scenario: User names (`a.example`)."""
        for name in VALID_USER_NAMES:
            with self.subTest(username=name):
                self.assertNotIn("username",
                                 validation_errors(self.candidate(name)))

    def test_the_names_the_rule_refuses(self) -> None:
        """Scenario: User names (`a..b`, `-ab`, `ab-` and `Ä.müller`)."""
        for name in INVALID_USER_NAMES:
            with self.subTest(username=name):
                self.assertIn("username",
                              validation_errors(self.candidate(name)))

    def test_a_user_name_has_at_most_forty_characters(self) -> None:
        self.assertEqual(User._meta.get_field("username").max_length, 40)

    def test_an_account_with_a_valid_name_is_created(self) -> None:
        user = make_user("a.example", "AE")
        self.assertEqual(User.objects.get(pk=user.pk).username, "a.example")


class UserNameAdminTests(TestCase):
    """Scenario: User names (in the admin)."""

    ADD = "/admin/accounts/user/add/"

    @classmethod
    def setUpTestData(cls) -> None:
        cls.staff = make_user("boss", "BO", is_staff=True,
                              is_superuser=True)

    def setUp(self) -> None:
        self.client.force_login(self.staff)

    def add(self, name: str, initials: str):
        return self.client.post(self.ADD, {
            "username": name, "initials": initials, "first_name": "Test",
            "last_name": name, "usable_password": "false"})

    def test_only_the_valid_name_is_created(self) -> None:
        """Scenario: User names."""
        names = ["a.example", "a..b", "-ab", "ab-", "Ä.müller"]
        for number, name in enumerate(names):
            with self.subTest(username=name):
                self.add(name, f"N{number}")
        self.assertEqual(
            sorted(User.objects.exclude(pk=self.staff.pk).values_list(
                "username", flat=True)), ["a.example"])

    def test_the_add_page_takes_a_user_name(self) -> None:
        shown = page(self.client.get(self.ADD))
        self.assertIsNotNone(shown.find("input", name="username"))

    def change_url(self, user) -> str:
        return f"/admin/accounts/user/{user.pk}/change/"

    def test_the_user_name_of_an_account_cannot_be_changed(self) -> None:
        """Scenario: User names (then changes the user name of
        `a.example`)."""
        self.add("a.example", "AX")
        user = User.objects.get(username="a.example")
        shown = self.client.get(self.change_url(user))
        self.assertEqual(shown.status_code, 200)
        root = page(shown)
        self.assertIsNone(root.find("input", name="username"))
        data = form_data(root)
        data["username"] = "b.example"
        data["first_name"] = "Changed"
        self.client.post(self.change_url(user), data)
        user.refresh_from_db()
        self.assertEqual(user.first_name, "Changed", "the form was refused")
        self.assertEqual(user.username, "a.example")
        self.assertFalse(User.objects.filter(username="b.example").exists())


def form_data(root) -> dict[str, str]:
    """The values the controls of the first form of ``root`` submit as
    they stand: checked boxes and the others' values."""
    data = {}
    for control in root.find_all(("input", "select", "textarea")):
        name = control.get("name")
        if not name or control.get("type") in ("submit", "button"):
            continue
        if control.get("type") in ("checkbox", "radio"):
            if "checked" in control.attrs:
                data[name] = control.get("value", "on")
            continue
        value = field_value(root, name)
        if value is not None:
            data[name] = value
    return data


class SignInTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL", "Klara", "Lehmann")

    def signed_in(self) -> bool:
        return "_auth_user_id" in self.client.session

    def test_sign_in_form_is_open(self) -> None:
        shown = self.client.get(LOGIN)
        self.assertEqual(shown.status_code, 200)
        names = {e.get("name") for e in page(shown).find_all("input")}
        self.assertLessEqual({"username", "password"}, names)

    def test_user_name_and_password_sign_in(self) -> None:
        done = self.client.post(LOGIN, {"username": "kl",
                                        "password": PASSWORD})
        self.assertEqual(done.status_code, 302)
        self.assertEqual(done["Location"], "/orders/")
        self.assertTrue(self.signed_in())
        self.assertEqual(self.client.get("/orders/new/").status_code, 200)

    def test_cookie_path(self) -> None:
        """Scenario: Cookie path."""
        form = self.client.get(LOGIN)
        self.assertEqual(form.status_code, 200)
        token = field_value(page(form), "csrfmiddlewaretoken")
        done = self.client.post(
            LOGIN,
            {"username": "kl", "password": PASSWORD,
             "csrfmiddlewaretoken": token})
        self.assertEqual(done.status_code, 302)
        self.assertTrue(self.signed_in())
        self.assertIn("sessionid", self.client.cookies)
        self.assertIn("csrftoken", self.client.cookies)
        self.assertEqual(self.client.cookies["sessionid"]["path"], "/")
        self.assertEqual(self.client.cookies["csrftoken"]["path"], "/")

    def test_sign_in_follows_next(self) -> None:
        done = self.client.post(LOGIN, {"username": "kl",
                                        "password": PASSWORD,
                                        "next": "/orders/new/"})
        self.assertEqual(done.status_code, 302)
        self.assertEqual(done["Location"], "/orders/new/")

    def test_wrong_password_does_not_sign_in(self) -> None:
        done = self.client.post(LOGIN, {"username": "kl",
                                        "password": "not-the-password"})
        self.assertEqual(done.status_code, 200)
        self.assertFalse(self.signed_in())

    def test_sign_out_is_a_post(self) -> None:
        self.client.force_login(self.kl)
        self.client.get("/accounts/logout/")
        self.assertTrue(self.signed_in())
        done = self.client.post("/accounts/logout/")
        self.assertEqual(done["Location"], "/orders/")
        self.assertFalse(self.signed_in())
        self.assertEqual(self.client.get("/orders/new/").status_code, 302)

    def test_password_change(self) -> None:
        self.client.force_login(self.kl)
        shown = self.client.get("/accounts/password/")
        self.assertEqual(shown.status_code, 200)
        new = "Another-Quite-Long-Phrase-47"
        done = self.client.post("/accounts/password/", {
            "old_password": PASSWORD, "new_password1": new,
            "new_password2": new})
        self.assertEqual(done.status_code, 302)
        self.assertEqual(done["Location"], "/orders/")
        self.kl.refresh_from_db()
        self.assertTrue(self.kl.check_password(new))
        self.assertFalse(self.kl.check_password(PASSWORD))

    def test_password_change_needs_the_old_password(self) -> None:
        self.client.force_login(self.kl)
        new = "Another-Quite-Long-Phrase-47"
        done = self.client.post("/accounts/password/", {
            "old_password": "wrong", "new_password1": new,
            "new_password2": new})
        self.assertEqual(done.status_code, 200)
        self.kl.refresh_from_db()
        self.assertTrue(self.kl.check_password(PASSWORD))

    def test_password_change_needs_a_sign_in(self) -> None:
        done = self.client.get("/accounts/password/")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(
            done["Location"], f"{LOGIN}?next=/accounts/password/")

    def test_there_is_no_page_for_creating_an_account(self) -> None:
        for path in ("/accounts/register/", "/accounts/signup/",
                     "/accounts/new/", "/accounts/create/"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)


class AccountWithoutPasswordTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL", "Klara", "Lehmann")
        cls.student = make_user("student", "ST", "Sven", "Thom",
                                password=None)

    def test_the_account_has_no_usable_password(self) -> None:
        self.assertFalse(self.student.has_usable_password())

    def test_the_account_cannot_sign_in(self) -> None:
        """Scenario: Account without a password."""
        for password in ("", "student", PASSWORD, "!"):
            with self.subTest(password=password):
                done = self.client.post(LOGIN, {"username": "student",
                                                "password": password})
                self.assertEqual(done.status_code, 200)
                self.assertNotIn("_auth_user_id", self.client.session)

    def test_the_account_is_offered_as_assignee(self) -> None:
        """Scenario: Account without a password (assignee)."""
        self.client.force_login(self.kl)
        shown = page(self.client.get("/orders/new/"))
        select = shown.find("select", name="assignee")
        options = [o.text() for o in select.find_all("option")]
        self.assertTrue(any("ST" in o and "Sven Thom" in o
                            for o in options), options)

    def test_the_account_can_be_named_on_an_order(self) -> None:
        self.client.force_login(self.kl)
        substance_for("Aspirin")
        done = self.client.post("/orders/new/", order_form_data(
            assignee=str(self.student.pk)))
        self.assertEqual(done.status_code, 302)
        from tasks.models import Order
        self.assertEqual(Order.objects.get().assignee, self.student)


class DisplayNameTests(TestCase):

    def test_display_name_is_the_full_name_or_the_user_name(self) -> None:
        kl = make_user("kl", "KL", "Klara", "Lehmann")
        make_user("plain", "PL")
        self.client.force_login(kl)
        shown = page(self.client.get("/orders/new/"))
        options = {o.text() for o in
                   shown.find("select", name="assignee").find_all("option")}
        self.assertTrue(any("KL" in o and "Klara Lehmann" in o
                            for o in options), options)
        self.assertTrue(any("PL" in o and "plain" in o for o in options),
                        options)


class PermissionTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL")
        cls.order = make_order(cls.kl, substance="Aspirin",
                               stages=2)

    def redirected_to_sign_in(self, response, path: str) -> None:
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], f"{LOGIN}?next={path}")

    def test_form_without_sign_in(self) -> None:
        """Scenario: Form without sign-in."""
        from tasks.models import Order
        before = Order.objects.count()
        path = "/orders/new/"
        self.redirected_to_sign_in(self.client.get(path), path)
        self.redirected_to_sign_in(
            self.client.post(path, order_form_data()), path)
        self.assertEqual(Order.objects.count(), before)

    def test_edit_without_sign_in(self) -> None:
        path = order_url(self.order, "edit")
        self.redirected_to_sign_in(self.client.get(path), path)
        self.redirected_to_sign_in(
            self.client.post(path, edit_data(self.order, substance="changed")),
            path)
        self.order.refresh_from_db()
        self.assertEqual(self.order.substance.name, "Aspirin")

    def test_actions_without_sign_in(self) -> None:
        stage = self.order.stages.get(position=1)
        for action in ("start", "end", "fail", f"stages/{stage.pk}/done"):
            path = order_url(self.order, action)
            with self.subTest(action=action):
                self.redirected_to_sign_in(self.client.get(path), path)
                self.redirected_to_sign_in(self.client.post(path), path)
        self.order.refresh_from_db()
        self.assertIsNone(self.order.started)
        self.assertEqual(done_days(self.order), [None, None])
        self.assertEqual(self.order.history.count(), 1)

    def test_pages_that_show_data_need_no_sign_in(self) -> None:
        for path in ("/orders/", order_url(self.order), LOGIN):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_the_views_offer_no_deletion(self) -> None:
        self.client.force_login(make_user("boss", "BO", is_staff=True,
                                          is_superuser=True))
        for path in (order_url(self.order, "delete"),
                     order_url(self.order, "remove"), "/orders/delete/"):
            with self.subTest(path=path):
                self.assertEqual(self.client.post(path).status_code, 404)
        self.order.refresh_from_db()
        shown = page(self.client.get(order_url(self.order)))
        self.assertIsNone(shown.find("form", action=order_url(self.order,
                                                              "delete")))


def admin_errors(response) -> dict:
    """The errors of the form that the admin page ``response`` shows."""
    return response.context["adminform"].form.errors


class FormerlyReservedUserNameTests(TestCase):
    """User names that are not reserved."""

    def candidate(self, name: str, initials: str):
        user = User(username=name, initials=initials)
        user.set_unusable_password()
        return user

    def test_formerly_reserved_names_pass_validation(self) -> None:
        for index, name in enumerate(("admin", "anna.rss", "orgsyndb",
                                      "explore")):
            with self.subTest(username=name):
                self.assertEqual(
                    validation_errors(self.candidate(name, f"F{index}")), {})


class EmailAddressTests(TestCase):
    """Requirement: Accounts and sign-in (an email address may be empty
    and need not be unique)."""

    def candidate(self, name: str, initials: str, email: str):
        user = User(username=name, initials=initials, email=email)
        user.set_unusable_password()
        return user

    def test_duplicate_email_addresses_and_empty_ones_are_saved(
            self) -> None:
        """Scenario: Email addresses."""
        accounts = [
            ("first", "KL", "kl@example.org"),
            ("second", "SE", "KL@Example.org"),
            ("third", "TH", ""),
            ("fourth", "FO", ""),
        ]
        for username, initials, address in accounts:
            with self.subTest(username=username, email=address):
                user = self.candidate(username, initials, address)
                self.assertEqual(validation_errors(user), {})
                user.save()
        self.assertEqual(User.objects.count(), 4)


class EmailAddressAdminTests(TestCase):
    """Scenario: Email addresses (in the admin)."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.staff = make_user("boss", "BO", is_staff=True,
                              is_superuser=True)
        cls.kl = make_user("klehmann", "KL")
        cls.tb = make_user("tbauer", "TB")
        cls.aschmidt = make_user("aschmidt", "AS")
        cls.jkoch = make_user("jkoch", "JK")

    def setUp(self) -> None:
        self.client.force_login(self.staff)

    def give(self, user, address: str):
        url = f"/admin/accounts/user/{user.pk}/change/"
        data = form_data(page(self.client.get(url)))
        data["email"] = address
        return self.client.post(url, data)

    def test_all_four_accounts_are_saved(self) -> None:
        self.assertEqual(self.give(self.kl, "kl@example.org").status_code,
                         302)
        self.assertEqual(self.give(self.tb, "KL@Example.org").status_code,
                         302)
        for user in (self.aschmidt, self.jkoch):
            with self.subTest(username=user.username):
                self.assertEqual(self.give(user, "").status_code, 302)
        for user in (self.kl, self.tb):
            user.refresh_from_db()
        self.assertEqual(self.kl.email, "kl@example.org")
        self.assertEqual(self.tb.email, "KL@example.org")


class UserNameCaseTests(TestCase):
    """Scenario: User names differing in case."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.staff = make_user("boss", "BO", is_staff=True,
                              is_superuser=True)

    def test_a_name_differing_in_case_fails_validation(self) -> None:
        make_user("alice", "AL")
        user = User(username="Alice", initials="A2")
        user.set_unusable_password()
        self.assertIn("username", validation_errors(user))

    def test_the_admin_refuses_the_second_account(self) -> None:
        self.client.force_login(self.staff)
        for name, initials in (("alice", "AL"), ("Alice", "A2")):
            answer = self.client.post("/admin/accounts/user/add/", {
                "username": name, "initials": initials,
                "first_name": "Test", "last_name": "Name",
                "usable_password": "false"})
        self.assertEqual(answer.status_code, 200)
        self.assertIn("username", admin_errors(answer))
        self.assertEqual(
            User.objects.filter(username__iexact="alice").count(), 1)
