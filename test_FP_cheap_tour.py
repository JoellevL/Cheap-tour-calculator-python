# Live test script for RDW API model lookup
# Full copyright by Joëlle van Lammeren

import sys
import requests

print("--- Live RDW Model Test ---")

# Ask for input just like in your main script
licence_plate = (
    input("What is your license plate? ").upper().replace("-", "").strip()
)

# Create the live API request URL
endpoint_vehicle = "https://opendata.rdw.nl/resource/m9d7-ebf2.json"
url_vehicle = f"{endpoint_vehicle}?kenteken={licence_plate}"

# Send the request to the live RDW servers
response_vehicle = requests.get(url_vehicle)

# Handle the output using your exact logic (cleaned up)
try:
    data_vehicle = response_vehicle.json()
    if len(data_vehicle) > 0:
        car_model = data_vehicle[0].get("handelsbenaming", "Unknown").title()
    else:
        car_model = "Unknown"
except Exception:
    car_model = "Unknown"

# Print the final result to the screen
print(f"Result from RDW: {car_model}")
