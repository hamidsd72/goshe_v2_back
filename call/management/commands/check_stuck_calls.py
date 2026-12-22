from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from account.services import SmsDeliveryError, send_pattern_sms
from call.models import CallLog


PATTERN_ID = 626403


class Command(BaseCommand):
    help = "Notify admins of unsettled calls still marked as calling after one hour."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Count only, without SMS.")

    def handle(self, *args, **options):
        now = timezone.now()
        count = CallLog.objects.filter(
            type__contains="در حال تماس",
            created_at__lte=now - timedelta(hours=1),
            call_amount__isnull=True,
        ).count()
        self.stdout.write("{} stuck_calls={}".format(now.isoformat(), count))
        if options["dry_run"]:
            return

        recipients = settings.CALL_ALERT_ADMIN_PHONE
        if not recipients:
            raise CommandError("CALL_ALERT_ADMIN_PHONE is empty")
        if not count:
            return

        failed = 0
        for number in recipients:
            try:
                send_pattern_sms(number, PATTERN_ID, [str(count)])
            except SmsDeliveryError:
                failed += 1

        self.stdout.write("accepted={} failed={}".format(len(recipients) - failed, failed))
        if failed:
            raise CommandError("Some call alert messages were not confirmed")
