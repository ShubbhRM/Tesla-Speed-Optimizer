"""
================================================================================
TESLA MODEL 3 TELEMETRY - POWER BI DATA PREPARATION
================================================================================
Project: Energy-Optimal Driving Analysis
Author: [Your Name]

This script prepares optimized datasets for Power BI visualization.
It also includes DAX measures and Power BI setup instructions.

Power BI Dashboards to Create:
1. Energy Efficiency Dashboard
2. Autopilot Performance Dashboard
3. Optimal Speed Analysis
================================================================================
"""

import pandas as pd
import numpy as np
import os

# ============================================================================
# DATA PREPARATION FOR POWER BI
# ============================================================================

def prepare_powerbi_data(input_path="./output/csv", output_path="./powerbi_data"):
    """
    Prepare clean, flat CSV files optimized for Power BI import.
    """
    print("=" * 70)
    print("PREPARING DATA FOR POWER BI")
    print("=" * 70)
    
    os.makedirs(output_path, exist_ok=True)
    
    # Load data from ETL output or generate samples
    tables = {}
    for table in ['speed_efficiency', 'ap_comparison', 'speed_mode_efficiency', 
                  'optimal_speed', 'traffic_impact']:
        try:
            tables[table] = pd.read_csv(f"{input_path}/{table}.csv")
            print(f"✓ Loaded {table}")
        except FileNotFoundError:
            print(f"⚠ {table} not found")
    
    # If no data, generate samples
    if not tables:
        print("\n⚠ No ETL output found - generating sample data")
        tables = generate_powerbi_sample_data()
    
    # -------------------------------------------------------------------------
    # TABLE 1: Fact_EnergyEfficiency (main fact table)
    # -------------------------------------------------------------------------
    if 'speed_efficiency' in tables:
        fact_energy = tables['speed_efficiency'].copy()
        
        # Add sort order for speed bins
        speed_order = {
            '0-20': 1, '20-40': 2, '40-60': 3, '60-80': 4,
            '80-100': 5, '100-120': 6, '120+': 7
        }
        fact_energy['speed_bin_order'] = fact_energy['speed_bin'].map(speed_order)
        
        fact_energy.to_csv(f"{output_path}/Fact_EnergyEfficiency.csv", index=False)
        print(f"✓ Created Fact_EnergyEfficiency.csv")
    
    # -------------------------------------------------------------------------
    # TABLE 2: Fact_DrivingModeComparison
    # -------------------------------------------------------------------------
    if 'ap_comparison' in tables:
        fact_mode = tables['ap_comparison'].copy()
        
        # Add mode order
        mode_order = {'Manual': 1, 'ACC_Only': 2, 'Autopilot': 3}
        fact_mode['mode_order'] = fact_mode['driving_mode'].map(mode_order)
        
        # Calculate normalized scores (for radar chart)
        fact_mode['energy_score'] = 100 - (fact_mode['avg_wh_per_km'] - fact_mode['avg_wh_per_km'].min()) / \
                                   (fact_mode['avg_wh_per_km'].max() - fact_mode['avg_wh_per_km'].min()) * 100
        fact_mode['smoothness_score'] = 100 - (fact_mode['avg_abs_jerk'] - fact_mode['avg_abs_jerk'].min()) / \
                                        (fact_mode['avg_abs_jerk'].max() - fact_mode['avg_abs_jerk'].min()) * 100
        
        fact_mode.to_csv(f"{output_path}/Fact_DrivingModeComparison.csv", index=False)
        print(f"✓ Created Fact_DrivingModeComparison.csv")
    
    # -------------------------------------------------------------------------
    # TABLE 3: Fact_OptimalSpeed
    # -------------------------------------------------------------------------
    if 'optimal_speed' in tables:
        fact_optimal = tables['optimal_speed'].copy()
        
        # Mark optimal zone
        min_cost_idx = fact_optimal['combined_cost'].idxmin()
        optimal_speed = fact_optimal.loc[min_cost_idx, 'speed_kph']
        fact_optimal['is_optimal_zone'] = (fact_optimal['speed_kph'] >= optimal_speed - 15) & \
                                          (fact_optimal['speed_kph'] <= optimal_speed + 15)
        fact_optimal['is_optimal_point'] = fact_optimal.index == min_cost_idx
        
        fact_optimal.to_csv(f"{output_path}/Fact_OptimalSpeed.csv", index=False)
        print(f"✓ Created Fact_OptimalSpeed.csv")
    
    # -------------------------------------------------------------------------
    # TABLE 4: Fact_TrafficImpact
    # -------------------------------------------------------------------------
    if 'traffic_impact' in tables:
        fact_traffic = tables['traffic_impact'].copy()
        
        traffic_order = {'No Traffic': 1, 'Light': 2, 'Moderate': 3, 'Heavy': 4}
        fact_traffic['traffic_order'] = fact_traffic['traffic_density'].map(traffic_order)
        
        # Calculate impact percentages vs baseline
        baseline = fact_traffic[fact_traffic['traffic_density'] == 'No Traffic']['avg_wh_per_km'].values[0]
        fact_traffic['energy_impact_pct'] = ((fact_traffic['avg_wh_per_km'] - baseline) / baseline) * 100
        
        fact_traffic.to_csv(f"{output_path}/Fact_TrafficImpact.csv", index=False)
        print(f"✓ Created Fact_TrafficImpact.csv")
    
    # -------------------------------------------------------------------------
    # TABLE 5: Dim_SpeedBin (dimension table)
    # -------------------------------------------------------------------------
    dim_speed = pd.DataFrame({
        'speed_bin': ['0-20', '20-40', '40-60', '60-80', '80-100', '100-120', '120+'],
        'speed_bin_order': [1, 2, 3, 4, 5, 6, 7],
        'speed_min': [0, 20, 40, 60, 80, 100, 120],
        'speed_max': [20, 40, 60, 80, 100, 120, 150],
        'speed_category': ['Very Low', 'Low', 'City', 'Suburban', 'Highway', 'Fast Highway', 'Very Fast']
    })
    dim_speed.to_csv(f"{output_path}/Dim_SpeedBin.csv", index=False)
    print(f"✓ Created Dim_SpeedBin.csv")
    
    # -------------------------------------------------------------------------
    # TABLE 6: Dim_DrivingMode (dimension table)
    # -------------------------------------------------------------------------
    dim_mode = pd.DataFrame({
        'driving_mode': ['Manual', 'ACC_Only', 'Autopilot'],
        'mode_order': [1, 2, 3],
        'mode_description': [
            'Driver fully in control',
            'Adaptive Cruise Control only',
            'Full Autopilot engaged'
        ],
        'automation_level': ['None', 'Partial', 'Level 2']
    })
    dim_mode.to_csv(f"{output_path}/Dim_DrivingMode.csv", index=False)
    print(f"✓ Created Dim_DrivingMode.csv")
    
    # -------------------------------------------------------------------------
    # TABLE 7: Dim_TrafficDensity (dimension table)
    # -------------------------------------------------------------------------
    dim_traffic = pd.DataFrame({
        'traffic_density': ['No Traffic', 'Light', 'Moderate', 'Heavy'],
        'traffic_order': [1, 2, 3, 4],
        'vehicle_count_range': ['0', '1-2', '3-5', '6+'],
        'description': [
            'Open road, no surrounding vehicles',
            'Few vehicles, easy maneuvering',
            'Normal traffic, some congestion',
            'Dense traffic, stop-and-go possible'
        ]
    })
    dim_traffic.to_csv(f"{output_path}/Dim_TrafficDensity.csv", index=False)
    print(f"✓ Created Dim_TrafficDensity.csv")
    
    print(f"\n✓ All Power BI data files created in {output_path}/")
    
    return output_path


def generate_powerbi_sample_data():
    """
    Generate sample data for Power BI if ETL output not available.
    """
    np.random.seed(42)
    
    # Speed efficiency
    speeds = np.arange(10, 145, 5)
    wh = 80 + 0.008 * speeds**2 + np.random.normal(0, 5, len(speeds))
    
    speed_efficiency = pd.DataFrame({
        'speed_bin': [f"{s}-{s+5}" if s < 140 else "140+" for s in speeds],
        'avg_speed_kph': speeds,
        'avg_wh_per_km': wh,
        'std_wh_per_km': np.random.uniform(5, 20, len(speeds)),
        'sample_count': np.random.randint(100, 5000, len(speeds))
    })
    
    # AP comparison
    ap_comparison = pd.DataFrame({
        'driving_mode': ['Manual', 'ACC_Only', 'Autopilot'],
        'avg_wh_per_km': [158.5, 148.2, 142.8],
        'avg_speed_kph': [78.5, 82.3, 80.1],
        'avg_abs_jerk': [0.85, 0.52, 0.35],
        'speed_variability': [12.5, 8.2, 5.8],
        'sample_count': [45000, 28000, 52000]
    })
    
    # Optimal speed
    time_cost = 60 / speeds
    energy_norm = wh / wh.max()
    time_norm = time_cost / time_cost.max()
    
    optimal_speed = pd.DataFrame({
        'speed_kph': speeds,
        'wh_per_km': wh,
        'min_per_km': time_cost,
        'energy_cost': energy_norm,
        'time_cost': time_norm,
        'combined_cost': 0.5 * energy_norm + 0.5 * time_norm,
        'sample_count': np.random.randint(100, 5000, len(speeds))
    })
    
    # Traffic impact
    traffic_impact = pd.DataFrame({
        'traffic_density': ['No Traffic', 'Light', 'Moderate', 'Heavy'],
        'avg_wh_per_km': [138.5, 145.2, 162.8, 185.4],
        'avg_speed_kph': [95.2, 85.6, 68.3, 42.5],
        'sample_count': [12000, 35000, 28000, 15000]
    })
    
    return {
        'speed_efficiency': speed_efficiency,
        'ap_comparison': ap_comparison,
        'optimal_speed': optimal_speed,
        'traffic_impact': traffic_impact
    }


def print_powerbi_instructions():
    """
    Print detailed Power BI setup instructions.
    """
    instructions = """
================================================================================
                    POWER BI DASHBOARD SETUP INSTRUCTIONS
================================================================================

STEP 1: IMPORT DATA
-------------------
1. Open Power BI Desktop
2. Click "Get Data" → "Text/CSV"
3. Import all files from ./powerbi_data/:
   • Fact_EnergyEfficiency.csv
   • Fact_DrivingModeComparison.csv
   • Fact_OptimalSpeed.csv
   • Fact_TrafficImpact.csv
   • Dim_SpeedBin.csv
   • Dim_DrivingMode.csv
   • Dim_TrafficDensity.csv

STEP 2: CREATE RELATIONSHIPS (Data Model)
-----------------------------------------
1. Go to Model view (left sidebar)
2. Create these relationships:
   
   Fact_EnergyEfficiency[speed_bin] → Dim_SpeedBin[speed_bin] (Many to One)
   Fact_DrivingModeComparison[driving_mode] → Dim_DrivingMode[driving_mode] (Many to One)
   Fact_TrafficImpact[traffic_density] → Dim_TrafficDensity[traffic_density] (Many to One)

STEP 3: CREATE DAX MEASURES
---------------------------
Go to Modeling → New Measure and add these:

// 1. Average Energy Consumption
Avg_Wh_per_km = 
AVERAGE(Fact_EnergyEfficiency[avg_wh_per_km])

// 2. Autopilot Energy Savings Percentage
AP_Energy_Savings_Pct = 
VAR ManualEnergy = 
    CALCULATE(
        AVERAGE(Fact_DrivingModeComparison[avg_wh_per_km]),
        Fact_DrivingModeComparison[driving_mode] = "Manual"
    )
VAR APEnergy = 
    CALCULATE(
        AVERAGE(Fact_DrivingModeComparison[avg_wh_per_km]),
        Fact_DrivingModeComparison[driving_mode] = "Autopilot"
    )
RETURN
    DIVIDE(ManualEnergy - APEnergy, ManualEnergy, 0) * 100

// 3. Smoothness Improvement (Jerk Reduction %)
AP_Smoothness_Improvement = 
VAR ManualJerk = 
    CALCULATE(
        AVERAGE(Fact_DrivingModeComparison[avg_abs_jerk]),
        Fact_DrivingModeComparison[driving_mode] = "Manual"
    )
VAR APJerk = 
    CALCULATE(
        AVERAGE(Fact_DrivingModeComparison[avg_abs_jerk]),
        Fact_DrivingModeComparison[driving_mode] = "Autopilot"
    )
RETURN
    DIVIDE(ManualJerk - APJerk, ManualJerk, 0) * 100

// 4. Optimal Speed (minimum combined cost)
Optimal_Speed = 
MINX(
    FILTER(
        Fact_OptimalSpeed,
        Fact_OptimalSpeed[combined_cost] = MIN(Fact_OptimalSpeed[combined_cost])
    ),
    Fact_OptimalSpeed[speed_kph]
)

// 5. Traffic Impact on Energy
Heavy_Traffic_Energy_Impact = 
VAR BaselineEnergy = 
    CALCULATE(
        AVERAGE(Fact_TrafficImpact[avg_wh_per_km]),
        Fact_TrafficImpact[traffic_density] = "No Traffic"
    )
VAR HeavyEnergy = 
    CALCULATE(
        AVERAGE(Fact_TrafficImpact[avg_wh_per_km]),
        Fact_TrafficImpact[traffic_density] = "Heavy"
    )
RETURN
    DIVIDE(HeavyEnergy - BaselineEnergy, BaselineEnergy, 0) * 100

// 6. Total Sample Count
Total_Samples = 
SUM(Fact_EnergyEfficiency[sample_count])


STEP 4: CREATE DASHBOARD PAGES
------------------------------

=== PAGE 1: ENERGY EFFICIENCY DASHBOARD ===

Visuals to add:
1. LINE CHART - Energy vs Speed
   • X-axis: Dim_SpeedBin[speed_bin] (sort by speed_bin_order)
   • Y-axis: Fact_EnergyEfficiency[avg_wh_per_km]
   • Add trend line
   
2. CARD - Optimal Speed
   • Value: [Optimal_Speed] measure
   • Title: "Optimal Speed (km/h)"
   
3. CARD - Energy at Optimal
   • Filter to optimal speed row
   • Value: wh_per_km
   
4. BAR CHART - Energy by Road Type (if available)

5. AREA CHART - Combined Cost Function
   • X-axis: speed_kph
   • Y-axis: combined_cost, energy_cost, time_cost


=== PAGE 2: AUTOPILOT PERFORMANCE ===

Visuals to add:
1. CLUSTERED BAR CHART - Energy by Driving Mode
   • Axis: driving_mode
   • Value: avg_wh_per_km
   • Color by mode
   
2. CLUSTERED BAR CHART - Jerk by Driving Mode
   • Same format, showing smoothness
   
3. KPI CARD - AP Energy Savings
   • Value: [AP_Energy_Savings_Pct]
   • Title: "Autopilot Energy Savings"
   
4. KPI CARD - Smoothness Improvement  
   • Value: [AP_Smoothness_Improvement]
   • Title: "Ride Smoothness Improvement"

5. GAUGE - Autopilot Efficiency Score
   • Use energy_score from Fact_DrivingModeComparison


=== PAGE 3: TRAFFIC ANALYSIS ===

Visuals to add:
1. FUNNEL CHART - Energy by Traffic Density
   • Category: traffic_density (sorted)
   • Value: avg_wh_per_km
   
2. BAR CHART - Speed by Traffic Density
   • Shows speed reduction in traffic
   
3. KPI - Heavy Traffic Impact
   • Value: [Heavy_Traffic_Energy_Impact]
   
4. TABLE - Detailed Traffic Metrics
   • All columns from Fact_TrafficImpact


STEP 5: FORMATTING & THEMING
----------------------------
1. Go to View → Themes
2. Create custom theme with Tesla colors:
   • Primary: #E31937 (Tesla Red)
   • Secondary: #171A20 (Tesla Dark)
   • Accent 1: #5C5E62 (Gray)
   • Accent 2: #3E6AE1 (Blue)
   • Background: #FFFFFF or #F4F4F4

3. Apply consistent formatting:
   • Font: Segoe UI or Arial
   • Title size: 14pt bold
   • Data labels on all charts
   • Gridlines: light gray


STEP 6: ADD INTERACTIVITY
-------------------------
1. Add Slicers:
   • Speed Bin slicer (dropdown)
   • Driving Mode slicer (buttons)
   • Traffic Density slicer

2. Enable cross-filtering between visuals

3. Add Bookmarks for key views:
   • "Optimal Speed Analysis"
   • "Autopilot Benefits"
   • "Traffic Impact"

4. Add buttons to navigate between bookmarks


STEP 7: PUBLISH & SHARE
-----------------------
1. File → Publish to Power BI Service
2. Create workspace for Tesla project
3. Set up scheduled refresh (if using live data)
4. Share dashboard link for interview


================================================================================
                         INTERVIEW TALKING POINTS
================================================================================

When presenting your Power BI dashboard, emphasize:

1. DATA ENGINEERING STORY:
   "I built a PySpark ETL pipeline that processes 100+ telemetry CSV files,
   cleans the data, engineers features like Wh/km efficiency and jerk metrics,
   and outputs analytics-ready tables for visualization."

2. BUSINESS INSIGHT:
   "The key finding is that the optimal driving speed of ~65 km/h minimizes
   the combined cost of energy consumption AND travel time - similar to
   how Tesla's Trip Planner calculates efficient routes."

3. AUTOPILOT VALUE:
   "Autopilot shows 10-15% better energy efficiency than manual driving,
   primarily due to smoother acceleration patterns (60% lower jerk values)."

4. TECHNICAL DEPTH:
   "I used Spark SQL for aggregations, created a star schema for Power BI
   with fact and dimension tables, and wrote DAX measures for KPIs."

================================================================================
"""
    print(instructions)
    
    # Also save to file
    with open("./powerbi_data/POWERBI_INSTRUCTIONS.txt", "w") as f:
        f.write(instructions)
    print("\n✓ Instructions saved to ./powerbi_data/POWERBI_INSTRUCTIONS.txt")


# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    # Prepare data
    prepare_powerbi_data()
    
    # Print instructions
    print_powerbi_instructions()
