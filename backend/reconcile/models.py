from django.db import models


class Location(models.Model):
    """
    Represents a dealership location.
    Authoritative source for tenant ownership (ORG-A or ORG-B).
    """
    location_id = models.CharField(max_length=20, primary_key=True)
    org_id = models.CharField(max_length=20, db_index=True)
    name = models.CharField(max_length=100)

    class Meta:
        verbose_name = "Location"
        verbose_name_plural = "Locations"

    def __str__(self):
        return f"{self.location_id} ({self.org_id}) - {self.name}"


class SystemARecord(models.Model):
    """
    Records imported from System A (the primary source of truth for transactions).
    """
    record_id = models.CharField(max_length=30, primary_key=True)
    location = models.ForeignKey(
        Location,
        on_delete=models.PROTECT,
        related_name="system_a_records",
        db_column="location_id"
    )
    event_date = models.DateField()
    category_code = models.CharField(max_length=20)
    actor_id = models.CharField(max_length=30, null=True, blank=True)
    base_value = models.DecimalField(max_digits=14, decimal_places=2)
    adjustment = models.DecimalField(max_digits=14, decimal_places=2)
    total_value = models.DecimalField(max_digits=14, decimal_places=2)
    state = models.CharField(max_length=20, default="CONFIRMED")

    class Meta:
        verbose_name = "System A Record"
        verbose_name_plural = "System A Records"

    def __str__(self):
        return f"{self.record_id} | Total: {self.total_value} | State: {self.state}"


class SystemBEntry(models.Model):
    """
    Entries imported from System B (external or downstream journal entries).
    Notice:
    1. record_ref is NOT unique: allows multiple entries (splits or duplicates) per record.
    2. No ForeignKey to SystemARecord: allows orphan entries to be stored safely.
    3. value is nullable: preserves records with blank or unparseable monetary amounts.
    4. Both raw and cleaned versions of reference and value are preserved.
    """
    entry_id = models.CharField(max_length=30, primary_key=True)
    record_ref_raw = models.CharField(max_length=50, blank=True)
    record_ref = models.CharField(max_length=30, blank=True, db_index=True)
    location = models.ForeignKey(
        Location,
        on_delete=models.PROTECT,
        related_name="system_b_entries",
        db_column="location_id"
    )
    recorded_on = models.DateField()
    value_raw = models.CharField(max_length=50, blank=True)
    value = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    label = models.CharField(max_length=150, blank=True)

    class Meta:
        verbose_name = "System B Entry"
        verbose_name_plural = "System B Entries"

    def __str__(self):
        return f"{self.entry_id} -> {self.record_ref} | Value: {self.value}"
