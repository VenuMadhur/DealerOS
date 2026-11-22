from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from reconcile.compare import reconcile_for_org, VALID_ORGS, VALID_REASONS

SORT_ALLOWLIST = {
    "difference", "-difference",
    "a_value", "-a_value",
    "b_value", "-b_value",
    "record_id", "-record_id",
    "reason", "-reason",
    "location", "-location",
    "a_date", "-a_date",
    "b_date", "-b_date",
}


class DisagreementListView(APIView):
    """
    API View to list reconciliation disagreements for a specific tenant organization.
    
    Endpoint:
        GET /api/disagreements/
        
    Query Parameters:
        - org (required): 'ORG-A' or 'ORG-B'
        - reason (optional): One of VALID_REASONS
        - sort (optional): One of SORT_ALLOWLIST
        
    Behavior:
        - total_disagreements and summary counts are computed dynamically from the
          complete organization dataset before any reason filtering is applied.
        - reason filter applies strictly to the 'results' list.
        - Full backend tenant isolation: cross-tenant location IDs are always masked.
    """

    def get(self, request, *args, **kwargs):
        org = request.query_params.get("org")
        reason = request.query_params.get("reason")
        sort = request.query_params.get("sort")

        # 1. Validate required 'org' query parameter
        if not org:
            return Response(
                {
                    "error": f"Missing required query parameter 'org'. Allowed values: {', '.join(sorted(VALID_ORGS))}"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if org not in VALID_ORGS:
            return Response(
                {
                    "error": f"Invalid organization '{org}'. Allowed values: {', '.join(sorted(VALID_ORGS))}"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 2. Validate optional 'reason' query parameter
        if reason and reason not in VALID_REASONS:
            return Response(
                {
                    "error": f"Invalid reason filter '{reason}'. Allowed reasons: {', '.join(sorted(VALID_REASONS))}"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 3. Validate optional 'sort' query parameter
        if sort and sort not in SORT_ALLOWLIST:
            return Response(
                {
                    "error": f"Invalid sort field '{sort}'. Allowed sort fields: {', '.join(sorted(SORT_ALLOWLIST))}"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 4. Fetch complete disagreements for the tenant using the comparison engine
        all_disagreements = reconcile_for_org(org_id=org, reason_filter=None, sort_field=sort)

        # 5. Calculate summary metrics dynamically across the complete set of disagreements
        summary = {r: 0 for r in sorted(VALID_REASONS)}
        for d in all_disagreements:
            summary[d["reason"]] += 1

        total_disagreements = len(all_disagreements)

        # 6. Apply optional reason filter strictly to the 'results' list
        if reason:
            results = [d for d in all_disagreements if d["reason"] == reason]
        else:
            results = all_disagreements

        return Response(
            {
                "org_id": org,
                "total_disagreements": total_disagreements,
                "summary": summary,
                "results": results,
            },
            status=status.HTTP_200_OK,
        )
