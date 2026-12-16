
import json
import numpy as np
import pandas as pd
from pyproj import Geod

# Load raw flight log and mission plan
df = pd.read_csv("MW_flight_log_assignment.csv")

with open("MW mission plan.json") as f:
    plan = json.load(f)

geod = Geod(ellps="WGS84")

# 1. Remove exact duplicate rows
df = df.drop_duplicates().reset_index(drop=True)

# 2. Parse timestamps without inventing missing values

ts_iso = pd.to_datetime(
    df["timestamp"],
    format="%Y-%m-%dT%H:%M:%SZ",
    utc=True,
    errors="coerce"
)

ts_alt = pd.to_datetime(
    df["timestamp"],
    format="%d/%m/%Y %H:%M:%S",
    utc=True,
    errors="coerce"
)

df["ts_clean"] = ts_iso.fillna(ts_alt)

# Flag missing or unparseable timestamps
df["flag_missing_ts"] = df["ts_clean"].isna()

# Sort valid timestamps first; keep missing timestamps at the end
df = df.sort_values(
    "ts_clean",
    na_position="last"
).reset_index(drop=True)

# Format timestamps while preserving missing values
df["ts_clean"] = df["ts_clean"].dt.strftime(
    "%Y-%m-%dT%H:%M:%SZ"
)

# 3. Standardize speed units into m/s
# Keep original speed and speed_unit unchanged

df["speed_m/s"] = np.where(
    df["speed_unit"].str.strip().str.lower() == "km/h",
    df["speed"] / 3.6,
    df["speed"]
).round(2)

# Flag unknown speed units
df["flag_unknown_speed_unit"] = ~df["speed_unit"].str.strip().str.lower().isin(
    ["m/s", "km/h"]
)

# 4. Validate GPS coordinates

home_lon = plan["home"]["lon"]
home_lat = plan["home"]["lat"]

valid_gps = (
    df["latitude"].between(-90, 90)
    & df["longitude"].between(-180, 180)
    & df["latitude"].notna()
    & df["longitude"].notna()
)

# Calculate distance from home only for valid coordinates
df["distance_from_home_m"] = np.nan

_, _, distances = geod.inv(
    np.full(valid_gps.sum(), home_lon),
    np.full(valid_gps.sum(), home_lat),
    df.loc[valid_gps, "longitude"].values,
    df.loc[valid_gps, "latitude"].values
)

df.loc[valid_gps, "distance_from_home_m"] = distances

# Invalid coordinates and unusually distant coordinates are separate flags
df["flag_bad_gps"] = ~valid_gps

df["flag_far_from_home"] = (
    df["distance_from_home_m"] > 20000
)

# 5. Validate altitude and battery

alt_num = pd.to_numeric(
    df["altitude_m"],
    errors="coerce"
)

# Missing or non-numeric altitude
df["flag_bad_alt"] = alt_num.isna()

# Negative or unusually high altitude: requires investigation
df["flag_alt_review"] = (
    alt_num.notna()
    & ((alt_num < 0) | (alt_num > 500))
)

# Preserve original altitude column
df["altitude_numeric"] = alt_num

# Battery outside valid percentage range
df["flag_bad_battery"] = (
    ~df["battery_pct"].between(0, 100)
)



# 7. Save cleaned CSV

df.to_csv("Drone_Data_cleaned.csv", index=False)

# 8. Print cleaning summary

print("Cleaning completed!")
print("Rows:", len(df))
print("Duplicate rows remaining:", df.duplicated().sum())

print("\nIssue summary:")

flag_columns = [
    "flag_missing_ts",
    "flag_unknown_speed_unit",
    "flag_bad_gps",
    "flag_far_from_home",
    "flag_bad_alt",
    "flag_alt_review",
    "flag_bad_battery",
    "flag_suspicious_note"
]

for col in flag_columns:
    print(f"{col}: {df[col].sum()}")



















































































# import pandas as pd 
# df=pd.read_csv("MW_flight_log_assignment.csv")
# # print("Missing values:")
# # print(df.isnull().sum())
# missing_timestamp = df[df["timestamp"].isnull()]
# # print(missing_timestamp)

# duplicates = df[df.duplicated(keep=False)]
# df=df.drop_duplicates()
# df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
# df["altitude_m"] = pd.to_numeric(df["altitude_m"], errors="coerce")

# # print(df[df['altitude_m'].isnull()])
# wrong_gps_location = df[
#     (~df["latitude"].between(-90, 90)) |
#     (~df["longitude"].between(-180, 180))
# ]

# # print(wrong_gps_location)

# wrong_battery_percentage=df[~df['battery_pct'].between(0,100)]
# # print(wrong_battery_percentage)

# # print(df[df["speed"] < 0])

# # print(df['speed_unit'].value_counts(dropna=False))

# df['speed_m/s']=df['speed']
# df.loc[df["speed_unit"] == "km/h","speed_m/s"] /= 3.6


# print(df["altitude_m"].describe())


# df.to_csv("Cleaned_Drone_Data.csv",index=False)