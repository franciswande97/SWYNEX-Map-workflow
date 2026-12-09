import argparse
import csv
import json
import re
from pathlib import Path

ALLOWED_SEGMENTS = {"Small business", "Mid-market", "Enterprise"}
ALLOWED_STATUSES = {"open", "pending", "closed"}
EVENT_ID_RE = re.compile(r"^EVENT-\d{4}$")
LEAD_ID_RE = re.compile(r"^LEAD-\d{4}$")
REQUIRED_FIELDS = ["event_id", "lead_id", "segment", "status", "attempt"]


def validate_and_parse_row(raw_row: dict, row_num: int) -> tuple[dict, list[str]]:
    errors = []

    # Check missing keys or empty/whitespace values without silently replacing them
    values = {}
    for field in REQUIRED_FIELDS:
        if field not in raw_row or raw_row[field] is None:
            errors.append(f"missing_field:{field}")
            values[field] = ""
        else:
            val_str = str(raw_row[field]).strip()
            if val_str == "":
                errors.append(f"empty_value:{field}")
            values[field] = val_str

    event_id = values["event_id"]
    if event_id and not EVENT_ID_RE.match(event_id):
        errors.append(f"invalid_format:event_id={event_id}")

    lead_id = values["lead_id"]
    if lead_id and not LEAD_ID_RE.match(lead_id):
        errors.append(f"invalid_format:lead_id={lead_id}")

    segment = values["segment"]
    if segment and segment not in ALLOWED_SEGMENTS:
        errors.append(f"invalid_value:segment={segment}")

    status = values["status"]
    if status and status not in ALLOWED_STATUSES:
        errors.append(f"invalid_value:status={status}")

    attempt_raw = values["attempt"]
    attempt_int = None
    if attempt_raw != "":
        # Reject booleans or non-integer strings
        if isinstance(raw_row.get("attempt"), bool) or not re.fullmatch(r"-?\d+", attempt_raw):
            errors.append(f"invalid_type:attempt={attempt_raw}")
        else:
            attempt_int = int(attempt_raw)
            if not (1 <= attempt_int <= 5):
                errors.append(f"out_of_range:attempt={attempt_int}")

    parsed = {
        "row_number": row_num,
        "event_id": event_id,
        "lead_id": lead_id,
        "segment": segment,
        "status": status,
        "attempt": attempt_raw,
    }
    return parsed, errors


def determine_routing(parsed: dict, errors: list[str]) -> tuple[str, str]:
    if errors:
        return "INVALID_INPUT", "Data Hygiene / Dead-Letter Log"

    status = parsed["status"]
    segment = parsed["segment"]
    attempt = int(parsed["attempt"])

    if status == "closed":
        return "ARCHIVED_NO_ROUTE", "No Owner (Closed Archive)"

    if status == "pending":
        if attempt == 5:
            return "ESCALATE_MANUAL_REVIEW", "Sales Ops / RevOps Escalation Queue"
        return "RETRY_QUEUE", "Automated Follow-Up / Sequence Queue"

    # status == "open"
    owner_map = {
        "Enterprise": "Enterprise AE Queue",
        "Mid-market": "Mid-Market Sales Queue",
        "Small business": "SMB Inbound Queue",
    }
    return "ROUTED_ACTIVE", owner_map[segment]


def load_records(input_path: Path) -> list[dict]:
    suffix = input_path.suffix.lower()
    if suffix == ".csv":
        with input_path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                raise ValueError("CSV file has no header row.")
            missing_cols = [c for c in REQUIRED_FIELDS if c not in reader.fieldnames]
            if missing_cols:
                raise ValueError(f"Missing required CSV columns: {missing_cols}")
            return list(reader)
    elif suffix == ".json":
        with input_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("JSON input must be a list of lead event objects.")
        return data
    else:
        raise ValueError(f"Unsupported input file type: {suffix}")


def process_file(input_path: Path, output_csv_path: Path) -> list[dict]:
    records = load_records(input_path)
    results = []

    for idx, raw_row in enumerate(records, start=1):
        parsed, errors = validate_and_parse_row(raw_row, idx)
        routing_state, owner_queue = determine_routing(parsed, errors)
        results.append({
            **parsed,
            "routing_state": routing_state,
            "owner_queue": owner_queue,
            "validation_status": "PASS" if not errors else "FAIL",
            "validation_errors": "; ".join(errors),
        })

    output_csv_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "row_number",
        "event_id",
        "lead_id",
        "segment",
        "status",
        "attempt",
        "routing_state",
        "owner_queue",
        "validation_status",
        "validation_errors",
    ]
    with output_csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate and route simulated lead events (Task 1).")
    parser.add_argument("--input", required=True, help="Path to input CSV or JSON file")
    parser.add_argument("--output", required=True, help="Path to output CSV file")
    args = parser.parse_args()

    rows = process_file(Path(args.input), Path(args.output))
    total = len(rows)
    passed = sum(1 for r in rows if r["validation_status"] == "PASS")
    failed = total - passed
    print(f"Processed {total} records -> PASS: {passed}, FAIL: {failed} | Output: {args.output}")


if __name__ == "__main__":
    main()