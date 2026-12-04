from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import include, path, reverse

from .admin import RedirectRouteAdmin
from .models import RedirectRoute


urlpatterns = [path('redirect-routes/', include('redirect.urls')), path('admin/', admin.site.urls)]


@override_settings(ROOT_URLCONF=__name__)
class RedirectRouteTests(TestCase):
    def test_lookup_uses_exact_path_and_allows_anonymous_visitors(self):
        RedirectRoute.objects.create(source_path='/category/first', destination_path='/category/second')
        url = reverse('redirect:lookup')
        self.assertEqual(url, '/redirect-routes/lookup/')
        response = self.client.get(url, {'path': '/category/first'}, HTTP_AUTHORIZATION='Token stale')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'destination': '/category/second'})
        self.assertEqual(response['Cache-Control'], 'no-store')
        for source in ('/category/third', '/category/first/', '/category/First', '//example.com', ''):
            with self.subTest(source=source):
                response = self.client.get(url, {'path': source})
                self.assertEqual(response.json(), {'destination': None})
        self.assertEqual(self.client.post(url).status_code, 405)

    def test_admin_creates_rule_and_lookup_accepts_encoded_persian_slug(self):
        user = get_user_model().objects.create_user(username='9125550001', is_staff=True, is_superuser=True)
        self.client.force_login(user)
        response = self.client.post(reverse('admin:redirect_redirectroute_add'), {
            'source_path': '/category/روان',
            'destination_path': '/category/second',
        })
        self.assertRedirects(response, reverse('admin:redirect_redirectroute_changelist'))
        response = self.client.get(reverse('redirect:lookup'), {
            'path': '/category/%d8%b1%d9%88%d8%a7%d9%86',
        })
        self.assertEqual(response.json(), {'destination': '/category/second'})

    def test_admin_validates_paths_and_rejects_duplicates_and_self_redirects(self):
        form_class = RedirectRouteAdmin(RedirectRoute, admin.site).get_form(None)
        RedirectRoute.objects.create(source_path='/taken', destination_path='/about')
        for destination in ('https://example.com/', '//example.com', '/\\example.com', '/.%2e/about',
                            '/about?q=x', '/about#section', '/first'):
            with self.subTest(destination=destination):
                form = form_class(data={'source_path': '/first', 'destination_path': destination})
                self.assertFalse(form.is_valid())
                self.assertIn('destination_path', form.errors)
        form = form_class(data={'source_path': '/taken', 'destination_path': '/second'})
        self.assertFalse(form.is_valid())
        self.assertIn('source_path', form.errors)
