
import csv
import json
import ssl
import os
from getpass import getpass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_URL = "https://192.168.1.30:8443/apis/default/api"
CSV_FILE = Path.home() / "healthcare-homelab/tools/synthea/output_bulk/csv/patients.csv"
LOG_FILE = Path.home() / ".openemr-synthea-imported.jsonl"

SSL_CONTEXT = ssl._create_unverified_context()


def api_request(payload, token):
    request = Request(
        BASE_URL + "/patient",
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(request, context=SSL_CONTEXT, timeout=30) as response:
            body = response.read().decode()
            return response.status, json.loads(body) if body else {}

    except HTTPError as error:
        body = error.read().decode()
        try:
            body = json.loads(body)
        except json.JSONDecodeError:
            pass
        return error.code, body

    except URLError as error:
        raise RuntimeError(f"Connection failed: {error}") from error


def make_payload(patient):
    sex_value = patient["GENDER"].strip().upper()
    sex = {"M": "Male", "F": "Female"}.get(sex_value)

    if not sex:
        raise ValueError(f"Unexpected gender value: {sex_value}")

    payload = {
        "title": patient["PREFIX"].strip(),
        "fname": patient["FIRST"].strip(),
        "mname": patient["MIDDLE"].strip(),
        "lname": patient["LAST"].strip(),
        "DOB": patient["BIRTHDATE"].strip(),
        "sex": sex,
        "street": patient["ADDRESS"].strip(),
        "city": patient["CITY"].strip(),
        "state": patient["STATE"].strip(),
        "postal_code": patient["ZIP"].strip(),
    }

    return {key: value for key, value in payload.items() if value}


def main():
    with CSV_FILE.open(newline="", encoding="utf-8") as file:
        patients = list(csv.DictReader(file))

    if len(patients) != 25:
        raise SystemExit(f"Expected 25 patients, found {len(patients)}.")

    # The first CSV patient (Eldon) was already imported and verified.
    remaining = patients[1:]

    imported_ids = set()
    if LOG_FILE.exists():
        with LOG_FILE.open(encoding="utf-8") as log:
            for line in log:
                record = json.loads(line)
                imported_ids.add(record["source_id"])

    pending = [
        patient for patient in remaining
        if patient["Id"] not in imported_ids
    ]

    print(f"Already imported in this log: {len(imported_ids)}")
    print(f"Remaining to import: {len(pending)}")

    if not pending:
        print("Nothing left to import.")
        return

    token = getpass("OAuth access token (input hidden): ").strip()
    if not token:
        raise SystemExit("No token provided.")

    confirm = input(
        f"Import {len(pending)} synthetic patients? Type IMPORT: "
    ).strip()

    if confirm != "IMPORT":
        raise SystemExit("Cancelled. No patients imported.")

    success = 0

    for number, patient in enumerate(pending, start=1):
        name = f"{patient['FIRST']} {patient['LAST']}"
        print(f"[{number}/{len(pending)}] Importing {name}...")

        payload = make_payload(patient)
        status, result = api_request(payload, token)

        if status not in (200, 201) or not isinstance(result, dict):
            print(f"STOPPED: HTTP {status}")
            print(json.dumps(result, indent=2))
            print("Do not rerun until we investigate this response.")
            break

        if result.get("validationErrors") or result.get("internalErrors"):
            print("STOPPED: API reported errors.")
            print(json.dumps(result, indent=2))
            break

        data = result.get("data", {})
        if not data.get("pid"):
            print("STOPPED: No patient ID returned.")
            print(json.dumps(result, indent=2))
            break

        # Store only the synthetic source ID and OpenEMR record identifiers.
        record = {
            "source_id": patient["Id"],
            "pid": data["pid"],
            "uuid": data.get("uuid"),
        }

        with LOG_FILE.open("a", encoding="utf-8") as log:
            log.write(json.dumps(record) + "\n")
            log.flush()
            os.fsync(log.fileno())

        success += 1
        print(f"Created successfully. OpenEMR PID: {data['pid']}")

    print(f"\nImported during this run: {success}")
    print(f"Progress log: {LOG_FILE}")


if __name__ == "__main__":
    main()
