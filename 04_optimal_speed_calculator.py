"""
================================================================================
OPTIMAL SPEED CALCULATION - FIXED FOR SPARK 4.0
================================================================================
This replaces the CTE-based query that fails in Spark 4.0.1

Two options provided:
1. PySpark version (replace in your ETL script)
2. Pure Python/Pandas version (run after ETL on exported CSVs)
================================================================================
"""

# ============================================================================
# OPTION 1: PYSPARK VERSION (Replace in 01_pyspark_etl_pipeline.py)
# ============================================================================

def calculate_optimal_speed_fixed(spark, df):
    """
    Calculate the optimal speed band that minimizes combined 
    energy consumption and travel time.
    
    FIXED: Avoids CTE (WITH clause) that causes Spark 4.0.1 bug.
    Uses temporary views instead.
    """
    print("\n" + "=" * 70)
    print("CALCULATING OPTIMAL SPEED BAND")
    print("=" * 70)
    
    df.createOrReplaceTempView("telemetry")
    
    # Find speed column
    cols = df.columns
    speed_col = next((c for c in cols if "veh_speed" in c.lower() and "_clean" not in c), None)
    if not speed_col:
        speed_col = "veh_speed_kph"
    
    print(f"Using speed column: {speed_col}")
    
    try:
        # Step 1: Create speed_metrics as a TEMP VIEW (not CTE)
        query_metrics = f"""
            SELECT 
                FLOOR(CAST(`{speed_col}` AS DOUBLE) / 10) * 10 as speed_bucket,
                AVG(wh_per_km) as avg_wh_per_km,
                COUNT(*) as samples
            FROM telemetry
            WHERE wh_per_km IS NOT NULL 
              AND wh_per_km > 0 
              AND wh_per_km < 400
              AND `{speed_col}` > 10
            GROUP BY FLOOR(CAST(`{speed_col}` AS DOUBLE) / 10) * 10
            HAVING COUNT(*) >= 10
        """
        
        speed_metrics_df = spark.sql(query_metrics)
        speed_metrics_df.createOrReplaceTempView("speed_metrics")
        
        print(f"✓ Created speed_metrics temp view")
        
        # Step 2: Get max values for normalization
        max_values = spark.sql("""
            SELECT 
                MAX(avg_wh_per_km) as max_wh,
                MAX(60.0 / speed_bucket) as max_time
            FROM speed_metrics
            WHERE speed_bucket > 0
        """).first()
        
        max_wh = float(max_values['max_wh'])
        max_time = float(max_values['max_time'])
        
        print(f"✓ Normalization: max_wh={max_wh:.2f}, max_time={max_time:.2f}")
        
        # Step 3: Calculate normalized costs (inject max values directly)
        query_final = f"""
            SELECT 
                CAST(speed_bucket AS INT) as speed_kph,
                ROUND(avg_wh_per_km, 1) as wh_per_km,
                ROUND(60.0 / speed_bucket, 2) as min_per_km,
                CAST(samples AS INT) as samples,
                ROUND(avg_wh_per_km / {max_wh}, 3) as energy_cost,
                ROUND((60.0 / speed_bucket) / {max_time}, 3) as time_cost,
                ROUND(0.5 * (avg_wh_per_km / {max_wh}) + 0.5 * ((60.0 / speed_bucket) / {max_time}), 3) as combined_cost
            FROM speed_metrics
            WHERE speed_bucket > 0
            ORDER BY combined_cost ASC
        """
        
        optimal_df = spark.sql(query_final)
        
        print("\nSpeed vs Combined Cost Analysis:")
        optimal_df.show(20, truncate=False)
        
        # Get the optimal speed
        optimal_row = optimal_df.first()
        if optimal_row:
            print(f"\n{'='*50}")
            print(f"★ OPTIMAL SPEED: {optimal_row['speed_kph']} km/h")
            print(f"  - Energy:        {optimal_row['wh_per_km']} Wh/km")
            print(f"  - Time:          {optimal_row['min_per_km']} min/km")
            print(f"  - Combined Cost: {optimal_row['combined_cost']}")
            print(f"{'='*50}")
        
        # Clean up temp view
        spark.catalog.dropTempView("speed_metrics")
        
        return optimal_df
        
    except Exception as e:
        print(f"⚠ Could not calculate optimal speed: {e}")
        import traceback
        traceback.print_exc()
        return None


# ============================================================================
# OPTION 2: PURE PYTHON/PANDAS VERSION (Run after ETL)
# ============================================================================

def calculate_optimal_speed_pandas(csv_path="./output/csv/speed_efficiency.csv"):
    """
    Calculate optimal speed from the exported speed_efficiency.csv
    
    Run this after your PySpark ETL completes.
    
    Usage:
        python 04_optimal_speed_calculator.py
    """
    import pandas as pd
    import numpy as np
    
    print("\n" + "=" * 70)
    print("CALCULATING OPTIMAL SPEED (Pandas)")
    print("=" * 70)
    
    # Load speed efficiency data
    df = pd.read_csv(csv_path)
    print(f"✓ Loaded {len(df)} speed bins from {csv_path}")
    print(df)
    
    # Extract numeric speed from bin labels (e.g., "60-80" -> 70)
    def get_bin_midpoint(bin_label):
        if bin_label == "120+":
            return 130
        parts = bin_label.split("-")
        return (int(parts[0]) + int(parts[1])) / 2
    
    df['speed_midpoint'] = df['speed_bin'].apply(get_bin_midpoint)
    
    # Calculate time cost (minutes per km)
    df['min_per_km'] = 60.0 / df['speed_midpoint']
    
    # Normalize costs (0-1 scale)
    df['energy_cost'] = df['avg_wh_per_km'] / df['avg_wh_per_km'].max()
    df['time_cost'] = df['min_per_km'] / df['min_per_km'].max()
    
    # Combined cost (equal weight: α = 0.5)
    df['combined_cost'] = 0.5 * df['energy_cost'] + 0.5 * df['time_cost']
    
    # Sort by combined cost
    df_sorted = df.sort_values('combined_cost')
    
    print("\n" + "-" * 50)
    print("Speed vs Combined Cost Analysis:")
    print("-" * 50)
    print(df_sorted[['speed_bin', 'speed_midpoint', 'avg_wh_per_km', 'min_per_km', 
                     'energy_cost', 'time_cost', 'combined_cost']].to_string(index=False))
    
    # Get optimal
    optimal = df_sorted.iloc[0]
    
    print(f"\n{'='*50}")
    print(f"★ OPTIMAL SPEED BIN: {optimal['speed_bin']}")
    print(f"  - Midpoint:      {optimal['speed_midpoint']:.0f} km/h")
    print(f"  - Energy:        {optimal['avg_wh_per_km']:.1f} Wh/km")
    print(f"  - Time:          {optimal['min_per_km']:.2f} min/km")
    print(f"  - Combined Cost: {optimal['combined_cost']:.3f}")
    print(f"{'='*50}")
    
    # Save results
    output_path = csv_path.replace("speed_efficiency", "optimal_speed")
    df_sorted.to_csv(output_path, index=False)
    print(f"\n✓ Saved optimal speed analysis to {output_path}")
    
    return df_sorted


# ============================================================================
# MAIN - Run the Pandas version standalone
# ============================================================================

if __name__ == "__main__":
    import sys
    
    # Default path or command line argument
    csv_path = sys.argv[1] if len(sys.argv) > 1 else "./output/csv/speed_efficiency.csv"
    
    try:
        result = calculate_optimal_speed_pandas(csv_path)
    except FileNotFoundError:
        print(f"❌ File not found: {csv_path}")
        print("   Make sure you've run the PySpark ETL first!")
        sys.exit(1)