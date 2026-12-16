# Drone Mission Analyzer

A Python-based project that analyses drone flight-log data and compares actual flight behaviour against a predefined mission plan.

## Project Overview

The Drone Mission Analyzer uses:
- A CSV file containing drone flight telemetry.
- A JSON file containing mission details, waypoints, geofence boundaries, no-fly zones and safety rules.

It performs data cleaning, flight analysis and mission-rule checks to identify unusual events and potential safety violations.

## Project Structure

```text
Drone-Mission-Analyzer/
│
├── CSV_Cleaning.py
├── drone_flight_analysis.py
├── MW_flight_log_assignment.csv
├── MW mission plan.json
├── Drone_Data_cleaned.csv
├── requirements.txt
└── README.md
```

## Features

### 1. Data Cleaning
- Identifies and removes duplicate records.
- Checks missing and invalid values.
- Validates GPS coordinates.
- Standardizes speed measurements into metres per second.
- Flags suspicious altitude and battery readings.

### 2. Flight Analysis
- Calculates flight duration.
- Identifies maximum recorded altitude and speed.
- Finds when battery first drops below 20%.
- Analyses GPS distance travelled.
- Identifies unusual flight-log readings.

### 3. Mission Plan Comparison
- Checks altitude and speed limits.
- Checks geofence boundaries.
- Verifies waypoint completion in order.
- Checks proximity to designated no-fly zones.
- Evaluates mission safety compliance.

## Technologies Used

- Python
- Pandas
- Shapely
- PyProj
- JSON

## Installation

Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd Drone-Mission-Analyzer
```

Install the required libraries:

```bash
pip install -r requirements.txt
```

## How to Run

First, run the data-cleaning script:

```bash
python cleaning.py
```

Then run the flight-analysis script:

```bash
python flight_analysis.py
```




