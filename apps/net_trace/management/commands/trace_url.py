from django.core.management.base import BaseCommand, CommandError

from net_trace.formatters import print_trace
from net_trace.services import save_trace, trace_url


class Command(BaseCommand):
    help = "Trace an HTTP or HTTPS URL, save the result, and display it."

    def add_arguments(self, parser):
        parser.add_argument(
            "url",
            help="HTTP or HTTPS URL to request, for example https://example.com",
        )

    def handle(self, *args, **options):
        url = options["url"]

        try:
            result = trace_url(url)
        except ValueError as exc:
            raise CommandError(str(exc)) from exc

        request = save_trace(result)
        print_trace(result)
        self.stdout.write(self.style.SUCCESS(f"Saved trace as NetworkRequest #{request.pk}"))
