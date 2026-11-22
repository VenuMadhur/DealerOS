import csv
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from reconcile.models import Location, SystemARecord, SystemBEntry
from reconcile.cleaning import clean_reference, clean_monetary_value


class Command(BaseCommand):
    help = "Imports dataset CSVs (locations, system_a, system_b) from DealerOS/datasets directory."

    def handle(self, *args, **options):
        datasets_dir = settings.DATASETS_DIR
        self.stdout.write(self.style.NOTICE(f"Datasets directory: {datasets_dir}"))

        loc_file = datasets_dir / "locations.csv"
        sys_a_file = datasets_dir / "system_a.csv"
        sys_b_file = datasets_dir / "system_b.csv"

        # Step 0: Path and existence validation
        for file_path in [loc_file, sys_a_file, sys_b_file]:
            if not file_path.exists():
                raise CommandError(f"Required dataset file missing: {file_path}")

        # Step 1: Import Locations
        self.stdout.write(self.style.NOTICE("\n--- Importing Locations ---"))
        loc_stats = self.import_locations(loc_file)

        # Step 2: Import System A Records
        self.stdout.write(self.style.NOTICE("\n--- Importing System A Records ---"))
        sys_a_stats = self.import_system_a(sys_a_file)

        # Step 3: Import System B Entries
        self.stdout.write(self.style.NOTICE("\n--- Importing System B Entries ---"))
        sys_b_stats = self.import_system_b(sys_b_file)

        # Final Summary
        self.stdout.write(self.style.SUCCESS("\n=========================================="))
        self.stdout.write(self.style.SUCCESS("        DATA IMPORT COMPLETE SUMMARY      "))
        self.stdout.write(self.style.SUCCESS("=========================================="))
        self.stdout.write(
            f"Locations:  Read={loc_stats['read']}, Created={loc_stats['created']}, Updated={loc_stats['updated']}"
        )
        self.stdout.write(
            f"System A:   Read={sys_a_stats['read']}, Created={sys_a_stats['created']}, Updated={sys_a_stats['updated']}, Blank Actor={sys_a_stats['blank_actor']}"
        )
        self.stdout.write(
            f"System B:   Read={sys_b_stats['read']}, Created={sys_b_stats['created']}, Updated={sys_b_stats['updated']}"
        )
        self.stdout.write(
            f"System B Stats: References Normalized={sys_b_stats['normalized_refs']}, Blank Values={sys_b_stats['blank_values']}"
        )

        total_read = loc_stats['read'] + sys_a_stats['read'] + sys_b_stats['read']
        total_saved = (
            (loc_stats['created'] + loc_stats['updated']) +
            (sys_a_stats['created'] + sys_a_stats['updated']) +
            (sys_b_stats['created'] + sys_b_stats['updated'])
        )
        self.stdout.write(self.style.SUCCESS(f"Total Rows Accounted For: {total_saved} / {total_read} (Expected 246)"))

    def import_locations(self, file_path: Path):
        stats = {"read": 0, "created": 0, "updated": 0}
        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):
                stats["read"] += 1
                loc_id = row.get("location_id", "").strip()
                org_id = row.get("org_id", "").strip()
                name = row.get("location_name", "").strip()

                if not loc_id or not org_id:
                    self.stderr.write(f"Row {row_num} in locations.csv missing required fields: {row}")
                    continue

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
        stats = {"read": 0, "created": 0, "updated": 0, "blank_actor": 0}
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

                base_val = clean_monetary_value(row.get("base_value"))
                adjustment = clean_monetary_value(row.get("adjustment"))
                total_val = clean_monetary_value(row.get("total_value"))
                state = row.get("state", "CONFIRMED").strip()

                try:
                    location = Location.objects.get(location_id=loc_id)
                except Location.DoesNotExist:
                    self.stderr.write(f"Row {row_num} in system_a.csv references unknown location '{loc_id}'")
                    continue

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
        stats = {"read": 0, "created": 0, "updated": 0, "normalized_refs": 0, "blank_values": 0}
        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):
                stats["read"] += 1
                entry_id = row.get("entry_id", "").strip()
                raw_ref = row.get("record_ref", "")
                norm_ref = clean_reference(raw_ref)
                if raw_ref.strip() != norm_ref:
                    stats["normalized_refs"] += 1

                loc_id = row.get("location_id", "").strip()
                recorded_on = row.get("recorded_on", "").strip()
                val_raw = row.get("value", "")
                val_clean = clean_monetary_value(val_raw)
                if val_clean is None:
                    stats["blank_values"] += 1

                label = row.get("label", "").strip()

                try:
                    location = Location.objects.get(location_id=loc_id)
                except Location.DoesNotExist:
                    self.stderr.write(f"Row {row_num} in system_b.csv references unknown location '{loc_id}'")
                    continue

                obj, created = SystemBEntry.objects.update_or_create(
                    entry_id=entry_id,
                    defaults={
                        "record_ref_raw": raw_ref,
                        "record_ref": norm_ref or raw_ref.strip(),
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
