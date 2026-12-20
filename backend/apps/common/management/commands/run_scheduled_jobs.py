from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.finance.services import generate_monthly_invoices, send_fee_reminders
from apps.learning.services import run_assignment_reminders


class Command(BaseCommand):
    help = "Hourly jobs: assignment reminders and late alerts; daily fee reminders; monthly invoices."

    def add_arguments(self, parser):
        parser.add_argument("--daily", action="store_true", help="Also send overdue-fee reminders")
        parser.add_argument("--monthly", action="store_true", help="Also generate this month's invoices")

    def handle(self, *args, **opts):
        reminded, alerted = run_assignment_reminders()
        self.stdout.write(f"Assignment reminders: {reminded}, missed-task alerts: {alerted}")
        if opts["daily"]:
            self.stdout.write(f"Fee reminders: {send_fee_reminders()}")
        if opts["monthly"]:
            self.stdout.write(f"Invoices created: {generate_monthly_invoices(timezone.localdate())}")
