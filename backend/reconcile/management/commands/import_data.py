import csv
from pathlib import Path
from django.conf import settings
from django.db import transaction
from django.core.management.base import BaseCommand, CommandError
from reconcile.models import Location, SystemARecord, SystemBEntry
from reconcile.cleaning import clean_reference, clean_monetary_value


class Command(BaseCommand):
    help = "Imports dataset CSVs (locations, system_a, system_b) from DealerOS/datasets directory with atomic transaction."

    def add_arguments(self, parser):
        parser.add_argument(
            "--datasets-dir",
            type=str,
            default=None,
            help="Optional custom datasets directory path for testing."
        )

    def handle(self, *args, **options):
        custom_dir = options.get("datasets_dir")
        datasets_dir = Path(custom_dir) if custom_dir else settings.DATASETS_DIR
        self.stdout.write(self.style.NOTICE(f"Datasets directory: {datasets_dir}"))

        loc_file = datasets_dir / "locations.csv"
        sys_a_file = datasets_dir / "system_a.csv"
        sys_b_file = datasets_dir / "system_b.csv"

        # Step 0: Path and existence validation
        for file_path in [loc_file, sys_a_file, sys_b_file]:
            if not file_path.exists():
                raise CommandError(f"Required dataset file missing: {file_path}")

        # Step 1-3: Perform complete atomic import
        self.stdout.write(self.style.NOTICE("Beginning atomic transaction for all datasets..."))
        try:
            with transaction.atomic():
                loc_stats = self.import_locations(loc_file)
                sys_a_stats = self.import_system_a(sys_a_file)
                sys_b_stats = self.import_system_b(sys_b_file)
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"\nImport aborted! Transaction rolled back due to error: {e}"))
            raise e

        # Final Verification & Summary
        self.stdout.write(self.style.SUCCESS("\n=========================================="))
        self.stdout.write(self.style.SUCCESS("        DATA IMPORT COMPLETE SUMMARY      "))
        self.stdout.write(self.style.SUCCESS("=========================================="))

        for name, stats in [("Locations", loc_stats), ("System A", sys_a_stats), ("System B", sys_b_stats)]:
            accounted = stats["created"] + stats["updated"] + stats["skipped"]
            if stats["read"] != accounted:
                raise CommandError(
                    f"Integrity check failed for {name}: Read ({stats['read']}) != Accounted ({accounted})"
                )
            self.stdout.write(
                f"{name:11}: Read={stats['read']:3}, Created={stats['created']:3}, Updated={stats['updated']:3}, Skipped={stats['skipped']:3}"
            )

        self.stdout.write(f"System A Details: Blank Actor ID={sys_a_stats['blank_actor']}")
        self.stdout.write(
            f"System B Details: References Normalized={sys_b_stats['normalized_refs']}, Blank Values={sys_b_stats['blank_values']}"
        )

        total_read = loc_stats["read"] + sys_a_stats["read"] + sys_b_stats["read"]
        total_created = loc_stats["created"] + sys_a_stats["created"] + sys_b_stats["created"]
        total_updated = loc_stats["updated"] + sys_a_stats["updated"] + sys_b_stats["updated"]
        total_skipped = loc_stats["skipped"] + sys_a_stats["skipped"] + sys_b_stats["skipped"]
        total_saved = total_created + total_updated

        if total_skipped > 0:
            raise CommandError(f"Import finished with {total_skipped} skipped rows. 246/246 integrity not satisfied!")

        self.stdout.write(self.style.SUCCESS(
            f"Total Rows Accounted For: {total_saved} / {total_read} (Created: {total_created}, Updated: {total_updated}, Skipped: {total_skipped})"
        ))

    def import_locations(self, file_path: Path):
        stats = {"read": 0, "created": 0, "updated": 0, "skipped": 0}
        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):
                stats["read"] += 1
                loc_id = row.get("location_id", "").strip()
                org_id = row.get("org_id", "").strip()
                name = row.get("location_name", "").strip()

                if not loc_id or not org_id:
                    stats["skipped"] += 1
                    raise CommandError(
                        f"Row {row_num} in {file_path.name}: missing required location_id or org_id: {row}"
                    )

                obj, created = Location.objects.update_or_create(
                    location_id=loc_id,
                    defaults={
                        "org_id": org_id,
                        "name": name,
                    }
                )
                if created:
                    stats["created"] += 1
                else:
                    stats["updated"] += 1
        return stats

    def import_system_a(self, file_path: Path):
        stats = {"read": 0, "created": 0, "updated": 0, "skipped": 0, "blank_actor": 0}
        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):
                stats["read"] += 1
                rec_id = row.get("record_id", "").strip()
                loc_id = row.get("location_id", "").strip()
                event_date = row.get("event_date", "").strip()
                cat_code = row.get("category_code", "").strip()
                raw_actor = row.get("actor_id", "").strip()
                actor_id = raw_actor if raw_actor else None
                if actor_id is None:
                    stats["blank_actor"] += 1

                raw_base = row.get("base_value")
                raw_adj = row.get("adjustment")
                raw_total = row.get("total_value")

                base_val = clean_monetary_value(raw_base)
                adjustment = clean_monetary_value(raw_adj)
                total_val = clean_monetary_value(raw_total)

                state = row.get("state", "CONFIRMED").strip()

                # Validation of required fields
                if not rec_id:
                    stats["skipped"] += 1
                    raise CommandError(f"Row {row_num} in {file_path.name}: missing required record_id: {row}")

                if base_val is None:
                    stats["skipped"] += 1
                    raise CommandError(
                        f"Row {row_num} in {file_path.name}: invalid or missing required base_value '{raw_base}' for record '{rec_id}'"
                    )

                if adjustment is None:
                    stats["skipped"] += 1
                    raise CommandError(
                        f"Row {row_num} in {file_path.name}: invalid or missing required adjustment '{raw_adj}' for record '{rec_id}'"
                    )

                if total_val is None:
                    stats["skipped"] += 1
                    raise CommandError(
                        f"Row {row_num} in {file_path.name}: invalid or missing required total_value '{raw_total}' for record '{rec_id}'"
                    )

                try:
                    location = Location.objects.get(location_id=loc_id)
                except Location.DoesNotExist:
                    stats["skipped"] += 1
                    raise CommandError(
                        f"Row {row_num} in {file_path.name}: referenced location '{loc_id}' does not exist in Location table for record '{rec_id}'"
                    )

                obj, created = SystemARecord.objects.update_or_create(
                    record_id=rec_id,
                    defaults={
                        "location": location,
                        "event_date": event_date,
                        "category_code": cat_code,
                        "actor_id": actor_id,
                        "base_value": base_val,
                        "adjustment": adjustment,
                        "total_value": total_val,
                        "state": state,
                    }
                )
                if created:
                    stats["created"] += 1
                else:
                    stats["updated"] += 1
        return stats

    def import_system_b(self, file_path: Path):
        stats = {"read": 0, "created": 0, "updated": 0, "skipped": 0, "normalized_refs": 0, "blank_values": 0}
        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):
                stats["read"] += 1
                entry_id = row.get("entry_id", "").strip()
                raw_ref = row.get("record_ref", "")
                norm_ref = clean_reference(raw_ref)
                if raw_ref.strip() != (norm_ref or ""):
                    stats["normalized_refs"] += 1

                loc_id = row.get("location_id", "").strip()
                recorded_on = row.get("recorded_on", "").strip()
                val_raw = row.get("value", "")
                val_clean = clean_monetary_value(val_raw)
                if val_clean is None:
                    stats["blank_values"] += 1

                label = row.get("label", "").strip()

                if not entry_id:
                    stats["skipped"] += 1
                    raise CommandError(f"Row {row_num} in {file_path.name}: missing required entry_id: {row}")

                try:
                    location = Location.objects.get(location_id=loc_id)
                except Location.DoesNotExist:
                    stats["skipped"] += 1
                    raise CommandError(
                        f"Row {row_num} in {file_path.name}: referenced location '{loc_id}' does not exist in Location table for entry '{entry_id}'"
                    )

                # Store clean reference if available, or empty string if blank
                clean_ref_to_save = norm_ref if norm_ref is not None else ""

                obj, created = SystemBEntry.objects.update_or_create(
                    entry_id=entry_id,
                    defaults={
                        "record_ref_raw": raw_ref,
                        "record_ref": clean_ref_to_save,
                        "location": location,
                        "recorded_on": recorded_on,
                        "value_raw": val_raw,
                        "value": val_clean,
                        "label": label,
                    }
                )
                if created:
                    stats["created"] += 1
                else:
                    stats["updated"] += 1
        return stats
