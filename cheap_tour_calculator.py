# Python Cheap Tour Calculator
# Author: Joëlle van Lammeren
# Copyright (c) 2026 Joëlle van Lammeren. All rights reserved.

# Sources:
# - RDW Open Data (https://rdw.nl)
# - OpenRouteService (https://openrouteservice.org)

import os
from pathlib import Path
import sys
import json

from dotenv import load_dotenv
import openrouteservice
import requests
from geopy.distance import geodesic


# Define Calculations
def km_per_liter(car_consumption):
    """Convert fuel consumption (L/100km) into a distance-per-liter figure (km/L)."""
    return 100 / car_consumption

def detour_range_tank(total_tank_capacity):
    """Reserve 4% of the tank capacity as the liters allowed for a detour."""
    return (total_tank_capacity / 100) * 4

def actual_detour_km(km_per_liter, detour_range_tank):
    """Turn the reserved detour liters into an actual detour distance in km."""
    return km_per_liter * detour_range_tank

def to_tank_capacity(total_tank_capacity, current_content):
    """Calculate how many liters are still needed to fill the tank."""
    return total_tank_capacity - current_content

def savings_per_gasstation(highest_price, lowest_price, to_tank_capacity):
    """Calculate the raw fuel savings, before subtracting detour costs."""
    return (highest_price - lowest_price) * to_tank_capacity

def detour_costs(actual_detour_km, km_per_liter, lowest_price):
    """Calculate the fuel cost of driving the detour to the station."""
    return (actual_detour_km / km_per_liter) * lowest_price

def money_savings(savings_per_gasstation, detour_costs):
    """Calculate the net savings: fuel savings minus the cost of the detour."""
    return (savings_per_gasstation - detour_costs)


def main():
    print("Welcome to Cheap Tour Calculator!")

    # Ask input from the user
    licence_plate = input("What is your license plate? ").upper().replace("-", "").strip()
    departure_location = input("What is your departure location? ")
    arrival_location = input("What is your arrival location? ")
    tank_capacity = int(input("What is the maximum fuel capacity of the tank in liters? "))
    current_content = int(input("How many liters of fuel are still in the tank? "))

    # Get fuel data from the RDW API
    # This endpoint returns combined fuel consumption and fuel type for a license plate
    endpoint_fuel = "https://opendata.rdw.nl/resource/8ys7-d773.json"
    url_fuel = f"{endpoint_fuel}?kenteken={licence_plate}"
    response_fuel = requests.get(url_fuel)

    try:
        data_fuel = response_fuel.json()
    except requests.exceptions.JSONDecodeError:
        print("Licence plate is not known by the RDW.")
        sys.exit()

    if len(data_fuel) > 0 and "brandstofverbruik_gecombineerd" in data_fuel[0]:
        car_consumption = float(data_fuel[0]["brandstofverbruik_gecombineerd"])
        fuel_type = data_fuel[0]["brandstof_omschrijving"]
    else:
        print("The vehicle or fuel data is not known by the RDW.")
        sys.exit()

    # Get vehicle brand and model from the correct RDW dataset
    endpoint_vehicle = "https://opendata.rdw.nl/resource/m9d7-ebf2.json"
    url_vehicle = f"{endpoint_vehicle}?kenteken={licence_plate}"
    response_vehicle = requests.get(url_vehicle)

    try:
        data_vehicle = response_vehicle.json()
        if len(data_vehicle) > 0:
            car_model = data_vehicle[0].get("handelsbenaming", "Unknown").title()
        else:
            car_model = "Unknown"
    except Exception:
        car_model = "Unknown"

    # Get API key for geolocation services
    env_path = Path(__file__).resolve().parent / ".env"
    load_dotenv(dotenv_path=env_path)
    ors_api_key = os.getenv("ORS_API_KEY")

    if not ors_api_key:
        print("Geolocation not available")
        sys.exit()

    ors_client = openrouteservice.Client(key=ors_api_key)

    try:
        # Turn the location names the user typed into coordinates
        departure_geo = ors_client.pelias_search(text=departure_location)
        arrival_geo = ors_client.pelias_search(text=arrival_location)

        if not departure_geo["features"] or not arrival_geo["features"]:
            print("Location not found!")
            sys.exit()

        departure_loc = departure_geo["features"][0]["geometry"]["coordinates"]
        arrival_loc = arrival_geo["features"][0]["geometry"]["coordinates"]

        # Calculate the route and total distance
        route = ors_client.directions(
            coordinates=[departure_loc, arrival_loc],
            profile="driving-car",
            format="geojson"
        )
        total_route_distance_km = route["features"][0]["properties"]["summary"]["distance"] / 1000

    except openrouteservice.exceptions.ApiError as e:
        print(f"Routeplanning failed: {e}")
        sys.exit()

    # Get the fuel type from the vehile's data
    fuel_map = {
        "Benzine": "euro95(e10)",
        "Diesel": "diesel(b7)",
        "LPG": "lpg",
    }
    dl_fuel_type = fuel_map.get(fuel_type)

    # Eliminate non-liquid/gas fuel vehiles
    if fuel_type in ("Elektriciteit", "Waterstof"):
        print(f"{fuel_type} vehicles aren't supported yet, calculator only covers liquid/gas fuel types.")
        sys.exit()

    if dl_fuel_type is None:
        print(f"Fuel type {fuel_type} is not available.")
        sys.exit()

    # Load the mock fuel station data
    # AI was used to help generate the mock data in fuel_stations.json
    with open('fuel_stations.json', 'r') as bestand:
        stations = json.load(bestand)

    # Vehile consumption and detour calculation
    calculate_km_per_liter = km_per_liter(car_consumption)
    calculate_detour_range_tank = detour_range_tank(tank_capacity)
    max_allowable_detour = actual_detour_km(calculate_km_per_liter, calculate_detour_range_tank)

    # Find the cheapest station on route and track the highest price as reference
    all_prices = []
    lowest_price = None
    cheapest_station = None
    cheapest_detour_km = 0

    for station in stations:
        # Calculate detour distance from departure to the gas station
        start_coords = (departure_loc[1], departure_loc[0])
        station_coords = (station["lat"], station["lng"])
        distance_to_station = geodesic(start_coords, station_coords).km

        # Calculate distance from the gas station to arrival location
        arrival_coords = (arrival_loc[1], arrival_loc[0])
        distance_from_station_to_arrival = geodesic(station_coords, arrival_coords).km

        # Calculate actual extra distance driven compared to the direct route
        station_detour_km = (distance_to_station + distance_from_station_to_arrival) - total_route_distance_km
        if station_detour_km < 0:
            station_detour_km = 0

        # Eliminate stations that are too far off the route
        if station_detour_km > max_allowable_detour:
            continue

        # Check for correct fuel type, track highest price and lowest price
        for price_entry in station.get("prices", []):
            if price_entry["fuelType"].lower() == dl_fuel_type.lower():
                price = float(price_entry["price"])
                all_prices.append(price)

                if lowest_price is None or price < lowest_price:
                    lowest_price = price
                    cheapest_station = station
                    cheapest_detour_km = station_detour_km

    highest_price = max(all_prices) if all_prices else 2.15

    # Final financial calculations
    calculate_to_tank = to_tank_capacity(tank_capacity, current_content)
    calculate_tank_savings = savings_per_gasstation(highest_price, lowest_price, calculate_to_tank)
    calculate_detour_costs = detour_costs(cheapest_detour_km, calculate_km_per_liter, lowest_price)
    calculate_money_savings = money_savings(calculate_tank_savings, calculate_detour_costs)

    name_gas_station = f"{cheapest_station['name']} in {cheapest_station['city']}"


# Print results
    print(f"\nRoute: {departure_location.title()} → {arrival_location.title()}")
    print(f"Distance: {total_route_distance_km:.1f} km (excluding detour)")

    print(f"\nCar: {car_model} ({fuel_type}, {calculate_km_per_liter:.2f} km/L)")
    print(f"Tank: {calculate_to_tank} L needed to fill up ({current_content}/{tank_capacity} L)")

    print(f"\nCheapest option: {name_gas_station}")
    print(f"Detour: {cheapest_detour_km:.1f} km")
    print(f"Price: €{lowest_price:.3f}/L (vs €{highest_price:.3f}/L elsewhere)")

    print(f"\nYou save: €{calculate_money_savings:.2f}")
    print("Drive safe!")


if __name__ == "__main__":
    main()
