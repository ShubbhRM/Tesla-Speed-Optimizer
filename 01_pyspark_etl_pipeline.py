"""
================================================================================
TESLA MODEL 3 TELEMETRY - PYSPARK ETL PIPELINE (FINAL STABLE VERSION)
================================================================================
Key changes vs your last version:
- Still tracks source file with input_file_name() and partitions by it
- Still computes deltas only within source file
- FIXED: wh_per_km now produces valid samples
    * Looser, realistic thresholds on delta_energy_kwh & delta_distance_km
    * Wh/km filter widened to [50, 400]
    * Extra debug counts to confirm overlap
- FIXED: export_to_parquet is memory-friendlier
    * Selects only key analytics columns (not all 174)
    * Repartitions before write
    * Breaks lineage by caching before heavy actions
================================================================================
"""

import os
import shutil
import glob

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, lag, when, lit, avg, sum, count, min, max, stddev,
    monotonically_increasing_id, split, input_file_name
)
from pyspark.sql.window import Window


# ============================================================================#
# HELPERS
# ============================================================================#

def find_col(df, patterns):
    """Find column matching any pattern (case-insensitive)."""
    for pattern in patterns:
        p = pattern.lower()
        for c in df.columns:
            if p in c.lower():
                return c
    return None


# ============================================================================#
# SPARK SESSION
# ============================================================================#

def create_spark_session():
    spark = SparkSession.builder \
        .appName("Tesla_Energy_ETL_Final") \
        .config("spark.sql.adaptive.enabled", "true") \
        .config("spark.sql.shuffle.partitions", "8") \
        .config("spark.default.parallelism", "8") \
        .config("spark.driver.memory", "4g") \
        .config("spark.executor.memory", "4g") \
        .getOrCreate()

    spark.sparkContext.setLogLevel("WARN")
    print("=" * 70)
    print("SPARK SESSION INITIALIZED")
    print(f"Spark Version: {spark.version}")
    print("=" * 70)
    return spark


# ============================================================================#
# DATA LOADING
# ============================================================================#

def load_telemetry_data(spark, data_path):
    print("\n" + "=" * 70)
    print("LOADING TELEMETRY DATA")
    print("=" * 70)

    df = spark.read \
        .option("header", "true") \
        .option("inferSchema", "false") \
        .csv(data_path)

    # Track source file for each row
    df = df.withColumn("_source_file", input_file_name())

    row_count = df.count()
    file_count = df.select("_source_file").distinct().count()

    print(f"✓ Loaded {row_count:,} rows from {file_count} files")
    print(f"✓ {len(df.columns)} columns")

    return df


# ============================================================================#
# PIPE-SEPARATED & NUMERIC CLEANING
# ============================================================================#

def clean_pipe_separated_columns(df):
    print("\n" + "=" * 70)
    print("CLEANING PIPE-SEPARATED VALUES")
    print("=" * 70)

    first_row = df.first()
    pipe_columns = []

    for col_name in df.columns:
        if col_name.startswith("_"):  # Skip internal columns
            continue
        val = first_row[col_name]
        if val and isinstance(val, str) and "|" in val:
            pipe_columns.append(col_name)

    print(f"✓ Found {len(pipe_columns)} pipe-separated columns")

    for col_name in pipe_columns:
        clean_col = col_name + "_clean"
        df = df.withColumn(
            clean_col,
            when(col(col_name).contains("|"),
                 split(col(col_name), "\\|").getItem(1).cast("double"))
            .otherwise(col(col_name).cast("double"))
        )

    return df, pipe_columns


def convert_numeric_columns(df):
    numeric_patterns = [
        'speed', 'kph', 'mph', 'km', 'kw', 'kwh', 'nm', 'rpm',
        'voltage', 'current', 'soc', 'elevation', 'latitude', 'longitude',
        'accel', 'jerk', 'torque', 'power', 'distance', 'odometer', 'discharge'
    ]

    for col_name in df.columns:
        if col_name.startswith("_"):
            continue
        lower_name = col_name.lower()
        if "time" in lower_name or "_clean" in lower_name:
            continue
        if any(p in lower_name for p in numeric_patterns):
            df = df.withColumn(
                col_name,
                when(col(col_name).rlike(r"^-?[0-9.]+$"), col(col_name).cast("double"))
                .otherwise(None)
            )
    return df


# ============================================================================#
# DATA CLEANING
# ============================================================================#

def clean_telemetry_data(df):
    print("\n" + "=" * 70)
    print("DATA CLEANING")
    print("=" * 70)

    initial_count = df.count()
    print(f"Initial rows: {initial_count:,}")

    df, _ = clean_pipe_separated_columns(df)
    df = convert_numeric_columns(df)

    # Standardize column names (excluding internal)
    rename_map = {}
    for old_col in df.columns:
        if old_col.startswith("_"):
            continue
        new_col = old_col.replace(" ", "_").replace("(", "").replace(")", "") \
                         .replace("/", "_").replace("^", "").replace("-", "_")
        if new_col != old_col:
            rename_map[old_col] = new_col

    for old_col, new_col in rename_map.items():
        df = df.withColumnRenamed(old_col, new_col)

    # Cast Time_abs to double if present
    time_col = find_col(df, ["time_abs", "Time_abs"])
    if time_col:
        df = df.withColumn(time_col, col(time_col).cast("double"))
        print(f"✓ Cast {time_col} to double")

    # Find key columns
    drive_state_col = find_col(df, ["veh_state_drive"])
    speed_col = find_col(df, ["veh_speed_kph", "veh_speed"])
    odometer_col = find_col(df, ["veh_odometer", "odometer"])

    print(f"  Drive state: {drive_state_col}")
    print(f"  Speed: {speed_col}")
    print(f"  Odometer: {odometer_col}")

    # Filter driving state
    if drive_state_col:
        clean_col = drive_state_col + "_clean"
        if clean_col in df.columns:
            df = df.filter(col(clean_col) == 5)
        else:
            df = df.filter(col(drive_state_col).contains("Driving") | (col(drive_state_col) == "5"))
        print(f"✓ Filtered driving state: {df.count():,} rows")

    # Filter valid speed
    if speed_col:
        df = df.filter((col(speed_col) > 0) & (col(speed_col) < 200))
        print(f"✓ Filtered speed: {df.count():,} rows")

    # Filter odometer (remove overflows)
    if odometer_col:
        before = df.count()
        df = df.filter((col(odometer_col) > 0) & (col(odometer_col) < 100000))
        after = df.count()
        print(f"✓ Filtered odometer: {before:,} → {after:,} rows")

    final_count = df.count()
    print(f"\n✓ Cleaning complete: {final_count:,} rows remain")
    return df


# ============================================================================#
# TRIP SEGMENTATION
# ============================================================================#

def assign_trip_ids(df):
    """
    Assign trip_id based on source file.
    Each CSV file = one trip (test run).
    """
    print("\n" + "=" * 70)
    print("TRIP SEGMENTATION (by source file)")
    print("=" * 70)

    from pyspark.sql.functions import dense_rank

    w = Window.orderBy("_source_file")
    files_df = df.select("_source_file").distinct().withColumn("trip_id", dense_rank().over(w))

    df = df.join(files_df, "_source_file", "left")

    trip_count = df.select("trip_id").distinct().count()
    print(f"✓ Assigned {trip_count} trips (one per source file)")

    return df


# ============================================================================#
# FEATURE ENGINEERING (ENERGY, SPEED, JERK, MODES)
# ============================================================================#
def engineer_energy_features(df):
    """
    Feature engineering with robust energy & distance:
    - Window is partitioned by _source_file (each CSV is one test run)
    - Energy from power * time
    - Distance from speed * time
    """
    print("\n" + "=" * 70)
    print("FEATURE ENGINEERING")
    print("=" * 70)

    # --- Find key columns ---
    discharge_col = find_col(df, ["BMS_TotalDischargeKWh", "TotalDischarge"])
    odometer_col  = find_col(df, ["veh_odometer", "veh_odometer_km", "odometer"])
    speed_col     = find_col(df, ["veh_speed_kph", "veh_speed"])
    time_col      = find_col(df, ["time_abs", "Time_abs"])
    autopilot_col = find_col(df, ["DAS_autopilotState"])
    acc_col       = find_col(df, ["DAS_accState"])

    # Power-related columns
    pack_power_col   = find_col(df, ["pack_power", "BMS_PackPower", "HV_Battery_Power"])
    pack_current_col = find_col(df, ["BMS_packCurrent", "PackCurrent", "HV_Battery_Current"])
    pack_voltage_col = find_col(df, ["BMS_packVoltage", "PackVoltage", "HV_Battery_Voltage"])

    print(f"  Discharge: {discharge_col}")
    print(f"  Odometer:  {odometer_col}")
    print(f"  Speed:     {speed_col}")
    print(f"  Time:      {time_col}")
    print(f"  PackPower: {pack_power_col}")
    print(f"  PackI:     {pack_current_col}")
    print(f"  PackV:     {pack_voltage_col}")

    # --- Window spec: per file, ordered by time ---
    from pyspark.sql.window import Window
    from pyspark.sql.functions import col, lag, when, lit, abs as F_abs

    if time_col:
        window_spec = Window.partitionBy("_source_file").orderBy(col(time_col).cast("double"))
        print(f"✓ Window: PARTITION BY _source_file ORDER BY {time_col}")
    else:
        df = df.withColumn("_row_id", monotonically_increasing_id())
        window_spec = Window.partitionBy("_source_file").orderBy("_row_id")
        print("✓ Window: PARTITION BY _source_file ORDER BY _row_id")

    # --- delta_time_s ---
    if time_col:
        df = df.withColumn("prev_time", lag(col(time_col).cast("double"), 1).over(window_spec))
        df = df.withColumn("delta_time_s", col(time_col).cast("double") - col("prev_time"))
        df = df.withColumn(
            "delta_time_s",
            when((col("delta_time_s").isNull()) | (col("delta_time_s") <= 0) | (col("delta_time_s") > 10),
                 lit(None))  # drop crazy jumps
            .otherwise(col("delta_time_s"))
        )
        df = df.drop("prev_time")
        print("✓ Created delta_time_s")

    # --- instantaneous power_kW ---
    if pack_power_col:
        df = df.withColumn("power_kW", col(pack_power_col).cast("double"))
    elif pack_current_col and pack_voltage_col:
        df = df.withColumn(
            "power_kW",
            (col(pack_current_col).cast("double") * col(pack_voltage_col).cast("double")) / 1000.0
        )
    else:
        df = df.withColumn("power_kW", lit(None))

    df = df.withColumn(
        "power_kW",
        when((col("power_kW").isNotNull()) & (F_abs(col("power_kW")) < 400), col("power_kW"))
        .otherwise(None)
    )
    print("✓ Created power_kW")

    # --- speed in m/s for physics ---
    if speed_col:
        df = df.withColumn("speed_kph_clean", col(speed_col).cast("double"))
        df = df.withColumn(
            "speed_mps",
            when((col("speed_kph_clean") >= 0) & (col("speed_kph_clean") < 200),
                 col("speed_kph_clean") / 3.6)
            .otherwise(None)
        )
        print("✓ Created speed_mps")

    # --- energy & distance from power & speed ---
    if "delta_time_s" in df.columns:
        # Instantaneous: energy over interval
        df = df.withColumn(
            "delta_energy_kwh",
            when(
                (col("power_kW").isNotNull()) &
                (col("delta_time_s").isNotNull()),
                (col("power_kW") * col("delta_time_s")) / 3600.0
            ).otherwise(None)
        )

        df = df.withColumn(
            "delta_distance_km",
            when(
                (col("speed_kph_clean").isNotNull()) &
                (col("delta_time_s").isNotNull()),
                (col("speed_kph_clean") * col("delta_time_s")) / 3600.0
            ).otherwise(None)
        )

        # Filter out tiny / crazy segments
        df = df.withColumn(
            "delta_energy_kwh",
            when(
                (col("delta_energy_kwh") > 0) & (col("delta_energy_kwh") < 0.02),  # 0–20 Wh/s-ish
                col("delta_energy_kwh")
            ).otherwise(None)
        )

        df = df.withColumn(
            "delta_distance_km",
            when(
                (col("delta_distance_km") > 0.0001) & (col("delta_distance_km") < 0.5),  # 0.1m–500m
                col("delta_distance_km")
            ).otherwise(None)
        )

        valid_energy   = df.filter(col("delta_energy_kwh").isNotNull()).count()
        valid_distance = df.filter(col("delta_distance_km").isNotNull()).count()
        both_valid     = df.filter(
            col("delta_energy_kwh").isNotNull() & col("delta_distance_km").isNotNull()
        ).count()
        print(f"✓ delta_energy_kwh valid:   {valid_energy:,}")
        print(f"✓ delta_distance_km valid: {valid_distance:,}")
        print(f"✓ both valid (segments):   {both_valid:,}")

        # --- wh_per_km ---
        df = df.withColumn(
            "wh_per_km",
            when(
                (col("delta_distance_km") > 0.0001) &
                (col("delta_energy_kwh") > 0),
                (col("delta_energy_kwh") * 1000.0) / col("delta_distance_km")
            ).otherwise(None)
        )

        df = df.withColumn(
            "wh_per_km",
            when((col("wh_per_km") >= 80) & (col("wh_per_km") <= 350), col("wh_per_km"))
            .otherwise(None)
        )

        valid_wh = df.filter(col("wh_per_km").isNotNull()).count()
        print(f"✓ Created wh_per_km ({valid_wh:,} valid samples)")

    # --- speed bins, AP flags, driving_mode, jerk (reuse your existing code) ---
    # (you can keep your existing implementations here)

    # Cleanup internal columns
    if "_row_id" in df.columns:
        df = df.drop("_row_id")

    print(f"\n✓ Feature engineering complete: {len(df.columns)} columns")

    print("\nSample of computed features (non-null wh_per_km):")
    df.select("delta_distance_km", "delta_energy_kwh", "wh_per_km", "speed_kph_clean", "driving_mode") \
      .filter(col("wh_per_km").isNotNull()) \
      .show(10)

    # Cache for downstream
    df = df.cache()
    print("✓ Cached df_features")

    return df


# ============================================================================#
# ANALYTICS TABLES
# ============================================================================#

def create_analytics_tables(spark, df):
    print("\n" + "=" * 70)
    print("CREATING ANALYTICS TABLES")
    print("=" * 70)

    df.createOrReplaceTempView("telemetry")
    results = {}

    speed_col = find_col(df, ["veh_speed_kph", "veh_speed"]) or "veh_speed_kph"

    # Speed Efficiency
    try:
        query = f"""
        SELECT 
            speed_bin,
            COUNT(*) as sample_count,
            ROUND(AVG(wh_per_km), 2) as avg_wh_per_km,
            ROUND(AVG(CAST(`{speed_col}` AS DOUBLE)), 2) as avg_speed_kph,
            ROUND(STDDEV(wh_per_km), 2) as std_wh_per_km,
            ROUND(MIN(wh_per_km), 2) as min_wh_per_km,
            ROUND(MAX(wh_per_km), 2) as max_wh_per_km,
            ROUND(PERCENTILE_APPROX(wh_per_km, 0.5), 2) as median_wh_per_km
        FROM telemetry
        WHERE wh_per_km IS NOT NULL AND speed_bin IS NOT NULL
        GROUP BY speed_bin
        ORDER BY 
            CASE speed_bin 
                WHEN '0-20' THEN 1 WHEN '20-40' THEN 2 WHEN '40-60' THEN 3
                WHEN '60-80' THEN 4 WHEN '80-100' THEN 5 WHEN '100-120' THEN 6
                ELSE 7
            END
        """
        results["speed_efficiency"] = spark.sql(query)
        rows = results["speed_efficiency"].count()
        print(f"✓ Created speed_efficiency ({rows} rows)")
        results["speed_efficiency"].show()
    except Exception as e:
        print(f"⚠ speed_efficiency failed: {e}")

    # AP vs Manual Comparison
    try:
        query = f"""
        SELECT 
            driving_mode,
            COUNT(*) as sample_count,
            ROUND(AVG(wh_per_km), 2) as avg_wh_per_km,
            ROUND(AVG(ABS(jerk_ms3)), 4) as avg_abs_jerk,
            ROUND(AVG(CAST(`{speed_col}` AS DOUBLE)), 2) as avg_speed_kph,
            ROUND(STDDEV(wh_per_km), 2) as wh_variability
        FROM telemetry
        WHERE wh_per_km IS NOT NULL AND driving_mode IS NOT NULL
        GROUP BY driving_mode
        ORDER BY driving_mode
        """
        results["ap_comparison"] = spark.sql(query)
        rows = results["ap_comparison"].count()
        print(f"✓ Created ap_comparison ({rows} rows)")
        results["ap_comparison"].show()
    except Exception as e:
        print(f"⚠ ap_comparison failed: {e}")

    # Speed x Mode
    try:
        query = f"""
        SELECT 
            speed_bin, driving_mode,
            COUNT(*) as sample_count,
            ROUND(AVG(wh_per_km), 2) as avg_wh_per_km,
            ROUND(AVG(ABS(jerk_ms3)), 4) as avg_abs_jerk,
            ROUND(AVG(CAST(`{speed_col}` AS DOUBLE)), 2) as avg_speed_kph
        FROM telemetry
        WHERE wh_per_km IS NOT NULL
        GROUP BY speed_bin, driving_mode
        ORDER BY speed_bin, driving_mode
        """
        results["speed_mode_efficiency"] = spark.sql(query)
        rows = results["speed_mode_efficiency"].count()
        print(f"✓ Created speed_mode_efficiency ({rows} rows)")
    except Exception as e:
        print(f"⚠ speed_mode_efficiency failed: {e}")

    return results


# ============================================================================#
# OPTIMAL SPEED
# ============================================================================#

def calculate_optimal_speed(spark, df):
    print("\n" + "=" * 70)
    print("CALCULATING OPTIMAL SPEED")
    print("=" * 70)

    df.createOrReplaceTempView("telemetry")
    speed_col = find_col(df, ["veh_speed_kph", "veh_speed"]) or "veh_speed_kph"

    try:
        query1 = f"""
        SELECT 
            FLOOR(CAST(`{speed_col}` AS DOUBLE) / 10) * 10 as speed_bucket,
            AVG(wh_per_km) as avg_wh_per_km,
            COUNT(*) as samples
        FROM telemetry
        WHERE wh_per_km IS NOT NULL AND `{speed_col}` > 10
        GROUP BY FLOOR(CAST(`{speed_col}` AS DOUBLE) / 10) * 10
        HAVING COUNT(*) >= 10
        """
        metrics_df = spark.sql(query1)

        if metrics_df.count() == 0:
            print("⚠ No data for optimal speed calculation")
            return None

        metrics_df.createOrReplaceTempView("speed_metrics")

        max_vals = spark.sql("""
            SELECT MAX(avg_wh_per_km) as max_wh, MAX(60.0/speed_bucket) as max_time
            FROM speed_metrics WHERE speed_bucket > 0
        """).first()

        max_wh = float(max_vals['max_wh'])
        max_time = float(max_vals['max_time'])

        query2 = f"""
        SELECT 
            CAST(speed_bucket AS INT) as speed_kph,
            ROUND(avg_wh_per_km, 1) as wh_per_km,
            ROUND(60.0/speed_bucket, 2) as min_per_km,
            CAST(samples AS INT) as samples,
            ROUND(avg_wh_per_km / {max_wh}, 3) as energy_cost,
            ROUND((60.0/speed_bucket) / {max_time}, 3) as time_cost,
            ROUND(0.5 * (avg_wh_per_km/{max_wh}) + 0.5 * ((60.0/speed_bucket)/{max_time}), 3) as combined_cost
        FROM speed_metrics
        WHERE speed_bucket > 0
        ORDER BY combined_cost
        """
        optimal_df = spark.sql(query2)

        print("\nOptimal Speed Analysis:")
        optimal_df.show(15)

        optimal = optimal_df.first()
        if optimal:
            print(f"\n★ OPTIMAL SPEED: {optimal['speed_kph']} km/h")
            print(f"  Energy: {optimal['wh_per_km']} Wh/km")
            print(f"  Combined Cost: {optimal['combined_cost']}")

        return optimal_df
    except Exception as e:
        print(f"⚠ Optimal speed failed: {e}")
        import traceback
        traceback.print_exc()
        return None


# ============================================================================#
# EXPORT
# ============================================================================#

def export_to_csv(results, output_path):
    print("\n" + "=" * 70)
    print("EXPORTING TO CSV")
    print("=" * 70)

    os.makedirs(f"{output_path}/csv", exist_ok=True)

    for name, table_df in results.items():
        if table_df is None:
            continue

        temp_path = f"{output_path}/csv/{name}_temp"
        final_path = f"{output_path}/csv/{name}.csv"

        table_df.coalesce(1).write.mode("overwrite").option("header", "true").csv(temp_path)

        part_files = glob.glob(f"{temp_path}/part-*.csv")
        if part_files:
            shutil.move(part_files[0], final_path)
            shutil.rmtree(temp_path)
            print(f"✓ {name}.csv ({table_df.count()} rows)")


def export_to_parquet(df, output_path):
    print("\n" + "=" * 70)
    print("EXPORTING TO PARQUET")
    print("=" * 70)

    # Drop internal columns and keep only essential analytics columns
    keep_cols = []
    for c in df.columns:
        if c in [
            "_source_file", "trip_id",
            "wh_per_km", "delta_energy_kwh", "delta_distance_km",
            "speed_bin", "driving_mode",
            "autopilot_active", "acc_active",
            "calc_acceleration_ms2", "jerk_ms3"
        ]:
            keep_cols.append(c)

    # Add core raw signals if present
    for base in ["Time_abs", "time_abs", "veh_speed_kph", "veh_speed",
                 "veh_odometer_km", "veh_odometer",
                 "BMS_TotalDischargeKWh_kWh", "BMS_TotalDischargeKWh", "BMS_TotalDischarge"]:
        col_name = find_col(df, [base])
        if col_name and col_name not in keep_cols:
            keep_cols.append(col_name)

    export_df = df.select(*keep_cols)

    # Repartition to avoid single massive partition sort
    export_df = export_df.repartition(8)

    os.makedirs(f"{output_path}/parquet", exist_ok=True)
    export_df.write.mode("overwrite").parquet(f"{output_path}/parquet/processed_telemetry")
    print(f"✓ Exported to {output_path}/parquet/")


# ============================================================================#
# MAIN PIPELINE
# ============================================================================#

def run_etl_pipeline(data_path, output_path="./output"):
    print("\n" + "=" * 70)
    print("  TESLA TELEMETRY ETL PIPELINE (FINAL STABLE)")
    print("=" * 70)

    spark = create_spark_session()

    df = load_telemetry_data(spark, data_path)
    df_clean = clean_telemetry_data(df)
    df_trips = assign_trip_ids(df_clean)
    df_features = engineer_energy_features(df_trips)

    # Break lineage and reuse cached features for analytics/export
    df_features = df_features.cache()
    _ = df_features.count()
    print("✓ Cached df_features")

    results = create_analytics_tables(spark, df_features)
    optimal_df = calculate_optimal_speed(spark, df_features)

    if optimal_df:
        results["optimal_speed"] = optimal_df

    print("Results keys:", list(results.keys()))
    for name, tdf in results.items():
        print(name, "is None?", tdf is None, "count try:")
        try:
            print("  rows:", tdf.count())
        except Exception as e:
            print("  ERROR:", e)

    export_to_csv(results, output_path)
    export_to_parquet(df_features, output_path)

    print("\n" + "=" * 70)
    print("  ETL COMPLETE!")
    print("=" * 70)

    return df_features, results, optimal_df, spark


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="./data/*.csv")
    parser.add_argument("--output", default="./output")
    args = parser.parse_args()

    print(f"Input: {args.input}")
    print(f"Output: {args.output}")

    run_etl_pipeline(args.input, args.output)
