from django.db import models


class NetworkRequest(models.Model):
    url = models.URLField(max_length=2048)
    method = models.CharField(max_length=10, default="GET")
    status_code = models.IntegerField(null=True, blank=True)

    dns_time_ms = models.FloatField(null=True, blank=True)
    tcp_time_ms = models.FloatField(null=True, blank=True)
    tls_time_ms = models.FloatField(null=True, blank=True)
    http_time_ms = models.FloatField(null=True, blank=True)
    total_time_ms = models.FloatField(null=True, blank=True)

    final_url = models.URLField(max_length=2048, null=True, blank=True)
    http_version = models.CharField(max_length=20, blank=True)
    response_headers = models.JSONField(default=dict, blank=True)
    response_body_bytes = models.PositiveBigIntegerField(null=True, blank=True)
    resolved_addresses = models.JSONField(default=list, blank=True)
    selected_address = models.GenericIPAddressField(null=True, blank=True)
    selected_address_family = models.CharField(max_length=5, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.method} {self.url} ({self.status_code})"


class NetworkEvent(models.Model):
    request = models.ForeignKey(NetworkRequest, on_delete=models.CASCADE, related_name="events")
    sequence = models.PositiveIntegerField()
    stage = models.CharField(max_length=50)
    message = models.TextField()
    duration_ms = models.FloatField(null=True, blank=True)
    success = models.BooleanField(null=True, blank=True)
    error = models.TextField(blank=True)

    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sequence"]
        constraints = [
            models.UniqueConstraint(
                fields=["request", "sequence"],
                name="unique_event_sequence_per_request",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.sequence}. {self.stage}: {self.message[:50]}"
