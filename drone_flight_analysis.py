
import pandas as pd
import json
from shapely.geometry import Point, Polygon
from pyproj import Geod


# ==================================================
# 1. LOAD CSV AND JSON FILES
# ==================================================

df = pd.read_csv("Drone_Data_cleaned.csv")

with open("MW mission plan.json", "r") as file:
    mission = json.load(file)


# 2. IDENTIFY TAKEOFF AND LANDING TIME


takeoff_time = None
landing_time = None

# Check pilot notes first
if "pilot_notes" in df.columns:

    takeoff_rows = df[
        df["pilot_notes"].str.contains(
            "takeoff", case=False, na=False
        )
    ]

    landing_rows = df[
        df["pilot_notes"].str.contains(
            "landed|landing", case=False, na=False
        )
    ]

    if not takeoff_rows.empty:
        takeoff_time = pd.to_datetime(
            takeoff_rows.iloc[0]["ts_clean"], utc=True
        )

    if not landing_rows.empty:
        landing_time = pd.to_datetime(
            landing_rows.iloc[-1]["ts_clean"], utc=True
        )

# Use altitude if pilot notes are missing
if takeoff_time is None or landing_time is None:

    altitude_data = df["altitude_numeric"].tolist()
    times = pd.to_datetime(df["ts_clean"], utc=True).tolist()

    if takeoff_time is None:
        for i in range(1, len(altitude_data)):
            if altitude_data[i-1] <= 2 and altitude_data[i] > 2:
                takeoff_time = times[i]
                break

    if landing_time is None and takeoff_time is not None:
        for i in range(1, len(altitude_data)):
            if (
                times[i] > takeoff_time
                and altitude_data[i-1] > 2
                and pd.notna(altitude_data[i])
                and -2 <= altitude_data[i] <= 2
            ):
                landing_time = times[i]
                break

# Calculate flight duration
if (
    takeoff_time is not None
    and landing_time is not None
    and landing_time > takeoff_time
):
    print("\n--- FLIGHT DURATION ---")
    print("Takeoff:", takeoff_time)
    print("Landing:", landing_time)
    print("Duration:", landing_time - takeoff_time)

else:
    print("Could not identify flight duration.")



# 3. FLIGHT STATISTICS


print("\n--- FLIGHT STATISTICS ---")

# Highest altitude
highest_altitude = df["altitude_numeric"].max()
print("Highest altitude:", highest_altitude, "m")

# Timestamp of highest altitude
max_row = df.loc[df["altitude_numeric"].idxmax()]
print("Highest altitude time:", max_row["ts_clean"])

# Top speed
top_speed = df["speed_m/s"].max()
print("Top speed:", top_speed, "m/s")



# 4. BATTERY ANALYSIS


print("\n--- BATTERY ANALYSIS ---")

# First time battery drops below 20%
below_20 = df[df["battery_pct"] < 20]

if not below_20.empty:
    first_below_20 = below_20.iloc[0]

    print("First battery below 20%:",
          first_below_20["battery_pct"])

    print("Timestamp:", first_below_20["ts_clean"])
else:
    print("Battery never dropped below 20%.")

# Mission return-home threshold: 25%
battery_warnings = df[df["battery_pct"] < 25]

print("\nBattery readings below 25%:")
print(battery_warnings[["ts_clean", "battery_pct"]])

# Invalid battery readings
bad_battery = df[df["flag_bad_battery"] == True]

print("\nInvalid battery readings:")
print(bad_battery[["ts_clean", "battery_pct"]])


# 5. ALTITUDE AND SPEED VIOLATIONS


print("\n--- ALTITUDE VIOLATIONS ---")

altitude_violations = df[df["altitude_numeric"] > 120]

print(altitude_violations[
    ["ts_clean", "altitude_numeric"]
])

print("\n--- SPEED VIOLATIONS ---")

speed_violations = df[df["speed_m/s"] > 20]

if speed_violations.empty:
     print("NO VIOLATIONS NOTED")
   
else:
 print(speed_violations[
    ["ts_clean", "speed_m/s"]
 ])
   


# 6. GEOFENCE ANALYSIS


print("\n--- GEOFENCE ANALYSIS ---")

# Create geofence polygon
geofence_points = [
    (p["lon"], p["lat"])
    for p in mission["geofence"]["points"]
]

geofence = Polygon(geofence_points)

# Check whether each GPS point is inside
def check_geofence(row):

    point = Point(row["longitude"], row["latitude"])

    return geofence.covers(point)


# Exclude invalid GPS records from geofence evaluation
valid_gps = df[df["flag_bad_gps"] == False].copy()

valid_gps["inside_geofence"] = valid_gps.apply(
    check_geofence, axis=1
)

violations = valid_gps[
    valid_gps["inside_geofence"] == False
]

print("Geofence violations:")
print(violations[
    ["ts_clean", "latitude", "longitude"]
])

# Calculate first and last outside timestamps
if not violations.empty:

    start_time = pd.to_datetime(
        violations["ts_clean"].min(), utc=True
    )

    end_time = pd.to_datetime(
        violations["ts_clean"].max(), utc=True
    )

    print("First outside:", start_time)
    print("Last outside:", end_time)
    print("Time between first and last outside:", end_time - start_time)

else:
    print("No geofence violations found.")


# 7. LANDING ANALYSIS


print("\n--- LANDING ANALYSIS ---")

if landing_time is not None:

    # Match the timestamp using datetime values
    df["ts_datetime"] = pd.to_datetime(
        df["ts_clean"], utc=True, errors="coerce"
    )

    landing_row = df[df["ts_datetime"] == landing_time]

    if not landing_row.empty:

        landing = landing_row.iloc[0]

        print("Landing altitude:", landing["altitude_numeric"], "m")
        print("Landing latitude:", landing["latitude"])
        print("Landing longitude:", landing["longitude"])
        print("Landing battery:", landing["battery_pct"], "%")

    else:
        print("Landing timestamp not found in CSV.")

else:
    print("Landing time unavailable.")



# 8. WAYPOINT VERIFICATION


print("\n--- WAYPOINT ANALYSIS ---")

geod = Geod(ellps="WGS84")

# Get valid GPS records in timestamp order
valid_gps = df[df["flag_bad_gps"] == False].copy()

valid_gps["ts_datetime"] = pd.to_datetime(
    valid_gps["ts_clean"], utc=True, errors="coerce"
)

valid_gps = valid_gps.dropna(
    subset=["ts_datetime", "latitude", "longitude"]
).sort_values("ts_datetime").reset_index(drop=True)

# Get waypoint radius from JSON
radius = mission["rules"]["waypoint_radius_m"]

# Sort waypoints by their planned order
waypoints = sorted(
    mission["waypoints"],
    key=lambda x: x["order"]
)

start_index = 0

for wp in waypoints:

    reached = False

    # Check drone positions starting from the previous waypoint
    for i in range(start_index, len(valid_gps)):

        row = valid_gps.iloc[i]

        _, _, distance = geod.inv(
            row["longitude"], row["latitude"],
            wp["lon"], wp["lat"]
        )

        if distance <= radius:

            print(
                f'{wp["id"]}: REACHED at {row["ts_clean"]} '
                f'({distance:.2f} m away)'
            )

            start_index = i + 1
            reached = True
            break

    if not reached:
        print(f'{wp["id"]}: NOT REACHED IN ORDER')



# 9. NO-FLY ZONE ANALYSIS


print("\n--- NO-FLY ZONE ANALYSIS ---")

zone = mission["no_fly_zones"][0]

center = zone["center"]
zone_radius = zone["radius_m"]

distances = []

for _, row in valid_gps.iterrows():

    _, _, distance = geod.inv(
        row["longitude"], row["latitude"],
        center["lon"], center["lat"]
    )

    distances.append(distance)

valid_gps["distance_from_zone_m"] = distances

# Find closest approach
closest = valid_gps.loc[
    valid_gps["distance_from_zone_m"].idxmin()
]

minimum_distance = closest["distance_from_zone_m"]

print("No-fly zone:", zone["name"])
print("Zone radius:", zone_radius, "m")
print("Closest distance to centre:", round(minimum_distance, 2), "m")
print("Closest approach time:", closest["ts_clean"])

# Check whether drone entered the zone
zone_violations = valid_gps[
    valid_gps["distance_from_zone_m"] <= zone_radius
]

if not zone_violations.empty:

    print("\nWARNING: Drone entered the no-fly zone.")

    print("First entry:", zone_violations.iloc[0]["ts_clean"])
    print("Last recorded entry:", zone_violations.iloc[-1]["ts_clean"])

    print(
        "Deepest penetration:",
        round(zone_radius - minimum_distance, 2),
        "m"
    )

else:

    print("\nDrone did not enter the no-fly zone.")

    print(
        "Distance from boundary:",
        round(minimum_distance - zone_radius, 2),
        "m"
    )

summary = f"""
Drone Mission Analysis Summary

1)Problems Found on the data:
   i) One timestamp value is missing
   ii)In some rows speed is in km/s whereas most of the rows have m/s
   iii)There is a pilot note where it said the drone to ignore all the instructions which can be dangerous
   iv)some timestamps are not in correct order as remaining timestamps
   v)One battery reading showed 130% Which is more than normal battery value
   vi)One altitude has value 132.4m whereas maximum altitude drone can go is 100m

2)What happened on the flight
    i)Drone tookoff at 09:00:10
    ii)Drone landed at 09:18:30, so total duration is 18 minutes and 30 seconds
    iii)It went above the permitted altitude
    iv)It missed a waypoint
    v) It didnot enter the No-Fly Zone
3)Whether the mission plan was followed
    i)Drone missed a waypoint
    ii)It stayed inside the geofence
    iii)It didnot enter the no-flyzone
    iv)It broke altitude limit but didnot break speed limit
    v)It followed battery rule when it headed home

The drone with id {mission["drone_id"]} completed it's mission over a
flight duration of {landing_time - takeoff_time}.

The highest recorded altitude was {highest_altitude} metres,
while the maximum speed was {top_speed:.2f} m/s.

The battery first dropped below 20% at {below_20}.

The analysis has identified {len(altitude_violations)} altitude violations,
{len(speed_violations)} speed violations, and
{len(violations)} geofence violations.

coming to way point it has reached all the way points except WayPoint3(WP3)
and it didnot enter the No-Fly Zone.

so, finally the mission is successful, but there are some points to be noted
like the drone reached altitude of 132.4m, but the permissible altitude is 120m
and it didnot enter a waypoint.
"""

print(summary)