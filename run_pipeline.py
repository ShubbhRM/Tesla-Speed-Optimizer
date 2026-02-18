"""
================================================================================
TESLA ENERGY OPTIMIZATION - MAIN RUNNER
================================================================================
Run this script to execute the complete pipeline:
1. PySpark ETL
2. Python Visualizations
3. Power BI Data Preparation

Usage:
    python run_pipeline.py --input ./data/*.csv
    
Or run each step individually - see README.md
================================================================================
"""

import os
import sys
import argparse
from pathlib import Path


def print_banner():
    banner = """
    ╔══════════════════════════════════════════════════════════════════════════╗
    ║                                                                          ║
    ║   ⚡ TESLA MODEL 3 ENERGY OPTIMIZATION PIPELINE ⚡                        ║
    ║                                                                          ║
    ║   PySpark ETL → Python Visualization → Power BI                          ║
    ║                                                                          ║
    ╚══════════════════════════════════════════════════════════════════════════╝
    """
    print(banner)


def check_dependencies():
    """Check if required packages are installed."""
    print("\n📦 Checking dependencies...")
    
    required = ['pyspark', 'pandas', 'numpy', 'matplotlib', 'seaborn']
    missing = []
    
    for package in required:
        try:
            __import__(package)
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ✗ {package} (missing)")
            missing.append(package)
    
    if missing:
        print(f"\n⚠️  Missing packages: {', '.join(missing)}")
        print("   Run: pip install -r requirements.txt")
        return False
    
    print("  All dependencies satisfied!")
    return True


def run_etl(input_path, output_path):
    """Run the PySpark ETL pipeline."""
    print("\n" + "=" * 70)
    print("STEP 1: PYSPARK ETL PIPELINE")
    print("=" * 70)
    
    from pyspark_etl_pipeline import run_etl_pipeline
    
    df, results, optimal, spark = run_etl_pipeline(input_path, output_path)
    
    print("\n✓ ETL Complete!")
    return df, results, spark


def run_visualizations():
    """Generate all visualizations."""
    print("\n" + "=" * 70)
    print("STEP 2: GENERATING VISUALIZATIONS")
    print("=" * 70)
    
    from visualizations import main as viz_main
    
    data = viz_main()
    
    print("\n✓ Visualizations Complete!")
    return data


def run_powerbi_prep():
    """Prepare data for Power BI."""
    print("\n" + "=" * 70)
    print("STEP 3: POWER BI DATA PREPARATION")
    print("=" * 70)
    
    from powerbi_preparation import prepare_powerbi_data, print_powerbi_instructions
    
    prepare_powerbi_data()
    print_powerbi_instructions()
    
    print("\n✓ Power BI Preparation Complete!")


def main():
    print_banner()
    
    parser = argparse.ArgumentParser(
        description="Tesla Energy Optimization Pipeline"
    )
    parser.add_argument(
        "--input", 
        default="./data/*.csv",
        help="Input path to CSV files (supports wildcards)"
    )
    parser.add_argument(
        "--output",
        default="./output",
        help="Output directory for results"
    )
    parser.add_argument(
        "--skip-etl",
        action="store_true",
        help="Skip ETL step (use existing output)"
    )
    parser.add_argument(
        "--skip-viz",
        action="store_true",
        help="Skip visualization step"
    )
    parser.add_argument(
        "--skip-powerbi",
        action="store_true",
        help="Skip Power BI preparation"
    )
    
    args = parser.parse_args()
    
    # Check dependencies
    if not check_dependencies():
        print("\n❌ Please install missing dependencies first.")
        sys.exit(1)
    
    # Create output directories
    os.makedirs(args.output, exist_ok=True)
    os.makedirs("./visualizations", exist_ok=True)
    os.makedirs("./powerbi_data", exist_ok=True)
    
    # Run pipeline steps
    try:
        if not args.skip_etl:
            run_etl(args.input, args.output)
        else:
            print("\n⏭️  Skipping ETL (--skip-etl flag)")
        
        if not args.skip_viz:
            run_visualizations()
        else:
            print("\n⏭️  Skipping Visualizations (--skip-viz flag)")
        
        if not args.skip_powerbi:
            run_powerbi_prep()
        else:
            print("\n⏭️  Skipping Power BI prep (--skip-powerbi flag)")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    # Summary
    print("\n" + "=" * 70)
    print("🎉 PIPELINE COMPLETE!")
    print("=" * 70)
    print("""
    Output locations:
    ├── ./output/csv/          - Analytics CSVs (from ETL)
    ├── ./output/parquet/      - Parquet files (for Spark)
    ├── ./visualizations/      - PNG charts
    └── ./powerbi_data/        - Power BI ready files
    
    Next steps:
    1. Review visualizations in ./visualizations/
    2. Open Power BI and import files from ./powerbi_data/
    3. Follow instructions in ./powerbi_data/POWERBI_INSTRUCTIONS.txt
    """)


if __name__ == "__main__":
    main()
