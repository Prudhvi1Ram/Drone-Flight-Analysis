import pandas as pd 
from shapely.geometry import Point,Polygon
geofence_points=[
    {"lat": 6.51362,"lon": 3.374679},
    {"lat": 6.54057,"lon": 3.374679},
    {"lat": 6.554314,"lon": 3.395475},
    {"lat": 6.554314,"lon": 3.4226},
    {"lat": 6.533383,"lon": 3.43345},
    {"lat": 6.51362,"lon": 3.415367}
]
polygon=Polygon([(p["lon"],p["lat"]) for p in geofence_points])

drone_locations = [
    {"lat": 6.535000, "lon": 3.400000},  # Inside the geofence
    {"lat": 6.513620, "lon": 3.374679},  # On the boundary 
    {"lat": 6.560000, "lon": 3.450000},  # Outside the geofence
]

df=pd.DataFrame(drone_locations)

df["inside_geofence"]=df.apply(
    lambda row:polygon.covers(Point(row["lon"],row["lat"])),axis=1
)
print(df)