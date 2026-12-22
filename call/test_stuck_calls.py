from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.utils import timezone

from call.models import CallLog


@override_settings(CALL_ALERT_ADMIN_PHONE=["09120000001", "09120000002"],
                   MELIPAYAMAK_OTP_TOKEN="test", MELIPAYAMAK_OTP_TIMEOUT=10)
class StuckCallTests(TestCase):
    def setUp(self):
        self.now = timezone.now()
        provider = patch("account.services.requests.post")
        self.post = provider.start()
        self.addCleanup(provider.stop)
        self.post.return_value.json.return_value = {"recId": 123}

    def add_call(self, minutes, status="کد 1 در حال تماس", amount=None):
        row = CallLog.objects.create(type=status, call_amount=amount)
        CallLog.objects.filter(pk=row.pk).update(created_at=self.now - timedelta(minutes=minutes))

    def check_calls(self, *args):
        output = StringIO()
        with patch("call.management.commands.check_stuck_calls.timezone.now", return_value=self.now):
            call_command("check_stuck_calls", *args, stdout=output)
        return output.getvalue()

    def test_excludes_recent_settled_and_unrelated(self):
        self.add_call(59)
        self.add_call(90, amount=0)
        self.add_call(90, amount=100)
        self.add_call(90, "reservation:dialing")
        self.add_call(90, "admin edit")
        self.assertIn("stuck_calls=0", self.check_calls())
        self.post.assert_not_called()

    def test_one_count_per_admin_every_run_without_changing_calls(self):
        self.add_call(60)
        self.add_call(75, "در حال تماس")
        self.add_call(90, "رزرو در حال تماس")
        before = list(CallLog.objects.order_by("pk").values())
        for _ in range(2):
            self.assertIn("accepted=2 failed=0", self.check_calls())
        self.assertEqual([item.kwargs["json"] for item in self.post.call_args_list], [
            {"to": phone, "bodyId": 626403, "args": ["3"]}
            for phone in ["09120000001", "09120000002"] * 2
        ])
        self.assertEqual(before, list(CallLog.objects.order_by("pk").values()))

    def test_partial_failure_continues_and_returns_error(self):
        self.add_call(61)
        self.post.return_value.json.side_effect = [{"recId": -1}, {"recId": 123}]
        with self.assertRaises(CommandError):
            self.check_calls()
        self.assertEqual(self.post.call_count, 2)
        self.assertEqual(self.post.call_args.kwargs["json"]["to"], "09120000002")

    @override_settings(CALL_ALERT_ADMIN_PHONE=[])
    def test_no_recipients_and_dry_run(self):
        self.add_call(80)
        self.assertIn("stuck_calls=1", self.check_calls("--dry-run"))
        with self.assertRaisesMessage(CommandError, "CALL_ALERT_ADMIN_PHONE"):
            self.check_calls()
        self.post.assert_not_called()
