from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import path, reverse
from rest_framework.authtoken.models import Token

from . import admin as account_admin  # noqa: F401


class TokenAdminURLs:
    pass


class TokenAdminPhoneSearchTests(TestCase):
    @classmethod
    def setUpClass(cls):
        # Build the admin URLs after other test modules have registered their models.
        TokenAdminURLs.urlpatterns = [path('admin/', admin.site.urls)]
        settings = override_settings(ROOT_URLCONF=TokenAdminURLs)
        settings.enable()
        cls.addClassCleanup(settings.disable)
        super().setUpClass()

    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.admin_user = users.create_user(username='admin', is_superuser=True, is_staff=True)
        cls.first = users.create_user(username='9123456789')
        cls.second = users.create_user(username='09356543210')
        for user in (cls.first, cls.second):
            Token.objects.create(user=user)

    def test_token_list_searches_by_phone_in_both_stored_formats(self):
        self.client.force_login(self.admin_user)
        url = reverse('admin:authtoken_tokenproxy_changelist')
        for term, expected in (
            ('09123456789', {self.first.pk}),
            ('9123456789', {self.first.pk}),
            ('۰۹۳۵۶۵۴۳۲۱۰', {self.second.pk}),
            ('9356543210', {self.second.pk}),
            ('34567', {self.first.pk}),
            ('00000', set()),
            ('', {self.first.pk, self.second.pk}),
        ):
            with self.subTest(term=term):
                response = self.client.get(url, {'q': term})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    {token.user_id for token in response.context['cl'].result_list},
                    expected,
                )

        change_url = reverse('admin:authtoken_tokenproxy_change', args=[self.first.pk])
        self.assertEqual(self.client.get(change_url).status_code, 200)
