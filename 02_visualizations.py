"""
================================================================================
TESLA MODEL 3 TELEMETRY - DATA VISUALIZATION
================================================================================
Project: Energy-Optimal Driving Analysis
Author: [Your Name]

This script creates publication-quality visualizations using:
- Matplotlib for base plotting
- Seaborn for statistical visualizations
- Custom styling for professional appearance

Visualizations:
1. Energy Efficiency vs Speed Curve (with optimal zone)
2. Autopilot vs Manual Performance Comparison
3. Combined Cost Optimization Chart
4. SOC Prediction & Battery Analysis
5. Traffic Density Impact Analysis
6. Driving Smoothness (Jerk) Distribution
================================================================================
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.patches import Rectangle, FancyBboxPatch
from matplotlib.lines import Line2D
import matplotlib.gridspec as gridspec
from scipy import stats
from scipy.optimize import minimize_scalar
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# STYLE CONFIGURATION
# ============================================================================

def set_tesla_style():
    """
    Set custom matplotlib style inspired by Tesla's design language.
    Dark theme with accent colors.
    """
    plt.style.use('dark_background')
    
    # Custom color palette
    colors = {
        'background': '#0f172a',
        'card': '#1e293b',
        'text': '#e2e8f0',
        'text_secondary': '#94a3b8',
        'accent_red': '#ef4444',
        'accent_orange': '#f97316',
        'accent_green': '#22c55e',
        'accent_blue': '#3b82f6',
        'accent_purple': '#8b5cf6',
        'grid': '#334155'
    }
    
    plt.rcParams.update({
        'figure.facecolor': colors['background'],
        'axes.facecolor': colors['card'],
        'axes.edgecolor': colors['grid'],
        'axes.labelcolor': colors['text'],
        'axes.titlecolor': colors['text'],
        'text.color': colors['text'],
        'xtick.color': colors['text_secondary'],
        'ytick.color': colors['text_secondary'],
        'grid.color': colors['grid'],
        'grid.alpha': 0.3,
        'legend.facecolor': colors['card'],
        'legend.edgecolor': colors['grid'],
        'font.family': 'sans-serif',
        'font.size': 10,
        'axes.titlesize': 14,
        'axes.labelsize': 11,
        'figure.dpi': 150,
        'savefig.dpi': 300,
        'savefig.bbox': 'tight',
        'savefig.facecolor': colors['background']
    })
    
    return colors


# ============================================================================
# DATA LOADING
# ============================================================================

def load_analytics_data(csv_path="./output/csv"):
    """
    Load the analytics tables exported from PySpark ETL.
    """
    data = {}
    
    tables = [
        'speed_efficiency',
        'ap_comparison', 
        'speed_mode_efficiency',
        'optimal_speed',
        'traffic_impact',
        'time_series'
    ]
    
    for table in tables:
        try:
            df = pd.read_csv(f"{csv_path}/{table}.csv")
            data[table] = df
            print(f"✓ Loaded {table}: {len(df)} rows")
        except FileNotFoundError:
            print(f"⚠ {table}.csv not found")
    
    return data


def generate_sample_data():
    """
    Generate realistic sample data for visualization development.
    Based on typical Tesla Model 3 characteristics.
    """
    np.random.seed(42)
    
    # Speed efficiency data (physics-based model)
    speeds = np.arange(10, 145, 5)
    
    # Energy model: rolling resistance + aero drag + drivetrain losses
    # Wh/km = base + aero_coefficient * speed^2
    base_consumption = 80  # Wh/km at very low speed
    aero_coef = 0.008  # Quadratic coefficient
    
    wh_per_km = base_consumption + aero_coef * (speeds ** 2) + np.random.normal(0, 5, len(speeds))
    wh_per_km = np.maximum(wh_per_km, 50)  # Floor
    
    speed_efficiency = pd.DataFrame({
        'speed_bin': [f"{s}-{s+5}" for s in speeds[:-1]] + ["140+"],
        'avg_speed_kph': speeds,
        'avg_wh_per_km': wh_per_km,
        'std_wh_per_km': np.random.uniform(5, 20, len(speeds)),
        'sample_count': np.random.randint(100, 5000, len(speeds))
    })
    
    # Autopilot comparison data
    ap_comparison = pd.DataFrame({
        'driving_mode': ['Manual', 'ACC_Only', 'Autopilot'],
        'avg_wh_per_km': [158.5, 148.2, 142.8],
        'avg_speed_kph': [78.5, 82.3, 80.1],
        'avg_abs_jerk': [0.85, 0.52, 0.35],
        'speed_variability': [12.5, 8.2, 5.8],
        'sample_count': [45000, 28000, 52000]
    })
    
    # Speed + Mode efficiency
    modes = ['Manual', 'Autopilot']
    speed_bins = ['20-40', '40-60', '60-80', '80-100', '100-120']
    
    speed_mode_data = []
    for speed in speed_bins:
        base = 100 + int(speed.split('-')[0]) * 0.8
        for mode in modes:
            modifier = 0 if mode == 'Manual' else -12
            speed_mode_data.append({
                'speed_bin': speed,
                'driving_mode': mode,
                'avg_wh_per_km': base + modifier + np.random.normal(0, 3),
                'avg_abs_jerk': 0.7 if mode == 'Manual' else 0.3,
                'sample_count': np.random.randint(5000, 15000)
            })
    speed_mode_efficiency = pd.DataFrame(speed_mode_data)
    
    # Optimal speed calculation
    time_cost = 60 / speeds  # minutes per km
    energy_norm = wh_per_km / wh_per_km.max()
    time_norm = time_cost / time_cost.max()
    combined_cost = 0.5 * energy_norm + 0.5 * time_norm
    
    optimal_speed = pd.DataFrame({
        'speed_kph': speeds,
        'wh_per_km': wh_per_km,
        'min_per_km': time_cost,
        'energy_cost': energy_norm,
        'time_cost': time_norm,
        'combined_cost': combined_cost,
        'sample_count': np.random.randint(100, 5000, len(speeds))
    })
    
    # Traffic impact
    traffic_impact = pd.DataFrame({
        'traffic_density': ['No Traffic', 'Light', 'Moderate', 'Heavy'],
        'avg_wh_per_km': [138.5, 145.2, 162.8, 185.4],
        'avg_speed_kph': [95.2, 85.6, 68.3, 42.5],
        'sample_count': [12000, 35000, 28000, 15000]
    })
    
    # Time series (SOC over distance)
    distance = np.cumsum(np.random.uniform(0.5, 2, 100))
    soc = 95 - distance * 0.18 + np.random.normal(0, 1, 100)
    soc = np.maximum(soc, 5)
    
    time_series = pd.DataFrame({
        'minute_bucket': range(100),
        'distance_km': distance,
        'avg_soc': soc,
        'avg_wh_per_km': 145 + np.random.normal(0, 15, 100)
    })
    
    return {
        'speed_efficiency': speed_efficiency,
        'ap_comparison': ap_comparison,
        'speed_mode_efficiency': speed_mode_efficiency,
        'optimal_speed': optimal_speed,
        'traffic_impact': traffic_impact,
        'time_series': time_series
    }


# ============================================================================
# VISUALIZATION 1: ENERGY VS SPEED CURVE
# ============================================================================

def plot_energy_vs_speed(data, colors, save_path=None):
    """
    Create energy efficiency vs speed visualization with optimal zone.
    This is the key chart showing Wh/km across different speeds.
    """
    fig, ax = plt.subplots(figsize=(12, 7))
    
    df = data['speed_efficiency'].copy()
    
    # Sort by speed
    df['speed_num'] = df['avg_speed_kph']
    df = df.sort_values('speed_num')
    
    speeds = df['avg_speed_kph'].values
    wh_per_km = df['avg_wh_per_km'].values
    
    # Find optimal speed (minimum wh_per_km in reasonable range)
    mask = (speeds >= 40) & (speeds <= 100)
    optimal_idx = np.argmin(wh_per_km[mask]) + np.where(mask)[0][0]
    optimal_speed = speeds[optimal_idx]
    optimal_wh = wh_per_km[optimal_idx]
    
    # Plot main curve with gradient fill
    ax.fill_between(speeds, wh_per_km, alpha=0.3, color=colors['accent_blue'])
    ax.plot(speeds, wh_per_km, color=colors['accent_blue'], linewidth=3, 
            marker='o', markersize=6, label='Energy Consumption')
    
    # Highlight optimal zone (±15 km/h from optimal)
    ax.axvspan(optimal_speed - 15, optimal_speed + 15, 
               alpha=0.2, color=colors['accent_green'],
               label=f'Optimal Zone ({int(optimal_speed-15)}-{int(optimal_speed+15)} km/h)')
    
    # Mark optimal point
    ax.scatter([optimal_speed], [optimal_wh], s=200, c=colors['accent_green'], 
               zorder=5, marker='*', label=f'Optimal: {int(optimal_speed)} km/h')
    
    # Add annotation
    ax.annotate(f'Optimal: {int(optimal_speed)} km/h\n{optimal_wh:.0f} Wh/km',
                xy=(optimal_speed, optimal_wh),
                xytext=(optimal_speed + 20, optimal_wh - 30),
                fontsize=11, fontweight='bold',
                color=colors['accent_green'],
                arrowprops=dict(arrowstyle='->', color=colors['accent_green'], lw=2))
    
    # Add physics explanation zones
    ax.text(25, wh_per_km[2] + 15, 'Rolling\nResistance\nDominates', 
            ha='center', fontsize=9, color=colors['text_secondary'])
    ax.text(120, wh_per_km[-3] - 20, 'Aerodynamic\nDrag\nDominates', 
            ha='center', fontsize=9, color=colors['text_secondary'])
    
    # Styling
    ax.set_xlabel('Speed (km/h)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Energy Consumption (Wh/km)', fontsize=12, fontweight='bold')
    ax.set_title('⚡ Energy Efficiency vs Speed - Tesla Model 3', 
                 fontsize=16, fontweight='bold', pad=20)
    
    ax.set_xlim(0, 150)
    ax.set_ylim(50, max(wh_per_km) * 1.1)
    ax.grid(True, alpha=0.3)
    ax.legend(loc='upper left', fontsize=10)
    
    # Add insight box
    insight_text = (f"Key Insight: The optimal speed of {int(optimal_speed)} km/h\n"
                   f"balances rolling resistance and aerodynamic drag,\n"
                   f"achieving {optimal_wh:.0f} Wh/km efficiency.")
    
    props = dict(boxstyle='round,pad=0.5', facecolor=colors['card'], 
                 edgecolor=colors['accent_green'], alpha=0.9)
    ax.text(0.98, 0.98, insight_text, transform=ax.transAxes, fontsize=10,
            verticalalignment='top', horizontalalignment='right', bbox=props,
            color=colors['text'])
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path)
        print(f"✓ Saved: {save_path}")
    
    return fig


# ============================================================================
# VISUALIZATION 2: AUTOPILOT VS MANUAL COMPARISON
# ============================================================================

def plot_autopilot_comparison(data, colors, save_path=None):
    """
    Create comparison visualization between Autopilot and Manual driving.
    Shows multiple metrics in a grouped bar chart format.
    """
    fig, axes = plt.subplots(1, 4, figsize=(16, 5))
    
    df = data['ap_comparison'].copy()
    modes = df['driving_mode'].values
    x = np.arange(len(modes))
    
    # Color mapping
    mode_colors = {
        'Manual': colors['accent_orange'],
        'ACC_Only': colors['accent_purple'],
        'Autopilot': colors['accent_blue']
    }
    bar_colors = [mode_colors.get(m, colors['accent_blue']) for m in modes]
    
    # Metric 1: Energy Consumption
    ax1 = axes[0]
    bars1 = ax1.bar(x, df['avg_wh_per_km'], color=bar_colors, edgecolor='white', linewidth=1.5)
    ax1.set_ylabel('Wh/km')
    ax1.set_title('Energy Consumption\n(Lower is Better)', fontweight='bold')
    ax1.set_xticks(x)
    ax1.set_xticklabels(modes, rotation=15)
    
    # Add value labels
    for bar, val in zip(bars1, df['avg_wh_per_km']):
        ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 2,
                f'{val:.1f}', ha='center', fontsize=10, fontweight='bold')
    
    # Calculate improvement
    manual_wh = df[df['driving_mode'] == 'Manual']['avg_wh_per_km'].values[0]
    ap_wh = df[df['driving_mode'] == 'Autopilot']['avg_wh_per_km'].values[0]
    improvement = ((manual_wh - ap_wh) / manual_wh) * 100
    ax1.text(0.5, 0.02, f'AP saves {improvement:.1f}%', transform=ax1.transAxes,
             ha='center', fontsize=9, color=colors['accent_green'], fontweight='bold')
    
    # Metric 2: Average Speed
    ax2 = axes[1]
    bars2 = ax2.bar(x, df['avg_speed_kph'], color=bar_colors, edgecolor='white', linewidth=1.5)
    ax2.set_ylabel('km/h')
    ax2.set_title('Average Speed', fontweight='bold')
    ax2.set_xticks(x)
    ax2.set_xticklabels(modes, rotation=15)
    
    for bar, val in zip(bars2, df['avg_speed_kph']):
        ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                f'{val:.1f}', ha='center', fontsize=10, fontweight='bold')
    
    # Metric 3: Jerk (Smoothness)
    ax3 = axes[2]
    bars3 = ax3.bar(x, df['avg_abs_jerk'], color=bar_colors, edgecolor='white', linewidth=1.5)
    ax3.set_ylabel('m/s³')
    ax3.set_title('Driving Smoothness (Jerk)\n(Lower is Smoother)', fontweight='bold')
    ax3.set_xticks(x)
    ax3.set_xticklabels(modes, rotation=15)
    
    for bar, val in zip(bars3, df['avg_abs_jerk']):
        ax3.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.02,
                f'{val:.2f}', ha='center', fontsize=10, fontweight='bold')
    
    # Jerk improvement
    manual_jerk = df[df['driving_mode'] == 'Manual']['avg_abs_jerk'].values[0]
    ap_jerk = df[df['driving_mode'] == 'Autopilot']['avg_abs_jerk'].values[0]
    jerk_improvement = ((manual_jerk - ap_jerk) / manual_jerk) * 100
    ax3.text(0.5, 0.02, f'AP is {jerk_improvement:.0f}% smoother', transform=ax3.transAxes,
             ha='center', fontsize=9, color=colors['accent_green'], fontweight='bold')
    
    # Metric 4: Speed Variability
    ax4 = axes[3]
    bars4 = ax4.bar(x, df['speed_variability'], color=bar_colors, edgecolor='white', linewidth=1.5)
    ax4.set_ylabel('Std Dev (km/h)')
    ax4.set_title('Speed Consistency\n(Lower is More Consistent)', fontweight='bold')
    ax4.set_xticks(x)
    ax4.set_xticklabels(modes, rotation=15)
    
    for bar, val in zip(bars4, df['speed_variability']):
        ax4.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                f'{val:.1f}', ha='center', fontsize=10, fontweight='bold')
    
    # Overall title
    fig.suptitle('🤖 Autopilot vs Manual Driving Performance Comparison',
                 fontsize=16, fontweight='bold', y=1.02)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path)
        print(f"✓ Saved: {save_path}")
    
    return fig


# ============================================================================
# VISUALIZATION 3: COMBINED COST OPTIMIZATION
# ============================================================================

def plot_combined_cost(data, colors, save_path=None):
    """
    Create the combined cost optimization chart showing the tradeoff
    between energy consumption and travel time.
    """
    fig, ax = plt.subplots(figsize=(12, 7))
    
    df = data['optimal_speed'].copy()
    df = df.sort_values('speed_kph')
    
    speeds = df['speed_kph'].values
    energy_cost = df['energy_cost'].values
    time_cost = df['time_cost'].values
    combined_cost = df['combined_cost'].values
    
    # Find optimal point
    optimal_idx = np.argmin(combined_cost)
    optimal_speed = speeds[optimal_idx]
    optimal_cost = combined_cost[optimal_idx]
    
    # Plot all three curves
    ax.plot(speeds, energy_cost, color=colors['accent_green'], linewidth=2.5,
            linestyle='--', label='Energy Cost (normalized)', marker='s', markersize=4)
    ax.plot(speeds, time_cost, color=colors['accent_blue'], linewidth=2.5,
            linestyle='--', label='Time Cost (normalized)', marker='^', markersize=4)
    ax.plot(speeds, combined_cost, color=colors['accent_red'], linewidth=3.5,
            label='Combined Cost (α=0.5)', marker='o', markersize=5)
    
    # Fill under combined cost curve
    ax.fill_between(speeds, combined_cost, alpha=0.2, color=colors['accent_red'])
    
    # Highlight optimal zone
    ax.axvspan(optimal_speed - 15, optimal_speed + 15, 
               alpha=0.15, color=colors['accent_green'])
    
    # Mark optimal point
    ax.scatter([optimal_speed], [optimal_cost], s=300, c=colors['accent_green'],
               zorder=5, marker='*', edgecolors='white', linewidths=2)
    ax.axvline(x=optimal_speed, color=colors['accent_green'], 
               linestyle=':', linewidth=2, alpha=0.7)
    
    # Annotation
    ax.annotate(f'OPTIMAL\n{int(optimal_speed)} km/h',
                xy=(optimal_speed, optimal_cost),
                xytext=(optimal_speed + 25, optimal_cost + 0.15),
                fontsize=12, fontweight='bold',
                color=colors['accent_green'],
                arrowprops=dict(arrowstyle='->', color=colors['accent_green'], lw=2))
    
    # Add cost function formula
    formula = r'$C_{combined} = \alpha \cdot \frac{Wh/km}{max(Wh/km)} + (1-\alpha) \cdot \frac{1/speed}{max(1/speed)}$'
    ax.text(0.02, 0.98, f'Cost Function (α=0.5):\n{formula}', 
            transform=ax.transAxes, fontsize=10,
            verticalalignment='top', fontfamily='monospace',
            bbox=dict(boxstyle='round', facecolor=colors['card'], alpha=0.8))
    
    # Styling
    ax.set_xlabel('Speed (km/h)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Normalized Cost (0-1)', fontsize=12, fontweight='bold')
    ax.set_title('⚡ Energy vs Time: Combined Cost Optimization', 
                 fontsize=16, fontweight='bold', pad=20)
    
    ax.set_xlim(0, 150)
    ax.set_ylim(0, 1.1)
    ax.grid(True, alpha=0.3)
    ax.legend(loc='upper right', fontsize=10)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path)
        print(f"✓ Saved: {save_path}")
    
    return fig


# ============================================================================
# VISUALIZATION 4: SOC PREDICTION / BATTERY ANALYSIS
# ============================================================================

def plot_soc_analysis(data, colors, save_path=None):
    """
    Create SOC (State of Charge) analysis visualization.
    Shows battery discharge pattern over distance.
    """
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    df = data['time_series'].copy()
    
    # Left: SOC vs Distance
    ax1 = axes[0]
    
    distance = df['distance_km'].values
    soc = df['avg_soc'].values
    
    # Actual SOC
    ax1.plot(distance, soc, color=colors['accent_green'], linewidth=2.5,
             label='Actual SOC', alpha=0.9)
    ax1.fill_between(distance, soc, alpha=0.2, color=colors['accent_green'])
    
    # Linear prediction
    slope, intercept, r_value, p_value, std_err = stats.linregress(distance, soc)
    predicted_soc = intercept + slope * distance
    ax1.plot(distance, predicted_soc, color=colors['text_secondary'], linewidth=2,
             linestyle='--', label=f'Linear Fit (R²={r_value**2:.3f})')
    
    # Extrapolate to 0%
    if slope < 0:
        range_estimate = -intercept / slope
        ax1.axvline(x=range_estimate, color=colors['accent_red'], 
                   linestyle=':', linewidth=2, alpha=0.7)
        ax1.text(range_estimate, 50, f'Est. Range:\n{range_estimate:.0f} km',
                ha='center', fontsize=10, color=colors['accent_red'])
    
    ax1.set_xlabel('Distance (km)', fontsize=12)
    ax1.set_ylabel('State of Charge (%)', fontsize=12)
    ax1.set_title('🔋 Battery Discharge vs Distance', fontsize=14, fontweight='bold')
    ax1.set_ylim(0, 100)
    ax1.grid(True, alpha=0.3)
    ax1.legend(loc='upper right')
    
    # Add consumption rate annotation
    consumption_rate = abs(slope * 100)  # % per 100 km
    ax1.text(0.02, 0.02, f'Consumption Rate: {consumption_rate:.1f}% per 100 km',
            transform=ax1.transAxes, fontsize=10, 
            bbox=dict(boxstyle='round', facecolor=colors['card'], alpha=0.8))
    
    # Right: Energy Consumption Distribution
    ax2 = axes[1]
    
    wh_per_km = df['avg_wh_per_km'].values
    wh_per_km = wh_per_km[~np.isnan(wh_per_km)]
    
    # Histogram with KDE
    sns.histplot(wh_per_km, kde=True, color=colors['accent_blue'], 
                 alpha=0.6, ax=ax2, edgecolor='white', linewidth=1)
    
    # Add mean and median lines
    mean_wh = np.mean(wh_per_km)
    median_wh = np.median(wh_per_km)
    
    ax2.axvline(x=mean_wh, color=colors['accent_red'], linewidth=2, 
                linestyle='--', label=f'Mean: {mean_wh:.1f} Wh/km')
    ax2.axvline(x=median_wh, color=colors['accent_green'], linewidth=2,
                linestyle=':', label=f'Median: {median_wh:.1f} Wh/km')
    
    ax2.set_xlabel('Energy Consumption (Wh/km)', fontsize=12)
    ax2.set_ylabel('Frequency', fontsize=12)
    ax2.set_title('📊 Energy Consumption Distribution', fontsize=14, fontweight='bold')
    ax2.legend(loc='upper right')
    ax2.grid(True, alpha=0.3, axis='y')
    
    fig.suptitle('Battery Management System (BMS) Analysis',
                 fontsize=16, fontweight='bold', y=1.02)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path)
        print(f"✓ Saved: {save_path}")
    
    return fig


# ============================================================================
# VISUALIZATION 5: TRAFFIC DENSITY IMPACT
# ============================================================================

def plot_traffic_impact(data, colors, save_path=None):
    """
    Create visualization showing impact of traffic density on efficiency.
    """
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    
    df = data['traffic_impact'].copy()
    
    # Define order
    order = ['No Traffic', 'Light', 'Moderate', 'Heavy']
    df['order'] = df['traffic_density'].map({v: i for i, v in enumerate(order)})
    df = df.sort_values('order')
    
    densities = df['traffic_density'].values
    x = np.arange(len(densities))
    
    # Color gradient based on severity
    gradient_colors = [colors['accent_green'], colors['accent_blue'], 
                      colors['accent_orange'], colors['accent_red']]
    
    # Left: Energy Consumption
    ax1 = axes[0]
    bars1 = ax1.bar(x, df['avg_wh_per_km'], color=gradient_colors, 
                    edgecolor='white', linewidth=2)
    
    for bar, val in zip(bars1, df['avg_wh_per_km']):
        ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 2,
                f'{val:.0f}', ha='center', fontsize=11, fontweight='bold')
    
    ax1.set_ylabel('Energy Consumption (Wh/km)', fontsize=12)
    ax1.set_title('Energy vs Traffic Density', fontsize=14, fontweight='bold')
    ax1.set_xticks(x)
    ax1.set_xticklabels(densities)
    ax1.grid(True, alpha=0.3, axis='y')
    
    # Add percentage increase annotation
    baseline = df['avg_wh_per_km'].values[0]
    heavy = df['avg_wh_per_km'].values[-1]
    increase = ((heavy - baseline) / baseline) * 100
    ax1.text(0.5, 0.02, f'Heavy traffic: +{increase:.0f}% energy consumption',
            transform=ax1.transAxes, ha='center', fontsize=10,
            color=colors['accent_red'], fontweight='bold')
    
    # Right: Speed Impact
    ax2 = axes[1]
    bars2 = ax2.bar(x, df['avg_speed_kph'], color=gradient_colors,
                    edgecolor='white', linewidth=2)
    
    for bar, val in zip(bars2, df['avg_speed_kph']):
        ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                f'{val:.0f}', ha='center', fontsize=11, fontweight='bold')
    
    ax2.set_ylabel('Average Speed (km/h)', fontsize=12)
    ax2.set_title('Speed vs Traffic Density', fontsize=14, fontweight='bold')
    ax2.set_xticks(x)
    ax2.set_xticklabels(densities)
    ax2.grid(True, alpha=0.3, axis='y')
    
    # Speed decrease annotation
    baseline_speed = df['avg_speed_kph'].values[0]
    heavy_speed = df['avg_speed_kph'].values[-1]
    decrease = ((baseline_speed - heavy_speed) / baseline_speed) * 100
    ax2.text(0.5, 0.02, f'Heavy traffic: -{decrease:.0f}% speed',
            transform=ax2.transAxes, ha='center', fontsize=10,
            color=colors['accent_red'], fontweight='bold')
    
    fig.suptitle('🚦 Traffic Density Impact Analysis (LIDAR Vehicle Count)',
                 fontsize=16, fontweight='bold', y=1.02)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path)
        print(f"✓ Saved: {save_path}")
    
    return fig


# ============================================================================
# VISUALIZATION 6: COMPREHENSIVE DASHBOARD
# ============================================================================

def create_dashboard(data, colors, save_path=None):
    """
    Create a comprehensive multi-panel dashboard combining all key metrics.
    """
    fig = plt.figure(figsize=(20, 12))
    gs = gridspec.GridSpec(2, 3, figure=fig, hspace=0.3, wspace=0.25)
    
    # Panel 1: Energy vs Speed (large)
    ax1 = fig.add_subplot(gs[0, 0:2])
    df = data['optimal_speed']
    speeds = df['speed_kph'].values
    combined = df['combined_cost'].values
    wh = df['wh_per_km'].values
    
    optimal_idx = np.argmin(combined)
    
    ax1_twin = ax1.twinx()
    
    ax1.plot(speeds, combined, color=colors['accent_red'], linewidth=3, label='Combined Cost')
    ax1.fill_between(speeds, combined, alpha=0.2, color=colors['accent_red'])
    ax1_twin.plot(speeds, wh, color=colors['accent_blue'], linewidth=2, 
                  linestyle='--', label='Wh/km')
    
    ax1.axvline(x=speeds[optimal_idx], color=colors['accent_green'], 
                linewidth=2, linestyle=':')
    ax1.scatter([speeds[optimal_idx]], [combined[optimal_idx]], 
                s=200, c=colors['accent_green'], marker='*', zorder=5)
    
    ax1.set_xlabel('Speed (km/h)')
    ax1.set_ylabel('Combined Cost', color=colors['accent_red'])
    ax1_twin.set_ylabel('Wh/km', color=colors['accent_blue'])
    ax1.set_title(f'⚡ Optimal Speed Analysis (Optimal: {speeds[optimal_idx]:.0f} km/h)',
                  fontweight='bold', fontsize=12)
    ax1.grid(True, alpha=0.3)
    
    # Panel 2: AP vs Manual (right side)
    ax2 = fig.add_subplot(gs[0, 2])
    df = data['ap_comparison']
    modes = df['driving_mode'].values
    wh_values = df['avg_wh_per_km'].values
    
    colors_bars = [colors['accent_orange'], colors['accent_purple'], colors['accent_blue']]
    bars = ax2.barh(modes, wh_values, color=colors_bars, edgecolor='white', height=0.6)
    
    for bar, val in zip(bars, wh_values):
        ax2.text(val + 2, bar.get_y() + bar.get_height()/2,
                f'{val:.1f}', va='center', fontweight='bold')
    
    ax2.set_xlabel('Wh/km')
    ax2.set_title('🤖 AP vs Manual Energy', fontweight='bold', fontsize=12)
    ax2.grid(True, alpha=0.3, axis='x')
    
    # Panel 3: Traffic Impact
    ax3 = fig.add_subplot(gs[1, 0])
    df = data['traffic_impact']
    df = df.sort_values('avg_wh_per_km')
    
    gradient = [colors['accent_green'], colors['accent_blue'], 
                colors['accent_orange'], colors['accent_red']]
    ax3.bar(df['traffic_density'], df['avg_wh_per_km'], color=gradient, edgecolor='white')
    ax3.set_ylabel('Wh/km')
    ax3.set_title('🚦 Traffic Impact', fontweight='bold', fontsize=12)
    ax3.tick_params(axis='x', rotation=15)
    ax3.grid(True, alpha=0.3, axis='y')
    
    # Panel 4: Jerk Comparison
    ax4 = fig.add_subplot(gs[1, 1])
    df = data['ap_comparison']
    
    colors_jerk = [colors['accent_orange'], colors['accent_purple'], colors['accent_blue']]
    ax4.bar(df['driving_mode'], df['avg_abs_jerk'], color=colors_jerk, edgecolor='white')
    ax4.set_ylabel('Jerk (m/s³)')
    ax4.set_title('〰️ Driving Smoothness', fontweight='bold', fontsize=12)
    ax4.tick_params(axis='x', rotation=15)
    ax4.grid(True, alpha=0.3, axis='y')
    
    # Panel 5: SOC Trend
    ax5 = fig.add_subplot(gs[1, 2])
    df = data['time_series']
    ax5.plot(df['distance_km'], df['avg_soc'], color=colors['accent_green'], linewidth=2)
    ax5.fill_between(df['distance_km'], df['avg_soc'], alpha=0.3, color=colors['accent_green'])
    ax5.set_xlabel('Distance (km)')
    ax5.set_ylabel('SOC %')
    ax5.set_title('🔋 Battery Discharge', fontweight='bold', fontsize=12)
    ax5.set_ylim(0, 100)
    ax5.grid(True, alpha=0.3)
    
    # Main title
    fig.suptitle('Tesla Model 3 Energy Analytics Dashboard',
                 fontsize=20, fontweight='bold', y=0.98)
    
    if save_path:
        plt.savefig(save_path)
        print(f"✓ Saved: {save_path}")
    
    return fig


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """
    Generate all visualizations.
    """
    print("=" * 70)
    print("TESLA TELEMETRY VISUALIZATION")
    print("=" * 70)
    
    # Set style
    colors = set_tesla_style()
    
    # Try to load real data, fall back to sample
    # Hybrid: use real analytics where available, sample for missing ones
    real_data = load_analytics_data("./output/csv")
    sample_data = generate_sample_data()

    # Override sample data with real tables you actually have
    sample_data.update(real_data)
    data = sample_data

    print("\n✓ Using real analytics where available (CSV),")
    print("  and sample data for missing tables like traffic_impact/time_series")

    
    # Create output directory
    import os
    os.makedirs("./visualizations", exist_ok=True)
    
    # Generate all visualizations
    print("\n" + "-" * 50)
    print("Generating Visualizations...")
    print("-" * 50)
    
    # 1. Energy vs Speed
    fig1 = plot_energy_vs_speed(data, colors, "./visualizations/01_energy_vs_speed.png")
    
    # 2. Autopilot Comparison
    fig2 = plot_autopilot_comparison(data, colors, "./visualizations/02_autopilot_comparison.png")
    
    # 3. Combined Cost Optimization
    fig3 = plot_combined_cost(data, colors, "./visualizations/03_combined_cost.png")
    
    # 4. SOC Analysis
    fig4 = plot_soc_analysis(data, colors, "./visualizations/04_soc_analysis.png")
    
    # 5. Traffic Impact
    fig5 = plot_traffic_impact(data, colors, "./visualizations/05_traffic_impact.png")
    
    # 6. Comprehensive Dashboard
    fig6 = create_dashboard(data, colors, "./visualizations/06_dashboard.png")
    
    print("\n" + "=" * 70)
    print("ALL VISUALIZATIONS COMPLETE")
    print("Check ./visualizations/ folder")
    print("=" * 70)
    
    # Show plots if running interactively
    plt.show()
    
    return data


if __name__ == "__main__":
    data = main()
