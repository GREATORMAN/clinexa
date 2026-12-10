"""Add labelled synthetic directory records to an explicit Clinexa instance.

No existing records are edited, no clinical orders or real contact data are created.
Run again after an interruption; exact demo names are checked before each insert.
"""
import argparse
import getpass
import json
import sys
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError

LOCAL = "http://127.0.0.1:8081"
CLOUD = "https://clinexa-454772946654.asia-south1.run.app"
SPECIALTIES = [
    "General Medicine", "Cardiology", "Neurology", "Orthopedics",
    "Pediatrics", "Dermatology", "Ophthalmology", "ENT",
    "Endocrinology", "Pulmonology", "Nephrology", "Gastroenterology",
]
GIVEN = ["Aarav", "Diya", "Kabir", "Mira", "Rohan", "Sara", "Vikram", "Zoya",
         "Ananya", "Arjun", "Ishaan", "Nila", "Kavin", "Meera", "Aditya", "Tara"]
FAMILY = ["Rao", "Menon", "Shah", "Iyer", "Das", "Nair", "Patel", "Kumar"]

def call(base, path, token=None, payload=None):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    request = Request(base + "/api/v1" + path, data=data, headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response)

def sign_in(base, email, password):
    payload = {"email": email, "password": password}
    try:
        return call(base, "/auth/login", payload=payload)["access_token"]
    except HTTPError as exc:
        if exc.code not in (401, 403):
            raise
        code = getpass.getpass("If your account uses MFA, enter its code (otherwise press Enter): ")
        if not code:
            raise RuntimeError("Login failed. Check your credentials.") from None
        payload["mfa_code"] = code
        return call(base, "/auth/login", payload=payload)["access_token"]

def add_demo_records(base, token):
    totals = {"patients_added": 0, "doctors_added": 0, "already_present": 0}
    for i, specialty in enumerate(SPECIALTIES, 1):
        name = f"[DEMO V11] Dr. {i:02d} {GIVEN[i-1]} {FAMILY[(i-1)%len(FAMILY)]}"
        matches = call(base, "/doctors?" + urlencode({"q": name}), token)
        if any(row.get("full_name") == name for row in matches):
            totals["already_present"] += 1
        else:
            call(base, "/doctors", token, {
                "full_name": name, "specialty": specialty,
                "qualifications": "Synthetic demo profile - not a licensed clinician",
                "languages": "English, Tamil", "consultation_minutes": 20,
                "biography": "Fictional demonstration profile. Do not use for real patient care.",
            })
            totals["doctors_added"] += 1
            print("Created doctor", i, specialty)
    for i in range(1, 41):
        name = f"[DEMO V11] Patient {i:03d} {GIVEN[(i-1)%len(GIVEN)]} {FAMILY[(i-1)//len(GIVEN)]}"
        matches = call(base, "/patients?" + urlencode({"q": name}), token)
        if any(row.get("full_name") == name for row in matches):
            totals["already_present"] += 1
        else:
            call(base, "/patients", token, {
                "full_name": name,
                "conditions": "Synthetic demo record only. No clinical history supplied.",
            })
            totals["patients_added"] += 1
            print("Created patient", i)
    print(json.dumps(totals, indent=2))
    return totals

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=["local", "cloud"], default="local")
    args = parser.parse_args()
    base = LOCAL if args.target == "local" else CLOUD
    print("Target:", base)
    if args.target == "cloud":
        print("This writes 40 fictional patient profiles and 12 fictional doctor profiles to the authenticated hospital.")
        print("Use only a demonstration hospital. Do not seed a real patient-care tenant.")
        if input("Type ADD DEMO RECORDS to proceed: ").strip() != "ADD DEMO RECORDS":
            print("Cancelled.")
            return
    email = input("Administrator email: ").strip()
    password = getpass.getpass("Administrator password: ")
    token = sign_in(base, email, password)
    add_demo_records(base, token)

if __name__ == "__main__":
    try:
        main()
    except HTTPError as exc:
        print(f"Request failed: HTTP {exc.code}. No automatic retry. Re-run after resolving the error.", file=sys.stderr)
        sys.exit(1)
    except (RuntimeError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
