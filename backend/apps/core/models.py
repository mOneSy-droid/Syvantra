from django.db import models


class TimeStampedModel(models.Model):
    """Abstract base carrying created_at/updated_at — used by nearly every
    domain model so audit trails (who/when) are never an afterthought."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
