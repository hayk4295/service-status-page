# Service Status Page

Turn a local JSON service inventory and incident history into a self-contained static status page. No requests, JavaScript, external fonts, or other dependencies. The source is operator-supplied; the page does not claim to monitor endpoints.

Requires Python 3.10+. Run:

    python status_page.py --input services.json --output status.html

Open the generated HTML locally. The output filename must not exist. Services accept operational, maintenance, degraded, partial_outage, and major_outage; the overall status reflects the highest service severity in that order. Incidents are displayed newest first, with UTC timestamps; use ISO timestamps with a timezone. Text fields are displayed literally and escaped. Review incident text for sensitive details before sharing it.

Exit 0 on success or 2 for invalid input or unavailable output. The input is limited to 256 KiB, 100 services, and 100 incidents.

## Exercise

Copy the example, change Order lookup to operational and the Report export from maintenance to operational, and generate a second file. Check that its overall status changes to operational while incident history remains visible.

## Tests

    python -m unittest discover -v
