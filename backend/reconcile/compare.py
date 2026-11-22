from decimal import Decimal
from typing import Optional, List, Dict, Any
from django.db.models import Q
from reconcile.models import Location, SystemARecord, SystemBEntry

VALID_ORGS = {"ORG-A", "ORG-B"}
MASKED_EXTERNAL_LOCATION = "[EXTERNAL_LOCATION]"


def reconcile_for_org(
    org_id: str,
    reason_filter: Optional[str] = None,
    sort_field: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Reconciles System A and System B records for a specific tenant organization.
    
    Tenant Isolation & Security Rules:
    1. Organization ownership is strictly determined by Location.org_id.
    2. Only data owned by or relevant to the requesting org_id is retrieved.
    3. Cross-tenant cases (e.g. REC-1077 where System A is in ORG-A and System B is in ORG-B):
       - Visible to both organizations as a LOCATION_MISMATCH.
       - The other organization's internal location ID is NEVER disclosed;
         it is masked as '[EXTERNAL_LOCATION]' in both location and details.
    4. Separate disagreement items are produced for separate reasons.
    5. Legitimate splits (sum(B) == A.total_value) are exempt from DUPLICATE_IN_B.
    """
    if not org_id or org_id not in VALID_ORGS:
        raise ValueError(
            f"Invalid organization '{org_id}'. Valid organizations are: {', '.join(sorted(VALID_ORGS))}"
        )

    disagreements: List[Dict[str, Any]] = []

    # 1. Fetch System A records owned by this organization
    tenant_a_records = list(
        SystemARecord.objects.filter(location__org_id=org_id).select_related("location")
    )
    tenant_a_by_id = {rec.record_id: rec for rec in tenant_a_records}

    # 2. Fetch System B entries relevant to this organization:
    #    (a) entries physically located at this organization's locations, OR
    #    (b) entries whose record_ref links to this organization's System A records
    relevant_b_entries = list(
        SystemBEntry.objects.filter(
            Q(location__org_id=org_id) | Q(record_ref__in=tenant_a_by_id.keys())
        ).select_related("location")
    )

    # Group relevant B entries by normalized record_ref
    b_by_ref: Dict[str, List[SystemBEntry]] = {}
    for b in relevant_b_entries:
        b_by_ref.setdefault(b.record_ref, []).append(b)

    # 3. Process all System A records owned by this tenant
    for a in tenant_a_records:
        b_list = b_by_ref.get(a.record_id, [])

        # Check 1: MISSING_IN_B
        if not b_list:
            disagreements.append({
                "record_id": a.record_id,
                "reason": "MISSING_IN_B",
                "location": a.location_id,
                "a_value": str(a.total_value),
                "b_value": None,
                "difference": None,
                "details": "Record exists in System A but has no matching entries in System B",
                "a_date": str(a.event_date),
                "b_date": None,
                "b_entries": [],
            })
            continue

        # Check 2: VOIDED_RECORD
        # System A state is VOIDED and corresponding System B entries exist
        if a.state == "VOIDED":
            b_known_sum = sum(b.value for b in b_list if b.value is not None)
            disagreements.append({
                "record_id": a.record_id,
                "reason": "VOIDED_RECORD",
                "location": a.location_id,
                "a_value": str(a.total_value),
                "b_value": str(b_known_sum) if b_known_sum else None,
                "difference": None,
                "details": f"Transaction is VOIDED in System A, but {len(b_list)} active entry(s) exist in System B",
                "a_date": str(a.event_date),
                "b_date": str(b_list[0].recorded_on),
                "b_entries": [b.entry_id for b in b_list],
            })

        # Check 3: Value, Split, and Duplicate Checks
        if len(b_list) > 1:
            # Check if any entry has missing/blank value
            has_blank_value = any(b.value is None for b in b_list)
            if has_blank_value:
                # Missing amounts cannot be treated as zero or used to validate a split
                disagreements.append({
                    "record_id": a.record_id,
                    "reason": "DUPLICATE_IN_B",
                    "location": a.location_id,
                    "a_value": str(a.total_value),
                    "b_value": None,
                    "difference": None,
                    "details": "Multiple System B entries contain blank/missing values; cannot validate split",
                    "a_date": str(a.event_date),
                    "b_date": str(b_list[0].recorded_on),
                    "b_entries": [b.entry_id for b in b_list],
                })
            else:
                b_sum = sum(b.value for b in b_list)
                if b_sum == a.total_value:
                    # Legitimate Split: sum of B entries equals A's total_value.
                    # Do NOT flag as DUPLICATE_IN_B or VALUE_MISMATCH.
                    pass
                else:
                    # Multiple entries do not sum to total -> DUPLICATE_IN_B
                    diff = abs(a.total_value - b_sum)
                    disagreements.append({
                        "record_id": a.record_id,
                        "reason": "DUPLICATE_IN_B",
                        "location": a.location_id,
                        "a_value": str(a.total_value),
                        "b_value": str(b_sum),
                        "difference": str(diff),
                        "details": f"Multiple System B entries sum to {b_sum}, which differs from System A total {a.total_value}",
                        "a_date": str(a.event_date),
                        "b_date": str(b_list[0].recorded_on),
                        "b_entries": [b.entry_id for b in b_list],
                    })
        else:
            # Exactly one B entry
            b = b_list[0]
            if b.value is None:
                disagreements.append({
                    "record_id": a.record_id,
                    "reason": "VALUE_MISMATCH",
                    "location": a.location_id,
                    "a_value": str(a.total_value),
                    "b_value": None,
                    "difference": None,
                    "details": "System B entry has a blank or missing monetary value",
                    "a_date": str(a.event_date),
                    "b_date": str(b.recorded_on),
                    "b_entries": [b.entry_id],
                })
            elif b.value != a.total_value:
                diff = abs(a.total_value - b.value)
                disagreements.append({
                    "record_id": a.record_id,
                    "reason": "VALUE_MISMATCH",
                    "location": a.location_id,
                    "a_value": str(a.total_value),
                    "b_value": str(b.value),
                    "difference": str(diff),
                    "details": f"Value mismatch: System A total is {a.total_value}, System B recorded {b.value}",
                    "a_date": str(a.event_date),
                    "b_date": str(b.recorded_on),
                    "b_entries": [b.entry_id],
                })

        # Check 4: Location check for EVERY B entry (including split entries)
        for b in b_list:
            if b.location_id != a.location_id:
                # Mask location if it belongs to another organization
                b_loc_display = (
                    b.location_id if b.location.org_id == org_id else MASKED_EXTERNAL_LOCATION
                )
                diff = abs(a.total_value - b.value) if b.value is not None else None
                disagreements.append({
                    "record_id": a.record_id,
                    "reason": "LOCATION_MISMATCH",
                    "location": a.location_id,
                    "a_value": str(a.total_value),
                    "b_value": str(b.value) if b.value is not None else None,
                    "difference": str(diff) if diff is not None else None,
                    "details": f"Location mismatch: System A is at {a.location_id}, System B entry {b.entry_id} is at {b_loc_display}",
                    "a_date": str(a.event_date),
                    "b_date": str(b.recorded_on),
                    "b_entries": [b.entry_id],
                })

        # Check 5: Date check for EVERY B entry (including split entries)
        for b in b_list:
            if b.recorded_on != a.event_date:
                diff = abs(a.total_value - b.value) if b.value is not None else None
                disagreements.append({
                    "record_id": a.record_id,
                    "reason": "DATE_MISMATCH",
                    "location": a.location_id,
                    "a_value": str(a.total_value),
                    "b_value": str(b.value) if b.value is not None else None,
                    "difference": str(diff) if diff is not None else None,
                    "details": f"Date mismatch: System A event date is {a.event_date}, System B entry {b.entry_id} was recorded on {b.recorded_on}",
                    "a_date": str(a.event_date),
                    "b_date": str(b.recorded_on),
                    "b_entries": [b.entry_id],
                })

    # 4. Check System B entries located at this tenant's locations
    #    (a) Orphan entries (record_ref does not exist in any SystemARecord)
    #    (b) Cross-tenant entries (System B is at this tenant, but System A belongs to another org)
    tenant_b_entries = [b for b in relevant_b_entries if b.location.org_id == org_id]

    for b in tenant_b_entries:
        # Check if record_ref exists in System A anywhere in the database
        matching_a = SystemARecord.objects.filter(record_id=b.record_ref).select_related("location").first()

        if matching_a is None:
            # Genuine ORPHAN_IN_B
            disagreements.append({
                "record_id": b.record_ref,
                "reason": "ORPHAN_IN_B",
                "location": b.location_id,
                "a_value": None,
                "b_value": str(b.value) if b.value is not None else None,
                "difference": None,
                "details": f"System B entry {b.entry_id} references record '{b.record_ref}' which does not exist in System A",
                "a_date": None,
                "b_date": str(b.recorded_on),
                "b_entries": [b.entry_id],
            })
        elif matching_a.location.org_id != org_id:
            # Cross-tenant case viewed from System B's organization:
            # System B is at this tenant's location, but System A belongs to an external organization.
            # Mask System A's location to prevent leaking external location IDs!
            diff = abs(matching_a.total_value - b.value) if b.value is not None else None
            disagreements.append({
                "record_id": b.record_ref,
                "reason": "LOCATION_MISMATCH",
                "location": b.location_id,
                "a_value": str(matching_a.total_value),
                "b_value": str(b.value) if b.value is not None else None,
                "difference": str(diff) if diff is not None else None,
                "details": f"Location mismatch: System B entry {b.entry_id} is at {b.location_id}, System A record is at {MASKED_EXTERNAL_LOCATION}",
                "a_date": str(matching_a.event_date),
                "b_date": str(b.recorded_on),
                "b_entries": [b.entry_id],
            })

    # 5. Apply reason filtering if specified
    if reason_filter:
        disagreements = [d for d in disagreements if d["reason"] == reason_filter]

    # 6. Apply sorting if specified
    if sort_field:
        reverse = sort_field.startswith("-")
        clean_field = sort_field.lstrip("-")

        def get_sort_key(item: Dict[str, Any]):
            val = item.get(clean_field)
            if clean_field in ("difference", "a_value", "b_value"):
                if val is None:
                    # Place None values at the end regardless of direction
                    return (1, Decimal(0))
                try:
                    return (0, Decimal(val))
                except Exception:
                    return (0, Decimal(0))
            # Text fields sorting (e.g. record_id, reason, location)
            return (0, val or "")

        disagreements.sort(key=get_sort_key, reverse=reverse)

    return disagreements
