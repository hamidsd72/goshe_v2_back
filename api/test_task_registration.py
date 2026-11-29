"""Exercise worker startup in a fresh interpreter, without URL/test imports."""
import json
from pathlib import Path
import subprocess
import sys

from django.test import SimpleTestCase


class ReservationTaskRegistrationTests(SimpleTestCase):
    def check_startup(self, app_entry, with_worker=True):
        script = r'''
import json
import sys
from unittest.mock import patch
from django.conf import settings

settings.configure(
    SECRET_KEY='worker-startup-test-only',
    INSTALLED_APPS=[
        'django.contrib.auth', 'django.contrib.contenttypes',
        'account', sys.argv[1], 'call',
    ] + (['background_task'] if sys.argv[2] == 'yes' else []),
    DATABASES={'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}},
    AUTH_USER_MODEL='account.User',
    DEFAULT_AUTO_FIELD='django.db.models.BigAutoField',
    USE_TZ=True,
)

# Startup is registration only: fail on database access, enqueueing, or network I/O.
with patch('django.db.backends.utils.CursorWrapper.execute', side_effect=AssertionError('startup SQL')), \
     patch('django.db.backends.utils.CursorWrapper.executemany', side_effect=AssertionError('startup SQL')), \
     patch('requests.sessions.Session.request', side_effect=AssertionError('startup HTTP')):
    import django
    django.setup()
    if sys.argv[2] != 'yes':
        print(json.dumps({'tasks_imported': 'api.tasks' in sys.modules}))
        sys.exit(0)
    from background_task.tasks import tasks, autodiscover
    registered_at_setup = sorted(name for name in tasks._tasks if name.startswith('api.tasks.'))
    autodiscover()  # Same discovery as process_tasks, with no URL resolution.
    from django.apps import apps
    apps.get_app_config('api').ready()
    apps.get_app_config('api').ready()
    registered_after_discovery = sorted(name for name in tasks._tasks if name.startswith('api.tasks.'))
    queues = {name: tasks._tasks[name].queue for name in registered_after_discovery}
    print(json.dumps({'at_setup': registered_at_setup, 'after_discovery': registered_after_discovery,
                      'queues': queues}))
'''
        result = subprocess.run(
            [sys.executable, '-c', script, app_entry, 'yes' if with_worker else 'no'],
            cwd=str(Path(__file__).resolve().parent.parent),
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        if not with_worker:
            self.assertFalse(data['tasks_imported'])
            return
        expected = ['api.tasks.reservation_call', 'api.tasks.reservation_sms']
        self.assertEqual(data['at_setup'], expected)
        self.assertEqual(data['after_discovery'], expected)
        self.assertEqual(data['queues'], {name: 'reservations' for name in expected})

    def test_explicit_app_config_registers_tasks_before_worker_discovery(self):
        self.check_startup('api.apps.ApiConfig')

    def test_plain_app_entry_remains_compatible(self):
        self.check_startup('api')

    def test_api_only_settings_do_not_require_background_task_models(self):
        self.check_startup('api.apps.ApiConfig', with_worker=False)
