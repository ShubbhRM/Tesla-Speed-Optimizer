"""
================================================================================
DEBUG SCRIPT: Diagnose NULL wh_per_km values
================================================================================
Run this to understand why energy efficiency calculation is failing.

Usage:
    spark-submit debug_energy_calculation.py --input "./data/raw_data/*.csv"
================================================================================
"""

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, min, max, avg, sum, when, isnan, isnull, lit
from pyspark.sql.window import Window
from pyspark.sql.functions import lag, split

def create_spark_session():
    spark = SparkSession.builder \
        .appName("Debug_Energy_Calculation") \
        .config("spark.driver.memory", "4g") \
        .getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def debug_energy_data(spark, data_path):
    print("\n" + "=" * 70)
    print("DEBUGGING ENERGY CALCULATION")
    print("=" * 70)
    
    # Load raw data
    df = spark.read.option("header", "true").option("inferSchema", "false").csv(data_path)
    
    print(f"\n✓ Loaded {df.count():,} rows")
    
    # Find relevant columns
    cols = df.columns
    print(f"\n📋 Looking for energy-related columns...")
    
    discharge_cols = [c for c in cols if 'discharge' in c.lower()]
    odometer_cols = [c for c in cols if 'odometer' in c.lower()]
    
    print(f"   Discharge columns found: {discharge_cols}")
    print(f"   Odometer columns found: {odometer_cols}")
    
    if not discharge_cols:
        print("\n❌ NO DISCHARGE COLUMN FOUND!")
        return
    
    discharge_col = discharge_cols[0]
    odometer_col = odometer_cols[0] if odometer_cols else None
    
    # Check raw values
    print(f"\n📊 Sample raw values for {discharge_col}:")
    df.select(discharge_col).show(10, truncate=False)
    
    # Check if it's pipe-separated
    first_val = df.select(discharge_col).first()[0]
    print(f"\n   First value: '{first_val}'")
    print(f"   Type: {type(first_val)}")
    print(f"   Contains pipe: {'|' in str(first_val) if first_val else 'N/A'}")
    
    # Try to extract numeric value
    if first_val and '|' in str(first_val):
        print(f"\n⚠️  Pipe-separated format detected! Extracting numeric part...")
        df = df.withColumn(
            "discharge_numeric",
            split(col(discharge_col), "\\|").getItem(1).cast("double")
        )
    else:
        df = df.withColumn(
            "discharge_numeric",
            col(discharge_col).cast("double")
        )
    
    # Check numeric conversion
    print(f"\n📊 Discharge after numeric conversion:")
    df.select(discharge_col, "discharge_numeric").show(10, truncate=False)
    
    # Check for NULL values
    null_count = df.filter(col("discharge_numeric").isNull()).count()
    valid_count = df.filter(col("discharge_numeric").isNotNull()).count()
    print(f"\n   NULL discharge values: {null_count:,}")
    print(f"   Valid discharge values: {valid_count:,}")
    
    if valid_count == 0:
        print("\n❌ ALL DISCHARGE VALUES ARE NULL AFTER CONVERSION!")
        print("   Check if the column format is different than expected.")
        return
    
    # Check discharge statistics
    print(f"\n📊 Discharge statistics:")
    df.select("discharge_numeric").summary("min", "max", "mean").show()
    
    # Check if values are changing
    print(f"\n📊 Checking if discharge values change over time...")
    
    # Order by a time column if available
    time_col = next((c for c in cols if 'time' in c.lower() and 'abs' in c.lower()), None)
    if not time_col:
        time_col = next((c for c in cols if 'time' in c.lower()), None)
    
    if time_col:
        print(f"   Using time column: {time_col}")
        df = df.withColumn("time_numeric", col(time_col).cast("double"))
        window = Window.orderBy("time_numeric")
        
        df = df.withColumn("prev_discharge", lag("discharge_numeric", 1).over(window))
        df = df.withColumn("delta_discharge", col("discharge_numeric") - col("prev_discharge"))
        
        print(f"\n📊 Delta discharge (change between samples):")
        df.select("discharge_numeric", "prev_discharge", "delta_discharge").show(20, truncate=False)
        
        # Statistics on delta
        print(f"\n📊 Delta discharge statistics:")
        df.select("delta_discharge").summary("min", "max", "mean", "count").show()
        
        # Count positive deltas
        positive_delta = df.filter(col("delta_discharge") > 0).count()
        zero_delta = df.filter(col("delta_discharge") == 0).count()
        negative_delta = df.filter(col("delta_discharge") < 0).count()
        
        print(f"\n   Positive delta (discharging): {positive_delta:,}")
        print(f"   Zero delta (no change): {zero_delta:,}")
        print(f"   Negative delta (charging/reset): {negative_delta:,}")
        
        if positive_delta == 0:
            print("\n❌ NO POSITIVE DISCHARGE DELTAS!")
            print("   This means battery discharge is not increasing.")
            print("   Possible causes:")
            print("   - Vehicle was charging, not driving")
            print("   - BMS values are cumulative from vehicle lifetime, not trip")
            print("   - Data resolution too low to see changes")
    
    # Check odometer similarly
    if odometer_col:
        print(f"\n" + "=" * 50)
        print(f"📊 Checking odometer: {odometer_col}")
        
        # Check if pipe-separated
        first_odo = df.select(odometer_col).first()[0]
        if first_odo and '|' in str(first_odo):
            df = df.withColumn("odometer_numeric", split(col(odometer_col), "\\|").getItem(1).cast("double"))
        else:
            df = df.withColumn("odometer_numeric", col(odometer_col).cast("double"))
        
        df = df.withColumn("prev_odometer", lag("odometer_numeric", 1).over(window))
        df = df.withColumn("delta_odometer", col("odometer_numeric") - col("prev_odometer"))
        
        print(f"\n📊 Delta odometer (distance between samples):")
        df.select("odometer_numeric", "prev_odometer", "delta_odometer").show(20, truncate=False)
        
        # Check for valid distance changes
        valid_distance = df.filter(col("delta_odometer") > 0.001).count()
        print(f"\n   Rows with delta_odometer > 0.001 km: {valid_distance:,}")
        
        # Now try to calculate wh_per_km
        print(f"\n" + "=" * 50)
        print("📊 Attempting wh_per_km calculation...")
        
        df = df.withColumn(
            "wh_per_km_test",
            when(
                (col("delta_odometer") > 0.001) & (col("delta_discharge") > 0),
                (col("delta_discharge") * 1000) / col("delta_odometer")
            ).otherwise(None)
        )
        
        df.select("delta_discharge", "delta_odometer", "wh_per_km_test").show(30, truncate=False)
        
        valid_wh = df.filter(col("wh_per_km_test").isNotNull()).count()
        print(f"\n   Valid wh_per_km values: {valid_wh:,}")
        
        if valid_wh > 0:
            print(f"\n📊 wh_per_km statistics:")
            df.select("wh_per_km_test").filter(col("wh_per_km_test").isNotNull()).summary().show()
        else:
            print("\n❌ NO VALID wh_per_km VALUES!")
            print("   Check if both delta_discharge AND delta_odometer are positive simultaneously.")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="./data/raw_data/*.csv")
    args = parser.parse_args()
    
    spark = create_spark_session()
    debug_energy_data(spark, args.input)
    spark.stop()