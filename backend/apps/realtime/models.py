from django.db import models


class WinProbabilitySnapshot(models.Model):
    """Every push to spectators is also persisted — needed for the
    "biggest comeback" detector (spec §13.5), which scans a match's
    snapshot history after it ends rather than tracking a running min in
    memory (safe across worker restarts / multiple match servers)."""

    match = models.ForeignKey("matches.Match", related_name="win_probability_snapshots", on_delete=models.CASCADE)
    round_number = models.PositiveIntegerField()
    team_a_probability = models.FloatField(help_text="0.0-1.0, team A's live win probability.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["match_id", "round_number"]

    def __str__(self):
        return f"Match #{self.match_id} r{self.round_number}: A={self.team_a_probability:.2f}"
