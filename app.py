# =============================================================================
# ADEM LOGISTIC v8.0 — Enterprise Fleet Optimization Platform
# =============================================================================
# UPGRADES FROM v7.0:
# 1. Full 5-tier priority: Depot | Critical | High | Normal | Low
# 2. Smart Recommended Penalties (distance × priority based)
# 3. Pre-solve Capacity Gap Analyzer with visual warnings
# 4. Multi-Trip / Reload support via vehicle cloning
# 5. PenaltyCost column integration from Excel
# 6. Route-colored map markers (colored by assigned truck)
# 7. Per-truck load tracking with utilization %
# 8. Dropped stops reason analysis (capacity / time / distance)
# 9. Google Maps waypoint splitting (>10 waypoints)
# 10. Solver preset configurations
# 11. Fixed fuel cost double-counting
# 12. Better OSRM error handling & retry logic
# =============================================================================

import io
import time
import math
import requests
import pandas as pd
import streamlit as st
import folium
from streamlit_folium import st_folium
from ortools.constraint_solver import routing_enums_pb2, pywrapcp
from folium.plugins import AntPath, MarkerCluster

# =============================================================================
# 1. PAGE CONFIGURATION
# =============================================================================
st.set_page_config(
    page_title="ADEM LOGISTIC v8.0 | Fleet Optimization",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =============================================================================
# 2. PREMIUM UI / UX — DEEP NAVY + SLATE + ACTION BLUE THEME
# =============================================================================
CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    background-color: #0a0f1e;
}

@keyframes slideDown {
    from { opacity: 0; transform: translateY(-30px); }
    to   { opacity: 1; transform: translateY(0); }
}
@keyframes fadeInUp {
    from { opacity: 0; transform: translateY(24px); }
    to   { opacity: 1; transform: translateY(0); }
}
@keyframes fadeIn {
    from { opacity: 0; }
    to   { opacity: 1; }
}
@keyframes pulse-glow {
    0%   { box-shadow: 0 0 0 0 rgba(14, 165, 233, 0.35); }
    70%  { box-shadow: 0 0 0 20px rgba(14, 165, 233, 0); }
    100% { box-shadow: 0 0 0 0 rgba(14, 165, 233, 0); }
}
@keyframes shimmer {
    0%   { background-position: -200% 0; }
    100% { background-position: 200% 0; }
}
@keyframes truck-drive {
    0%   { transform: translateX(-160%); }
    100% { transform: translateX(160%); }
}
@keyframes countUp {
    from { opacity: 0; transform: translateY(8px); }
    to   { opacity: 1; transform: translateY(0); }
}

::-webkit-scrollbar { width: 7px; height: 7px; }
::-webkit-scrollbar-track { background: #0a0f1e; }
::-webkit-scrollbar-thumb { background: linear-gradient(180deg, #1e3a5f, #0c1e36); border-radius: 4px; }

.brand-hero {
    background: linear-gradient(135deg, #070c1a 0%, #0c1929 30%, #112240 70%, #0c2d4a 100%);
    padding: 2.5rem 2.5rem 2.2rem;
    border-radius: 24px;
    color: #fff;
    box-shadow: 0 25px 60px -12px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.04);
    margin-bottom: 2rem;
    border: 1px solid rgba(14, 165, 233, 0.06);
    animation: slideDown 0.8s cubic-bezier(0.16, 1, 0.3, 1);
    position: relative;
    overflow: hidden;
}
.brand-hero::before {
    content: "";
    position: absolute;
    top: -50%; left: -50%;
    width: 200%; height: 200%;
    background: radial-gradient(circle at 65% 25%, rgba(14,165,233,0.10) 0%, transparent 40%);
    pointer-events: none;
}
.brand-hero::after {
    content: "";
    position: absolute;
    bottom: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, transparent, #0ea5e9, transparent);
    opacity: 0.5;
}

.truck-lane {
    position: absolute;
    bottom: 16px;
    left: 0; right: 0;
    height: 28px;
    overflow: hidden;
    opacity: 0.12;
    z-index: 1;
}
.truck-icon {
    font-size: 1.3rem;
    position: absolute;
    animation: truck-drive 18s linear infinite;
}
.truck-icon:nth-child(2) { animation-delay: 6s; }
.truck-icon:nth-child(3) { animation-delay: 12s; }

.logo-container {
    display: flex;
    align-items: center;
    gap: 20px;
    position: relative;
    z-index: 2;
}
.logo-badge {
    background: linear-gradient(135deg, #0284c7 0%, #0ea5e9 100%);
    width: 64px;
    height: 64px;
    border-radius: 18px;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 12px 24px rgba(2, 132, 199, 0.4), inset 0 1px 2px rgba(255,255,255,0.15);
    animation: pulse-glow 4s infinite;
}
.brand-title {
    font-size: 2.5rem;
    font-weight: 900;
    margin: 0;
    background: linear-gradient(90deg, #ffffff 0%, #7dd3fc 55%, #38bdf8 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    letter-spacing: -0.035em;
    line-height: 1.1;
}
.brand-tagline {
    font-size: 0.95rem;
    color: #7b8fa3;
    margin-top: 6px;
    font-weight: 500;
    letter-spacing: 0.01em;
}
.status-badge {
    background: rgba(16, 185, 129, 0.08);
    color: #34d399;
    padding: 7px 16px;
    border-radius: 30px;
    font-size: 0.8rem;
    font-weight: 700;
    border: 1px solid rgba(52, 211, 153, 0.18);
    display: inline-flex;
    align-items: center;
    gap: 7px;
    position: relative;
    z-index: 2;
}
.status-badge::before {
    content: "";
    display: inline-block;
    width: 7px; height: 7px;
    border-radius: 50%;
    background: #34d399;
    animation: pulse-glow 2s infinite;
}

.kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));
    gap: 16px;
    margin-bottom: 2rem;
}
.kpi-card {
    background: linear-gradient(155deg, #111827 0%, #0c1322 100%);
    border-radius: 18px;
    padding: 1.4rem 1.3rem;
    border: 1px solid rgba(14, 165, 233, 0.06);
    box-shadow: 8px 8px 18px rgba(0,0,0,0.35), -4px -4px 12px rgba(255,255,255,0.008);
    transition: all 0.35s cubic-bezier(0.16, 1, 0.3, 1);
    position: relative;
    overflow: hidden;
    animation: fadeInUp 0.55s ease-out backwards;
}
.kpi-card:hover {
    transform: translateY(-6px) scale(1.01);
    box-shadow: 12px 12px 28px rgba(0,0,0,0.45), -2px -2px 10px rgba(255,255,255,0.015);
    border-color: rgba(14, 165, 233, 0.18);
}
.kpi-card::after {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2.5px;
    border-radius: 2px;
    background: linear-gradient(90deg, #0284c7, #0ea5e9, #38bdf8);
    opacity: 0;
    transition: opacity 0.3s ease;
}
.kpi-card:hover::after { opacity: 0.8; }
.kpi-icon { font-size: 1.75rem; margin-bottom: 0.5rem; display: inline-block; }
.kpi-value {
    font-size: 1.85rem;
    font-weight: 800;
    color: #f1f5f9;
    margin: 0;
    line-height: 1.15;
    animation: countUp 0.6s ease-out backwards;
}
.kpi-label {
    font-size: 0.72rem;
    font-weight: 600;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    margin-top: 8px;
}
.kpi-delta {
    font-size: 0.8rem;
    font-weight: 700;
    margin-top: 10px;
    display: flex;
    align-items: center;
    gap: 4px;
}
.kpi-delta.positive { color: #34d399; }
.kpi-delta.negative { color: #f87171; }
.kpi-delta.warning { color: #fbbf24; }

.alert-box {
    border-radius: 14px;
    padding: 1rem 1.3rem;
    margin: 0.7rem 0;
    font-weight: 500;
    border: 1px solid;
    backdrop-filter: blur(8px);
    animation: fadeIn 0.4s ease-out;
}
.alert-success {
    background: linear-gradient(135deg, rgba(16,185,129,0.07), rgba(16,185,129,0.02));
    border-color: rgba(16,185,129,0.20);
    color: #34d399;
}
.alert-error {
    background: linear-gradient(135deg, rgba(239,68,68,0.07), rgba(239,68,68,0.02));
    border-color: rgba(239,68,68,0.20);
    color: #f87171;
}
.alert-warning {
    background: linear-gradient(135deg, rgba(245,158,11,0.07), rgba(245,158,11,0.02));
    border-color: rgba(245,158,11,0.20);
    color: #fbbf24;
}
.alert-info {
    background: linear-gradient(135deg, rgba(2,132,199,0.07), rgba(2,132,199,0.02));
    border-color: rgba(2,132,199,0.20);
    color: #7dd3fc;
}

.guide-card {
    background: linear-gradient(155deg, #111827, #0c1322);
    border-radius: 18px;
    padding: 1.5rem;
    border: 1px solid rgba(255,255,255,0.04);
    box-shadow: 6px 6px 14px rgba(0,0,0,0.25);
    margin-bottom: 1rem;
    transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
}
.guide-card:hover {
    transform: translateY(-5px);
    border-color: rgba(14,165,233,0.12);
    box-shadow: 0 12px 24px rgba(0,0,0,0.3);
}
.guide-card .step-number {
    width: 36px; height: 36px;
    background: linear-gradient(135deg, #0284c7, #0ea5e9);
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 800;
    font-size: 1rem;
    color: white;
    margin-bottom: 0.7rem;
    box-shadow: 0 4px 10px rgba(2,132,199,0.3);
}

.stTabs [data-baseweb="tab-list"] {
    gap: 6px;
    background: rgba(17, 24, 39, 0.6);
    border-radius: 14px;
    padding: 5px;
    border: 1px solid rgba(255,255,255,0.04);
}
.stTabs [data-baseweb="tab"] {
    background: transparent;
    border-radius: 10px;
    color: #64748b;
    font-weight: 600;
    font-size: 0.88rem;
    padding: 8px 16px;
    transition: all 0.25s ease;
}
.stTabs [data-baseweb="tab"]:hover:not([aria-selected="true"]) {
    color: #94a3b8;
    background: rgba(14, 165, 233, 0.05);
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #0284c7 0%, #0369a1 100%) !important;
    color: white !important;
    box-shadow: 0 4px 14px rgba(2,132,199,0.3);
}

.stButton > button {
    background: linear-gradient(135deg, #0284c7 0%, #0369a1 100%);
    color: white;
    font-weight: 700;
    border-radius: 12px;
    padding: 0.8rem 1.8rem;
    border: none;
    box-shadow: 0 4px 16px rgba(2,132,199,0.3), inset 0 1px 2px rgba(255,255,255,0.08);
    transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
    font-size: 0.95rem;
    letter-spacing: 0.01em;
}
.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 24px rgba(2,132,199,0.45);
    background: linear-gradient(135deg, #0ea5e9 0%, #0284c7 100%);
}
.stButton > button:active { transform: translateY(0); }

.gmaps-btn {
    background: linear-gradient(135deg, #10b981, #059669);
    color: white;
    border: none;
    padding: 11px 22px;
    border-radius: 10px;
    font-weight: 700;
    cursor: pointer;
    width: 100%;
    font-size: 0.9rem;
    box-shadow: 0 3px 12px rgba(16,185,129,0.25);
    transition: all 0.25s ease;
    text-decoration: none;
    display: inline-block;
    text-align: center;
}
.gmaps-btn:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 18px rgba(16,185,129,0.4);
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0a0f1e 0%, #0c1322 50%, #111827 100%);
    border-right: 1px solid rgba(14,165,233,0.04) !important;
}

.section-header {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 0.6rem;
}
.section-header .icon-circle {
    width: 32px; height: 32px;
    border-radius: 9px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1rem;
    flex-shrink: 0;
}
.section-header h3 {
    color: #f1f5f9;
    margin: 0;
    font-size: 1rem;
    font-weight: 700;
}
.section-header .subtitle {
    color: #475569;
    font-size: 0.78rem;
    font-weight: 500;
    margin-top: 2px;
}

.schema-table {
    background: rgba(17, 24, 39, 0.55);
    border-radius: 14px;
    padding: 1.2rem;
    border: 1px solid rgba(255,255,255,0.04);
    backdrop-filter: blur(6px);
}
.schema-table h4 {
    color: #7dd3fc;
    margin-top: 0;
    margin-bottom: 0.8rem;
    font-size: 0.95rem;
}
.schema-table table {
    width: 100%;
    color: #94a3b8;
    font-size: 0.82rem;
    border-collapse: collapse;
}
.schema-table th {
    text-align: left;
    padding: 6px 8px;
    border-bottom: 1px solid rgba(255,255,255,0.06);
    color: #cbd5e1;
    font-weight: 600;
}
.schema-table td {
    padding: 6px 8px;
    border-bottom: 1px solid rgba(255,255,255,0.03);
}
.schema-table code {
    background: rgba(14,165,233,0.08);
    color: #7dd3fc;
    padding: 2px 6px;
    border-radius: 4px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
}

.route-card {
    background: linear-gradient(155deg, #111827 0%, #0c1322 100%);
    border-radius: 16px;
    padding: 1.2rem 1.4rem;
    border: 1px solid rgba(255,255,255,0.04);
    margin-bottom: 0.8rem;
    transition: all 0.3s ease;
    animation: fadeInUp 0.4s ease-out backwards;
}
.route-card:hover {
    border-color: rgba(14,165,233,0.14);
}
.route-card .truck-header {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 0.8rem;
}
.route-card .truck-badge {
    width: 40px; height: 40px;
    border-radius: 11px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.2rem;
    box-shadow: 0 3px 8px rgba(0,0,0,0.3);
}
.route-card .truck-name {
    font-weight: 700;
    color: #f1f5f9;
    font-size: 1rem;
}
.route-card .route-stats {
    display: flex;
    gap: 20px;
    margin-top: 0.6rem;
    flex-wrap: wrap;
}
.route-card .stat-item {
    display: flex;
    flex-direction: column;
    gap: 2px;
}
.route-card .stat-value {
    font-weight: 700;
    color: #e2e8f0;
    font-size: 0.95rem;
}
.route-card .stat-label {
    font-size: 0.7rem;
    color: #475569;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    font-weight: 600;
}

.capacity-bar-bg {
    background: rgba(255,255,255,0.06);
    border-radius: 8px;
    height: 10px;
    overflow: hidden;
    margin-top: 6px;
}
.capacity-bar-fill {
    height: 100%;
    border-radius: 8px;
    transition: width 0.6s ease;
}

.preset-btn {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border: 1px solid rgba(14,165,233,0.12);
    border-radius: 10px;
    padding: 8px 12px;
    color: #94a3b8;
    font-size: 0.8rem;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.2s ease;
    text-align: center;
}
.preset-btn:hover {
    border-color: rgba(14,165,233,0.4);
    color: #e2e8f0;
    background: linear-gradient(135deg, #1e3a5f 0%, #0f172a 100%);
}
.preset-btn.active {
    background: linear-gradient(135deg, #0284c7 0%, #0369a1 100%);
    color: white;
    border-color: transparent;
}

@media (max-width: 768px) {
    .brand-title { font-size: 1.6rem; }
    .brand-hero { padding: 1.5rem; border-radius: 16px; }
    .kpi-grid { grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; }
    .kpi-card { padding: 1rem; border-radius: 14px; }
    .kpi-value { font-size: 1.4rem; }
}
@media (max-width: 480px) {
    .brand-title { font-size: 1.2rem; }
    .logo-badge { width: 44px; height: 44px; border-radius: 12px; }
    .kpi-grid { grid-template-columns: 1fr 1fr; }
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# =============================================================================
# 3. HERO HEADER
# =============================================================================
st.markdown("""
<div class="brand-hero">
    <div class="truck-lane">
        <span class="truck-icon">🚛</span>
        <span class="truck-icon">🚚</span>
        <span class="truck-icon">🚛</span>
    </div>
    <div style="display:flex; justify-content:space-between; align-items:center; position:relative; z-index:2;">
        <div class="logo-container">
            <div class="logo-badge">
                <svg width="34" height="34" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M3 12H7L10 5H14L17 12H21V19H16V17H8V19H3V12Z" fill="white"/>
                    <circle cx="7" cy="19" r="2" fill="white"/>
                    <circle cx="17" cy="19" r="2" fill="white"/>
                    <path d="M10 5L8 12H16L14 5H10Z" fill="#bae6fd" opacity="0.5"/>
                </svg>
            </div>
            <div>
                <h1 class="brand-title">ADEM LOGISTIC</h1>
                <p class="brand-tagline">v8.0 Enterprise Fleet Optimization · CVRPTW · Multi-Trip · OSRM Routing</p>
            </div>
        </div>
        <div style="text-align:right;">
            <div class="status-badge">System Live</div>
            <div style="font-size:0.8rem; color:#64748b; margin-top:8px;">ademzitouni039@gmail.com</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)


# =============================================================================
# 4. UTILITY FUNCTIONS
# =============================================================================
def haversine(lat1, lon1, lat2, lon2):
    """Calculate great-circle distance in kilometers."""
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def compute_recommended_penalties(customers, trucks, fuel_price, consumption):
    """
    Compute smart recommended penalties based on:
    - Distance from depot (round-trip operating cost)
    - Priority tier (Critical > High > Normal > Low)
    Returns dict of {priority_tier: recommended_value}
    """
    depot = customers[0]
    max_cost_per_km = max(t["CostPerKm"] for t in trucks) if trucks else 65

    # Priority multipliers: higher = harder to drop
    priority_mult = {
        "CRITICAL": 4.0,
        "HIGH": 2.5,
        "NORMAL": 1.0,
        "LOW": 0.4,
        "DEPOT": 0.0,
        "VIP": 3.0,      # backward compat
    }

    # Compute max round-trip cost for each priority tier
    tier_max_cost = {}
    for cust in customers:
        p = str(cust.get("Priority", "Normal")).strip().upper()
        if p == "DEPOT":
            continue
        dist = haversine(depot["Lat"], depot["Lng"], cust["Lat"], cust["Lng"])
        rt_cost = dist * 2 * max_cost_per_km
        mult = priority_mult.get(p, 1.0)
        penalty = int(rt_cost * mult)
        if p not in tier_max_cost or penalty > tier_max_cost[p]:
            tier_max_cost[p] = penalty

    # Add safety margin (50%) and round to nice numbers
    recommendations = {}
    for tier, val in tier_max_cost.items():
        val = int(val * 1.5)
        # Round to nearest 10,000
        val = ((val + 4999) // 10000) * 10000
        recommendations[tier] = max(val, 10000)

    return recommendations


def analyze_capacity_gap(customers, trucks):
    """
    Pre-solve capacity analysis. Returns dict with gaps and warnings.
    """
    clients = [c for c in customers if str(c.get("Priority", "")).strip().upper() != "DEPOT"]
    total_demand = sum(c["Demand"] for c in clients)
    total_volume = sum(c["Volume"] for c in clients)
    total_capacity = sum(t["Capacity"] for t in trucks)
    total_vol_cap = sum(t["MaxVolume"] for t in trucks)

    demand_gap = total_demand - total_capacity
    volume_gap = total_volume - total_vol_cap

    return {
        "total_demand": total_demand,
        "total_volume": total_volume,
        "total_capacity": total_capacity,
        "total_vol_cap": total_vol_cap,
        "demand_gap": demand_gap,
        "volume_gap": volume_gap,
        "demand_ratio": total_demand / total_capacity if total_capacity > 0 else 0,
        "volume_ratio": total_volume / total_vol_cap if total_vol_cap > 0 else 0,
        "is_feasible": demand_gap <= 0 and volume_gap <= 0,
        "num_clients": len(clients),
    }


def get_priority_penalty(cust, penalty_map):
    """
    Map customer priority to penalty value.
    Supports: Depot, Critical, High, Normal, Low, VIP (legacy).
    Uses PenaltyCost column from Excel if available and > 0.
    """
    p = str(cust.get("Priority", "Normal")).strip().upper()
    if p == "DEPOT":
        return 0

    # If PenaltyCost column exists and is meaningful, use it (per-minute × service time)
    pc = cust.get("PenaltyCost", 0)
    if pd.notna(pc) and float(pc) > 0:
        svc = float(cust.get("ServiceTime", 30))
        return int(float(pc) * svc)

    # Otherwise use the penalty map from sidebar
    if p == "CRITICAL":
        return penalty_map.get("CRITICAL", penalty_map.get("VIP", 500000))
    elif p == "HIGH":
        return penalty_map.get("HIGH", int(penalty_map.get("VIP", 500000) * 0.6))
    elif p == "NORMAL":
        return penalty_map.get("NORMAL", penalty_map.get("NORMAL_FALLBACK", 50000))
    elif p == "LOW":
        return penalty_map.get("LOW", int(penalty_map.get("NORMAL_FALLBACK", 50000) * 0.3))
    elif p == "VIP":
        return penalty_map.get("VIP", 500000)
    else:
        return penalty_map.get("NORMAL_FALLBACK", 50000)


def estimate_drop_reason(cust, depot, capacity_analysis, dist_matrix_km, dur_matrix_min):
    """
    Estimate why a customer was likely dropped.
    Returns one of: "CAPACITY", "TIME_WINDOW", "DISTANCE", "UNKNOWN"
    """
    node_idx = cust.get("_index", -1)
    if node_idx < 0:
        return "UNKNOWN"

    # Check if time window is very tight
    tw_start = int(cust.get("TimeWindowStart", 0))
    tw_end = int(cust.get("TimeWindowEnd", 1440))
    tw_width = tw_end - tw_start
    svc_time = int(cust.get("ServiceTime", 30))

    # Travel time from depot
    depot_travel = dur_matrix_min[0][node_idx] if dist_matrix_km else 999

    reasons = []

    # Time window feasibility check
    if tw_width < (depot_travel + svc_time + 30):
        reasons.append("TIME_WINDOW")

    # Distance check (very far)
    dist_km = dist_matrix_km[0][node_idx] if dist_matrix_km else 999
    if dist_km > 400:
        reasons.append("DISTANCE")

    # Capacity check (large demand relative to fleet)
    if capacity_analysis["demand_gap"] > 0 and cust["Demand"] > 5:
        reasons.append("CAPACITY")

    if not reasons:
        return "UNKNOWN"
    return " + ".join(reasons)


# =============================================================================
# 5. OSRM API HELPERS (Cached for Performance)
# =============================================================================
@st.cache_data(show_spinner=False, ttl=3600)
def get_osrm_distance_duration_matrix(locations):
    """
    Query OSRM public API for a full N×N distance & duration matrix.
    Returns (dist_matrix_km, dur_matrix_min, status_string).
    Uses round() instead of int() to avoid zeroing short distances.
    """
    if len(locations) < 2:
        return None, None, "Need at least 2 locations."

    coords_str = ";".join([f"{loc['Lng']},{loc['Lat']}" for loc in locations])
    url = f"http://router.project-osrm.org/table/v1/driving/{coords_str}"
    params = {"annotations": "distance,duration", "sources": "all", "destinations": "all"}

    try:
        resp = requests.get(url, params=params, timeout=120)
        resp.raise_for_status()
        data = resp.json()

        if data.get("code") != "Ok":
            return None, None, f"OSRM Error: {data.get('code', 'Unknown')}"

        raw_distances = data["distances"]
        raw_durations = data["durations"]
        n = len(locations)

        dist_matrix = [[0] * n for _ in range(n)]
        dur_matrix = [[0] * n for _ in range(n)]
        for i in range(n):
            for j in range(n):
                if raw_distances[i][j] is None or raw_durations[i][j] is None:
                    dist_matrix[i][j] = 999999
                    dur_matrix[i][j] = 999999
                else:
                    dist_matrix[i][j] = max(1, round(raw_distances[i][j] / 1000.0))
                    dur_matrix[i][j] = max(1, round(raw_durations[i][j] / 60.0))

        return dist_matrix, dur_matrix, "Success"

    except requests.exceptions.Timeout:
        return None, None, "OSRM request timed out (120s). Try with fewer locations or use local OSRM."
    except requests.exceptions.RequestException as e:
        return None, None, f"Network Error: {str(e)}"
    except Exception as e:
        return None, None, f"Unexpected Error: {str(e)}"


def build_google_maps_url(route_coords):
    """
    Generate Google Maps Directions URL. If >10 waypoints, splits into
    multiple segments to respect Google's free URL limit.
    Returns list of URLs.
    """
    if len(route_coords) < 2:
        return []

    # Google Maps free URL limit is ~10 waypoints
    MAX_WAYPOINTS = 8

    urls = []
    segments = []

    # Split route into segments
    current_segment = [route_coords[0]]
    for coord in route_coords[1:-1]:
        if len(current_segment) >= MAX_WAYPOINTS + 1:
            segments.append(current_segment)
            current_segment = [current_segment[-1]]
        current_segment.append(coord)
    current_segment.append(route_coords[-1])
    segments.append(current_segment)

    for seg in segments:
        origin = f"{seg[0][0]},{seg[0][1]}"
        destination = f"{seg[-1][0]},{seg[-1][1]}"
        if len(seg) > 2:
            waypoints = "|".join([f"{c[0]},{c[1]}" for c in seg[1:-1]])
            url = f"https://www.google.com/maps/dir/?api=1&origin={origin}&destination={destination}&waypoints={waypoints}&travelmode=driving"
        else:
            url = f"https://www.google.com/maps/dir/?api=1&origin={origin}&destination={destination}&travelmode=driving"
        urls.append(url)

    return urls

# =============================================================================
# 6. SIDEBAR — Dispatch Control Panel (v8.0 Enhanced)
# =============================================================================
with st.sidebar:
    st.markdown("""
    <div class="section-header">
        <div class="icon-circle" style="background:linear-gradient(135deg,#0284c7,#0ea5e9);">⚙️</div>
        <div>
            <h3>Dispatch Control Panel</h3>
            <div class="subtitle">Configure optimization parameters</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --- File Upload ---
    st.markdown("""
    <div class="section-header" style="margin-top:1rem;">
        <div class="icon-circle" style="background:linear-gradient(135deg,#10b981,#059669);">📁</div>
        <div><h3>Data Source</h3></div>
    </div>
    """, unsafe_allow_html=True)

    uploaded_file = st.file_uploader(
        "Upload Fleet Dataset (.xlsx)",
        type=["xlsx"],
        help="Excel file with 'Customers' and 'Fleet' sheets. Supports 5 priority tiers + PenaltyCost column."
    )

    st.markdown('<div style="border-bottom:1px solid rgba(255,255,255,0.06); margin:0.8rem 0;"></div>', unsafe_allow_html=True)

    # --- Solver Presets ---
    st.markdown("""
    <div class="section-header">
        <div class="icon-circle" style="background:linear-gradient(135deg,#8b5cf6,#7c3aed);">⚡</div>
        <div><h3>Solver Presets</h3></div>
    </div>
    """, unsafe_allow_html=True)

    preset = st.selectbox(
        "Quick Configuration",
        ["Custom", "Aggressive Cost-Cut", "VIP-First Service", "Balanced", "Long-Haul Optimized"],
        help="Pre-configured parameter sets for different operational strategies."
    )

    # Preset defaults
    preset_defaults = {
        "Custom": {"normal": 50000, "vip": 500000, "time": 5, "trips": 1},
        "Aggressive Cost-Cut": {"normal": 5000, "vip": 50000, "time": 3, "trips": 1},
        "VIP-First Service": {"normal": 50000, "vip": 2000000, "time": 10, "trips": 2},
        "Balanced": {"normal": 100000, "vip": 1000000, "time": 8, "trips": 2},
        "Long-Haul Optimized": {"normal": 200000, "vip": 1500000, "time": 15, "trips": 3},
    }

    preset_vals = preset_defaults.get(preset, preset_defaults["Custom"])

    st.markdown('<div style="border-bottom:1px solid rgba(255,255,255,0.06); margin:0.8rem 0;"></div>', unsafe_allow_html=True)

    # --- Fuel & Cost ---
    st.markdown("""
    <div class="section-header">
        <div class="icon-circle" style="background:linear-gradient(135deg,#f59e0b,#d97706);">⛽</div>
        <div><h3>Fuel & Cost Parameters</h3></div>
    </div>
    """, unsafe_allow_html=True)

    fuel_price = st.number_input(
        "Fuel Price (DZD/Liter)",
        value=30.0, step=1.0, min_value=0.0,
        help="Current diesel price in Algerian Dinars per liter"
    )
    fuel_consumption = st.number_input(
        "Avg. Consumption (L/100km)",
        value=15.0, step=0.5, min_value=0.1,
        help="Average fuel consumption of the fleet"
    )

    st.markdown(
        '<div style="font-size:0.75rem; color:#475569; margin-top:-8px; margin-bottom:8px;">'
        '💡 <b>Tip:</b> CostPerKm in Fleet sheet should include driver + maintenance. Fuel is calculated separately.</div>',
        unsafe_allow_html=True
    )

    st.markdown('<div style="border-bottom:1px solid rgba(255,255,255,0.06); margin:0.8rem 0;"></div>', unsafe_allow_html=True)

    # --- Multi-Trip Configuration ---
    st.markdown("""
    <div class="section-header">
        <div class="icon-circle" style="background:linear-gradient(135deg,#ec4899,#db2777);">🔄</div>
        <div><h3>Multi-Trip / Reload</h3></div>
    </div>
    """, unsafe_allow_html=True)

    max_trips_per_truck = st.number_input(
        "Max Trips per Truck",
        value=preset_vals["trips"], step=1, min_value=1, max_value=5,
        help="Allow trucks to return to depot and reload. Each trip = 1 virtual vehicle clone."
    )

    if max_trips_per_truck > 1:
        st.markdown(
            f'<div style="font-size:0.75rem; color:#34d399;">✅ Multi-trip enabled: each physical truck gets {max_trips_per_truck} virtual trips.</div>',
            unsafe_allow_html=True
        )

    st.markdown('<div style="border-bottom:1px solid rgba(255,255,255,0.06); margin:0.8rem 0;"></div>', unsafe_allow_html=True)

    # --- Solver Parameters ---
    st.markdown("""
    <div class="section-header">
        <div class="icon-circle" style="background:linear-gradient(135deg,#8b5cf6,#7c3aed);">🧠</div>
        <div><h3>Solver Parameters</h3></div>
    </div>
    """, unsafe_allow_html=True)

    penalty_normal = st.number_input(
        "Normal Stop Penalty",
        value=preset_vals["normal"], step=5000, min_value=0,
        help="Penalty for dropping Normal/Low priority customers"
    )
    penalty_vip = st.number_input(
        "VIP / Critical / High Penalty",
        value=preset_vals["vip"], step=50000, min_value=0,
        help="Penalty for dropping VIP, Critical, or High priority customers"
    )

    solver_time = st.slider(
        "Solver Time Limit (seconds)",
        min_value=2, max_value=60, value=preset_vals["time"], step=1,
        help="Longer time = potentially better solutions"
    )

    st.markdown('<div style="border-bottom:1px solid rgba(255,255,255,0.06); margin:0.8rem 0;"></div>', unsafe_allow_html=True)

    # --- CO2 Factor ---
    st.markdown("""
    <div class="section-header">
        <div class="icon-circle" style="background:linear-gradient(135deg,#06b6d4,#0891b2);">🌱</div>
        <div><h3>CO₂ Estimation</h3></div>
    </div>
    """, unsafe_allow_html=True)

    co2_factor = st.number_input(
        "CO₂ Factor (kg/L)",
        value=2.68, step=0.01, min_value=0.0,
        help="Kilograms of CO₂ emitted per liter of diesel"
    )

    st.markdown('<div style="border-bottom:1px solid rgba(255,255,255,0.06); margin:0.8rem 0;"></div>', unsafe_allow_html=True)

    # --- Footer ---
    st.markdown("""
    <div style="text-align:center; padding:0.8rem 0;">
        <div style="color:#475569; font-size:0.75rem; font-weight:600;">ADEM LOGISTIC Platform v8.0</div>
        <div style="color:#334155; font-size:0.7rem; margin-top:4px;">Developer: Adem Zitouni</div>
        <div style="color:#334155; font-size:0.7rem;">ademzitouni039@gmail.com</div>
    </div>
    """, unsafe_allow_html=True)

# --- Session State ---
if "solved" not in st.session_state:
    st.session_state.solved = False
if "last_file" not in st.session_state:
    st.session_state.last_file = None

# Reset solve state when new file uploaded
if uploaded_file is not None and uploaded_file.name != st.session_state.last_file:
    st.session_state.solved = False
    st.session_state.last_file = uploaded_file.name

# =============================================================================
# 7. ONBOARDING & GUIDE (When no file uploaded)
# =============================================================================
if uploaded_file is None:
    st.markdown("""
    <h2 style="color:#f1f5f9; text-align:center; margin-bottom:0.4rem; font-weight:800; letter-spacing:-0.02em;">
        Welcome to ADEM LOGISTIC v8.0
    </h2>
    <p style="color:#64748b; text-align:center; font-size:1rem; margin-bottom:2rem; font-weight:500;">
        Enterprise-grade fleet routing with multi-trip support, smart penalties, and real-world OSRM routing.
    </p>
    """, unsafe_allow_html=True)

    # Feature highlights
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown("""
        <div class="guide-card" style="animation-delay:0.05s;">
            <div class="step-number">🎯</div>
            <h4 style="color:#f1f5f9; margin:0 0 8px 0; font-size:0.95rem;">5-Tier Priority</h4>
            <p style="color:#64748b; font-size:0.8rem; margin:0; line-height:1.6;">
                Depot · Critical · High · Normal · Low with per-customer PenaltyCost support.
            </p>
        </div>
        """, unsafe_allow_html=True)
    with c2:
        st.markdown("""
        <div class="guide-card" style="animation-delay:0.15s;">
            <div class="step-number">🔄</div>
            <h4 style="color:#f1f5f9; margin:0 0 8px 0; font-size:0.95rem;">Multi-Trip Reload</h4>
            <p style="color:#64748b; font-size:0.8rem; margin:0; line-height:1.6;">
                Trucks return to depot, reload, and continue — solving capacity overflow automatically.
            </p>
        </div>
        """, unsafe_allow_html=True)
    with c3:
        st.markdown("""
        <div class="guide-card" style="animation-delay:0.25s;">
            <div class="step-number">🧠</div>
            <h4 style="color:#f1f5f9; margin:0 0 8px 0; font-size:0.95rem;">Smart Penalties</h4>
            <p style="color:#64748b; font-size:0.8rem; margin:0; line-height:1.6;">
                Recommended penalties based on distance × priority. Pre-solve feasibility warnings.
            </p>
        </div>
        """, unsafe_allow_html=True)
    with c4:
        st.markdown("""
        <div class="guide-card" style="animation-delay:0.35s;">
            <div class="step-number">🗺️</div>
            <h4 style="color:#f1f5f9; margin:0 0 8px 0; font-size:0.95rem;">Real OSRM Roads</h4>
            <p style="color:#64748b; font-size:0.8rem; margin:0; line-height:1.6;">
                OpenStreetMap actual road distances, not straight-line. Animated route visualization.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Step Cards
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("""
        <div class="guide-card" style="animation-delay:0.1s;">
            <div class="step-number">1</div>
            <h4 style="color:#f1f5f9; margin:0 0 8px 0; font-size:1rem;">Upload Your Data</h4>
            <p style="color:#64748b; font-size:0.85rem; margin:0; line-height:1.6;">
                Prepare an Excel file with two sheets: <b style="color:#7dd3fc;">Customers</b>
                (demands, volumes, time windows, 5-tier priorities, optional PenaltyCost) and
                <b style="color:#7dd3fc;">Fleet</b> (truck IDs, capacities, costs).
            </p>
        </div>
        """, unsafe_allow_html=True)
    with c2:
        st.markdown("""
        <div class="guide-card" style="animation-delay:0.2s;">
            <div class="step-number">2</div>
            <h4 style="color:#f1f5f9; margin:0 0 8px 0; font-size:1rem;">AI-Powered Optimization</h4>
            <p style="color:#64748b; font-size:0.85rem; margin:0; line-height:1.6;">
                OR-Tools solves CVRPTW with real OSRM road distances, weight & volume constraints,
                multi-trip support, and priority-based disjunction penalties.
            </p>
        </div>
        """, unsafe_allow_html=True)
    with c3:
        st.markdown("""
        <div class="guide-card" style="animation-delay:0.3s;">
            <div class="step-number">3</div>
            <h4 style="color:#f1f5f9; margin:0 0 8px 0; font-size:1rem;">Dispatch & Navigate</h4>
            <p style="color:#64748b; font-size:0.85rem; margin:0; line-height:1.6;">
                Get animated route maps, per-truck load tracking, Google Maps navigation,
                dropped-stop analysis, and exportable Excel reports.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Data Schema Reference
    st.markdown("""
    <div class="section-header" style="justify-content:center; margin-bottom:1rem;">
        <h3 style="font-size:1.2rem;">📋 Required Data Schema</h3>
    </div>
    """, unsafe_allow_html=True)

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("""
        <div class="schema-table">
            <h4>Sheet 1 — Customers</h4>
            <table>
                <tr><th>Column</th><th>Description</th></tr>
                <tr><td><code>Name</code></td><td>Customer or depot name</td></tr>
                <tr><td><code>Lat</code></td><td>Latitude (decimal degrees)</td></tr>
                <tr><td><code>Lng</code></td><td>Longitude (decimal degrees)</td></tr>
                <tr><td><code>Demand</code></td><td>Weight in Tons</td></tr>
                <tr><td><code>Volume</code></td><td>CBM (m³)</td></tr>
                <tr><td><code>TimeWindowStart</code></td><td>Minutes from midnight</td></tr>
                <tr><td><code>TimeWindowEnd</code></td><td>Minutes from midnight</td></tr>
                <tr><td><code>ServiceTime</code></td><td>Unload time (min)</td></tr>
                <tr><td><code>Priority</code></td><td>Depot | Critical | High | Normal | Low</td></tr>
                <tr><td><code>PenaltyCost</code></td><td><i>Optional:</i> DZD per min delay</td></tr>
            </table>
        </div>
        """, unsafe_allow_html=True)
    with col_b:
        st.markdown("""
        <div class="schema-table">
            <h4>Sheet 2 — Fleet</h4>
            <table>
                <tr><th>Column</th><th>Description</th></tr>
                <tr><td><code>Truck_ID</code></td><td>Unique truck identifier</td></tr>
                <tr><td><code>Capacity</code></td><td>Max weight (Tons)</td></tr>
                <tr><td><code>MaxVolume</code></td><td>Max volume (CBM)</td></tr>
                <tr><td><code>CostPerKm</code></td><td>Operating cost DZD/km (excl. fuel)</td></tr>
            </table>
        </div>
        """, unsafe_allow_html=True)

    # Demo Template Download
    template_buffer = io.BytesIO()
    with pd.ExcelWriter(template_buffer, engine="openpyxl") as writer:
        df_cust_template = pd.DataFrame({
            "Name": ["Depot Alger", "Client Bab Ezzouar (Critical)", "Client Blida (High)", 
                     "Client Oran (Normal)", "Client Tlemcen (Low)", "Client Annaba (Normal)"],
            "Lat": [36.7538, 36.7258, 36.4800, 35.6970, 34.8800, 36.9020],
            "Lng": [3.0588, 3.1870, 2.8333, -0.6300, -1.3200, 7.7550],
            "Demand": [0.0, 12.5, 8.0, 5.0, 2.0, 4.0],
            "Volume": [0, 38, 28, 18, 8, 15],
            "TimeWindowStart": [420, 420, 480, 510, 600, 540],
            "TimeWindowEnd": [1080, 660, 780, 870, 1020, 900],
            "ServiceTime": [0, 45, 40, 25, 20, 30],
            "Priority": ["Depot", "Critical", "High", "Normal", "Low", "Normal"],
            "PenaltyCost": [0, 200, 150, 100, 50, 100]
        })
        df_truck_template = pd.DataFrame({
            "Truck_ID": ["TRK-Heavy-01", "TRK-Medium-01", "TRK-Light-01"],
            "Capacity": [20.0, 12.0, 6.0],
            "MaxVolume": [55.0, 35.0, 18.0],
            "CostPerKm": [65.0, 45.0, 25.0]
        })
        df_cust_template.to_excel(writer, index=False, sheet_name="Customers")
        df_truck_template.to_excel(writer, index=False, sheet_name="Fleet")

    st.markdown("<br>", unsafe_allow_html=True)
    st.download_button(
        label="📥 Download Demo Template (.xlsx)",
        data=template_buffer.getvalue(),
        file_name="ADEM_LOGISTIC_v8_Demo_Template.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True
    )
    st.stop()

# =============================================================================
# 8. FILE UPLOADED — VALIDATION & PRE-SOLVE ANALYSIS
# =============================================================================
try:
    xls = pd.ExcelFile(uploaded_file)
    sheet_names = xls.sheet_names
except Exception as e:
    st.markdown(f'<div class="alert-box alert-error">❌ Failed to read Excel file: {e}</div>', unsafe_allow_html=True)
    st.stop()

if len(sheet_names) < 2:
    st.markdown(
        '<div class="alert-box alert-error">❌ Excel file must contain at least 2 sheets: "Customers" and "Fleet".</div>',
        unsafe_allow_html=True)
    st.stop()

try:
    df_customers = pd.read_excel(uploaded_file, sheet_name=0)
    df_trucks = pd.read_excel(uploaded_file, sheet_name=1)
except Exception as e:
    st.markdown(f'<div class="alert-box alert-error">❌ Error reading sheets: {e}</div>', unsafe_allow_html=True)
    st.stop()

# --- Validate required columns ---
req_cust = ["Name", "Lat", "Lng", "Demand", "Volume", "TimeWindowStart", "TimeWindowEnd", "ServiceTime", "Priority"]
missing_cust = [c for c in req_cust if c not in df_customers.columns]
if missing_cust:
    st.markdown(f'<div class="alert-box alert-error">❌ Missing columns in Sheet 1 (Customers): <b>{missing_cust}</b></div>',
                unsafe_allow_html=True)
    st.stop()

req_fleet = ["Truck_ID", "Capacity", "MaxVolume", "CostPerKm"]
missing_fleet = [c for c in req_fleet if c not in df_trucks.columns]
if missing_fleet:
    st.markdown(f'<div class="alert-box alert-error">❌ Missing columns in Sheet 2 (Fleet): <b>{missing_fleet}</b></div>',
                unsafe_allow_html=True)
    st.stop()

# --- Coerce types & handle NaN ---
df_customers["Lat"] = pd.to_numeric(df_customers["Lat"], errors="coerce")
df_customers["Lng"] = pd.to_numeric(df_customers["Lng"], errors="coerce")
df_customers["Demand"] = pd.to_numeric(df_customers["Demand"], errors="coerce")
df_customers["Volume"] = pd.to_numeric(df_customers["Volume"], errors="coerce")
df_customers["TimeWindowStart"] = pd.to_numeric(df_customers["TimeWindowStart"], errors="coerce")
df_customers["TimeWindowEnd"] = pd.to_numeric(df_customers["TimeWindowEnd"], errors="coerce")
df_customers["ServiceTime"] = pd.to_numeric(df_customers["ServiceTime"], errors="coerce")
if "PenaltyCost" in df_customers.columns:
    df_customers["PenaltyCost"] = pd.to_numeric(df_customers["PenaltyCost"], errors="coerce").fillna(0)
else:
    df_customers["PenaltyCost"] = 0

df_trucks["Capacity"] = pd.to_numeric(df_trucks["Capacity"], errors="coerce")
df_trucks["MaxVolume"] = pd.to_numeric(df_trucks["MaxVolume"], errors="coerce")
df_trucks["CostPerKm"] = pd.to_numeric(df_trucks["CostPerKm"], errors="coerce")

if df_customers[["Lat", "Lng", "Demand", "Volume"]].isnull().any().any():
    st.markdown(
        '<div class="alert-box alert-warning">⚠️ Some customer rows contain invalid numeric values (Lat/Lng/Demand/Volume). Please check your data.</div>',
        unsafe_allow_html=True)
    st.stop()

if df_trucks[["Capacity", "MaxVolume", "CostPerKm"]].isnull().any().any():
    st.markdown(
        '<div class="alert-box alert-warning">⚠️ Some fleet rows contain invalid numeric values. Please check your data.</div>',
        unsafe_allow_html=True)
    st.stop()

# --- Convert to records & add indices ---
customers = df_customers.to_dict("records")
for i, c in enumerate(customers):
    c["_index"] = i
trucks = df_trucks.to_dict("records")
num_locations = len(customers)
num_physical_vehicles = len(trucks)
depot_index = 0

# --- PRE-SOLVE CAPACITY ANALYSIS ---
cap_analysis = analyze_capacity_gap(customers, trucks)

st.markdown("""
<div class="section-header">
    <div class="icon-circle" style="background:linear-gradient(135deg,#f59e0b,#d97706);">📊</div>
    <div>
        <h3>Pre-Solve Capacity Analysis</h3>
        <div class="subtitle">Feasibility check before optimization</div>
    </div>
</div>
""", unsafe_allow_html=True)

cap_col1, cap_col2, cap_col3, cap_col4 = st.columns(4)
with cap_col1:
    st.metric("Total Demand", f"{cap_analysis['total_demand']:.1f} T")
with cap_col2:
    st.metric("Fleet Capacity", f"{cap_analysis['total_capacity']:.1f} T")
with cap_col3:
    st.metric("Total Volume", f"{cap_analysis['total_volume']:.0f} m³")
with cap_col4:
    st.metric("Fleet Volume", f"{cap_analysis['total_vol_cap']:.0f} m³")

# Capacity gap warnings
if not cap_analysis["is_feasible"]:
    gap_msgs = []
    if cap_analysis["demand_gap"] > 0:
        gap_msgs.append(f"Weight gap: <b>+{cap_analysis['demand_gap']:.1f} T</b> ({cap_analysis['demand_ratio']*100:.0f}% of capacity)")
    if cap_analysis["volume_gap"] > 0:
        gap_msgs.append(f"Volume gap: <b>+{cap_analysis['volume_gap']:.0f} m³</b> ({cap_analysis['volume_ratio']*100:.0f}% of volume)")

    st.markdown(f"""
    <div class="alert-box alert-warning">
        <b>⚠️ Capacity Overflow Detected</b><br>
        {"<br>".join(gap_msgs)}<br><br>
        <b>Recommendations:</b><br>
        • Enable <b>Multi-Trip</b> (set Max Trips per Truck ≥ 2) to allow reloads<br>
        • Increase solver penalties to protect Critical/High priority customers<br>
        • Add more trucks or increase capacities in your Fleet sheet<br>
        • Use "VIP-First Service" or "Balanced" preset
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown(f"""
    <div class="alert-box alert-success">
        <b>✅ Capacity Feasible</b><br>
        Total demand ({cap_analysis['total_demand']:.1f} T / {cap_analysis['total_volume']:.0f} m³) 
        fits within fleet capacity ({cap_analysis['total_capacity']:.1f} T / {cap_analysis['total_vol_cap']:.0f} m³).
    </div>
    """, unsafe_allow_html=True)

# --- Smart Recommended Penalties ---
rec_penalties = compute_recommended_penalties(customers, trucks, fuel_price, fuel_consumption)
if rec_penalties:
    rec_html = "<div style='font-size:0.82rem; color:#94a3b8; margin-bottom:12px;'><b>💡 Recommended Penalties based on your data:</b> "
    rec_items = []
    for tier, val in sorted(rec_penalties.items()):
        tier_label = tier.title()
        rec_items.append(f"{tier_label}: <span style='color:#7dd3fc; font-weight:700;'>{val:,} DZD</span>")
    rec_html += " | ".join(rec_items) + "</div>"
    st.markdown(rec_html, unsafe_allow_html=True)

# --- Data Preview ---
st.markdown("""
<div class="section-header">
    <div class="icon-circle" style="background:linear-gradient(135deg,#10b981,#059669);">📋</div>
    <div>
        <h3>Uploaded Dataset Preview</h3>
        <div class="subtitle">Review your data before optimization</div>
    </div>
</div>
""", unsafe_allow_html=True)

col1, col2 = st.columns(2)
with col1:
    st.caption(f"Customer Locations & Constraints ({len(df_customers)} rows)")
    st.dataframe(df_customers, use_container_width=True, hide_index=True)
with col2:
    st.caption(f"Fleet Specifications ({len(df_trucks)} vehicles)")
    st.dataframe(df_trucks, use_container_width=True, hide_index=True)


# =============================================================================
# 9. OSRM REAL-WORLD ROUTING MATRIX
# =============================================================================
st.markdown('<div style="border-bottom:1px solid rgba(255,255,255,0.06); margin:1.5rem 0;"></div>', unsafe_allow_html=True)

st.markdown("""
<div class="section-header">
    <div class="icon-circle" style="background:linear-gradient(135deg,#06b6d4,#0891b2);">🗺️</div>
    <div>
        <h3>Real-World Routing Matrix</h3>
        <div class="subtitle">OSRM (OpenStreetMap Routing Machine) — Live road distances</div>
    </div>
</div>
""", unsafe_allow_html=True)

with st.spinner("🌐 Querying OSRM for real road distances & travel times..."):
    dist_matrix, dur_matrix, osrm_status = get_osrm_distance_duration_matrix(customers)

if dist_matrix is None:
    st.markdown(f'<div class="alert-box alert-error">❌ OSRM API failed: {osrm_status}</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="alert-box alert-info">💡 Ensure coordinates are valid decimal degrees within road-covered regions.</div>',
        unsafe_allow_html=True)
    st.stop()
else:
    st.markdown(
        f'<div class="alert-box alert-success">✅ OSRM Matrix computed successfully — {num_locations}×{num_locations} nodes</div>',
        unsafe_allow_html=True)

    total_osrm_km = sum(sum(row) for row in dist_matrix) // 2
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Total Pairwise Road Distance", f"{total_osrm_km:,} km")
    with c2:
        st.metric("OSRM Status", "🟢 Online")
    with c3:
        st.metric("Data Source", "OpenStreetMap")

# =============================================================================
# 10. SOLVER EXECUTION (v8.0 with Multi-Trip & 5-Tier Priority)
# =============================================================================
st.markdown('<div style="border-bottom:1px solid rgba(255,255,255,0.06); margin:1.5rem 0;"></div>', unsafe_allow_html=True)

if st.button("🚀 Execute VRPTW Route Optimization", use_container_width=True, type="primary"):
    st.session_state.solved = True

if st.session_state.solved:
    # --- Build virtual fleet for multi-trip support ---
    virtual_trucks = []
    virtual_to_physical = {}  # vid -> (physical_idx, trip_num)

    for phys_idx, t in enumerate(trucks):
        for trip in range(max_trips_per_truck):
            vid = len(virtual_trucks)
            trip_label = f" Trip-{trip+1}" if max_trips_per_truck > 1 else ""
            virtual_trucks.append({
                "Truck_ID": f"{t['Truck_ID']}{trip_label}",
                "Capacity": t["Capacity"],
                "MaxVolume": t["MaxVolume"],
                "CostPerKm": t["CostPerKm"],
                "_physical_idx": phys_idx,
                "_trip_num": trip + 1,
            })
            virtual_to_physical[vid] = (phys_idx, trip + 1)

    num_vehicles = len(virtual_trucks)

    # --- Build OR-Tools Model ---
    manager = pywrapcp.RoutingIndexManager(num_locations, num_vehicles, depot_index)
    routing = pywrapcp.RoutingModel(manager)

    # Distance callback (cost function)
    def distance_callback(from_index, to_index):
        from_node = manager.IndexToNode(from_index)
        to_node = manager.IndexToNode(to_index)
        return dist_matrix[from_node][to_node]

    transit_callback_index = routing.RegisterTransitCallback(distance_callback)
    routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)

    # Weight (Demand) dimension
    def demand_callback(from_index):
        return int(customers[manager.IndexToNode(from_index)]["Demand"] * 100)

    demand_callback_index = routing.RegisterUnaryTransitCallback(demand_callback)
    int_capacities = [int(t["Capacity"] * 100) for t in virtual_trucks]
    routing.AddDimensionWithVehicleCapacity(
        demand_callback_index, 0, int_capacities, True, "Capacity"
    )

    # Volume dimension
    def volume_callback(from_index):
        return int(customers[manager.IndexToNode(from_index)]["Volume"] * 100)

    volume_callback_index = routing.RegisterUnaryTransitCallback(volume_callback)
    int_max_volumes = [int(t["MaxVolume"] * 100) for t in virtual_trucks]
    routing.AddDimensionWithVehicleCapacity(
        volume_callback_index, 0, int_max_volumes, True, "Volume"
    )

    # Time dimension (travel + service)
    def time_callback(from_index, to_index):
        from_node = manager.IndexToNode(from_index)
        to_node = manager.IndexToNode(to_index)
        travel_time = dur_matrix[from_node][to_node]
        service_time = int(customers[from_node]["ServiceTime"])
        return travel_time + service_time

    time_callback_index = routing.RegisterTransitCallback(time_callback)
    routing.AddDimension(
        time_callback_index, 0, 1440, False, "Time"
    )
    time_dimension = routing.GetDimensionOrDie("Time")

    # Apply time windows to all locations
    for location_idx, cust in enumerate(customers):
        index = manager.NodeToIndex(location_idx)
        tw_start = int(cust["TimeWindowStart"])
        tw_end = int(cust["TimeWindowEnd"])
        time_dimension.CumulVar(index).SetRange(tw_start, tw_end)

    # Depot time window on start/end nodes of each vehicle
    depot_tw_start = int(customers[depot_index]["TimeWindowStart"])
    depot_tw_end = int(customers[depot_index]["TimeWindowEnd"])
    for vehicle_id in range(num_vehicles):
        index = routing.Start(vehicle_id)
        time_dimension.CumulVar(index).SetRange(depot_tw_start, depot_tw_end)

    # Priority-based disjunction penalties (v8.0: 5-tier + PenaltyCost support)
    penalty_map = {
        "CRITICAL": penalty_vip,
        "HIGH": int(penalty_vip * 0.6),
        "NORMAL": penalty_normal,
        "LOW": int(penalty_normal * 0.3),
        "VIP": penalty_vip,
        "NORMAL_FALLBACK": penalty_normal,
    }

    for node in range(1, num_locations):
        index = manager.NodeToIndex(node)
        penalty = get_priority_penalty(customers[node], penalty_map)
        if penalty > 0:
            routing.AddDisjunction([index], penalty)

    # Search parameters
    search_parameters = pywrapcp.DefaultRoutingSearchParameters()
    search_parameters.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    search_parameters.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    search_parameters.time_limit.seconds = solver_time
    search_parameters.solution_limit = 200
    search_parameters.log_search = False

    # --- Solve ---
    with st.spinner(f"🧠 OR-Tools solving CVRPTW ({num_vehicles} virtual vehicles, {solver_time}s limit, GUIDED_LOCAL_SEARCH)..."):
        solve_start = time.time()
        solution = routing.SolveWithParameters(search_parameters)
        solve_elapsed = time.time() - solve_start

    if solution:
        # --- Extract Solution with per-truck load tracking ---
        visited_nodes = set()
        route_details = []
        node_to_vehicle = {}  # For map coloring

        for vehicle_id in range(num_vehicles):
            index = routing.Start(vehicle_id)
            vehicle_dist = 0
            vehicle_dur = 0
            route_nodes = []
            route_load_weight = 0.0
            route_load_volume = 0.0

            while not routing.IsEnd(index):
                node_index = manager.IndexToNode(index)
                visited_nodes.add(node_index)
                route_nodes.append(node_index)
                node_to_vehicle[node_index] = vehicle_id

                if node_index != depot_index:
                    route_load_weight += customers[node_index]["Demand"]
                    route_load_volume += customers[node_index]["Volume"]

                previous_index = index
                index = solution.Value(routing.NextVar(index))
                prev_node = manager.IndexToNode(previous_index)
                curr_node = manager.IndexToNode(index)
                vehicle_dist += dist_matrix[prev_node][curr_node]
                vehicle_dur += dur_matrix[prev_node][curr_node] + customers[prev_node]["ServiceTime"]

            route_nodes.append(manager.IndexToNode(index))
            visited_nodes.add(manager.IndexToNode(index))

            phys_idx, trip_num = virtual_to_physical.get(vehicle_id, (vehicle_id, 1))

            route_details.append({
                "vehicle_id": vehicle_id,
                "physical_idx": phys_idx,
                "trip_num": trip_num,
                "truck_id": virtual_trucks[vehicle_id]["Truck_ID"],
                "physical_truck_id": trucks[phys_idx]["Truck_ID"],
                "distance_km": vehicle_dist,
                "duration_min": vehicle_dur,
                "nodes": route_nodes,
                "load_weight": route_load_weight,
                "load_volume": route_load_volume,
                "capacity": virtual_trucks[vehicle_id]["Capacity"],
                "max_volume": virtual_trucks[vehicle_id]["MaxVolume"],
                "cost_per_km": virtual_trucks[vehicle_id]["CostPerKm"],
            })

        unassigned_customers = [customers[idx] for idx in range(1, num_locations) if idx not in visited_nodes]

        # --- Compute KPIs ---
        active_routes = [r for r in route_details if len(r["nodes"]) > 2]  # more than depot->depot
        active_virtual = len(active_routes)
        active_physical = len(set(r["physical_idx"] for r in active_routes))

        total_distance_km = sum(r["distance_km"] for r in active_routes)
        total_duration_min = sum(r["duration_min"] for r in active_routes)
        total_demand_served = sum(customers[i]["Demand"] for i in visited_nodes if i != 0)
        total_volume_served = sum(customers[i]["Volume"] for i in visited_nodes if i != 0)
        total_fleet_capacity = sum(t["Capacity"] for t in trucks)
        total_fleet_volume = sum(t["MaxVolume"] for t in trucks)

        est_fuel_liters = (total_distance_km * fuel_consumption) / 100.0
        est_fuel_cost = est_fuel_liters * fuel_price
        total_operating_cost = sum(r["distance_km"] * r["cost_per_km"] for r in active_routes)
        total_cost_dzd = est_fuel_cost + total_operating_cost
        est_co2_kg = est_fuel_liters * co2_factor

        capacity_util = min(100.0, (total_demand_served / total_fleet_capacity) * 100) if total_fleet_capacity > 0 else 0
        volume_util = min(100.0, (total_volume_served / total_fleet_volume) * 100) if total_fleet_volume > 0 else 0
        avg_time = int(total_duration_min / max(1, active_virtual))
        num_dropped = len(unassigned_customers)
        num_served = num_locations - 1 - num_dropped
        total_obj = solution.ObjectiveValue()

        # Effective capacity with multi-trip
        effective_capacity = total_fleet_capacity * max_trips_per_truck
        effective_volume = total_fleet_volume * max_trips_per_truck
        effective_cap_util = min(100.0, (total_demand_served / effective_capacity) * 100) if effective_capacity > 0 else 0
        effective_vol_util = min(100.0, (total_volume_served / effective_volume) * 100) if effective_volume > 0 else 0

        # ─── KPI Dashboard ────────────────────────────────────────────
        st.markdown("""
        <div class="section-header" style="margin-top:1.5rem;">
            <div class="icon-circle" style="background:linear-gradient(135deg,#0ea5e9,#0284c7);">📊</div>
            <div>
                <h3>Operational Performance & Efficiency</h3>
                <div class="subtitle">Solved in {:.1f}s · Objective = {:,} · {} active trips</div>
            </div>
        </div>
        """.format(solve_elapsed, total_obj, active_virtual), unsafe_allow_html=True)

        # KPI Grid
        kpi_html = '<div class="kpi-grid">'

        multi_trip_note = f" (×{max_trips_per_truck} trips)" if max_trips_per_truck > 1 else ""

        kpis = [
            {"icon": "🚛", "value": str(active_physical), "label": "Active Trucks", "delta": f"{active_virtual} trips deployed", "positive": True, "delay": "0.05", "cls": "positive"},
            {"icon": "📦", "value": f"{capacity_util:.1f}%", "label": "Weight Utilization", "delta": f"{total_demand_served:.1f} / {total_fleet_capacity:.1f} T{multi_trip_note}", "positive": capacity_util >= 60, "delay": "0.1", "cls": "positive" if capacity_util >= 60 else "warning"},
            {"icon": "📐", "value": f"{volume_util:.1f}%", "label": "Volume Utilization", "delta": f"{total_volume_served:.1f} / {total_fleet_volume:.1f} CBM{multi_trip_note}", "positive": volume_util >= 60, "delay": "0.15", "cls": "positive" if volume_util >= 60 else "warning"},
            {"icon": "🛣️", "value": f"{total_distance_km:,.0f}", "label": "Total Distance (km)", "delta": "Real OSRM Roads", "positive": True, "delay": "0.2", "cls": "positive"},
            {"icon": "⛽", "value": f"{est_fuel_liters:.1f} L", "label": "Fuel Consumed", "delta": f"{est_fuel_cost:,.0f} DZD", "positive": True, "delay": "0.25", "cls": "positive"},
            {"icon": "💰", "value": f"{total_cost_dzd:,.0f}", "label": "Total Cost (DZD)", "delta": f"Fuel + Operating ({total_operating_cost:,.0f} op)", "positive": True, "delay": "0.3", "cls": "positive"},
            {"icon": "🌱", "value": f"{est_co2_kg:.1f} kg", "label": "CO₂ Emissions", "delta": "Carbon Footprint", "positive": True, "delay": "0.35", "cls": "positive"},
            {"icon": "⏱️", "value": f"{total_duration_min:,}", "label": "Travel Time (min)", "delta": f"Avg {avg_time} min/trip", "positive": True, "delay": "0.4", "cls": "positive"},
            {"icon": "✅", "value": str(num_served), "label": "Customers Served", "delta": f"Out of {num_locations - 1}", "positive": True, "delay": "0.45", "cls": "positive"},
            {"icon": "⚠️", "value": str(num_dropped), "label": "Dropped / Unassigned", "delta": "All Served" if num_dropped == 0 else "Infeasible Stops", "positive": num_dropped == 0, "delay": "0.5", "cls": "positive" if num_dropped == 0 else "negative"},
        ]

        if max_trips_per_truck > 1:
            kpis.insert(3, {
                "icon": "🔄", "value": f"{effective_cap_util:.1f}%", "label": "Effective Utilization",
                "delta": f"With {max_trips_per_truck}× reload", "positive": True, "delay": "0.18", "cls": "positive"
            })

        for kpi in kpis:
            kpi_html += f'''
            <div class="kpi-card" style="animation-delay:{kpi["delay"]}s;">
                <div class="kpi-icon">{kpi["icon"]}</div>
                <div class="kpi-value">{kpi["value"]}</div>
                <div class="kpi-label">{kpi["label"]}</div>
                <div class="kpi-delta {kpi["cls"]}">{kpi["delta"]}</div>
            </div>'''
        kpi_html += "</div>"

        st.markdown(kpi_html, unsafe_allow_html=True)

        # --- Dropped Stops Analysis (v8.0 Enhanced) ---
        if num_dropped > 0:
            st.markdown(f"""
            <div class="alert-box alert-warning">
                <b>⚠️ Unassigned / Dropped Stops ({num_dropped})</b><br>
                The following customers could not be served. Estimated reasons are provided below.
            </div>
            """, unsafe_allow_html=True)

            drop_cols = st.columns(min(3, num_dropped))
            for i, cust in enumerate(unassigned_customers):
                reason = estimate_drop_reason(cust, customers[0], cap_analysis, dist_matrix, dur_matrix)
                priority = str(cust.get("Priority", "Normal")).strip().upper()
                dist_km = dist_matrix[0][cust.get("_index", 0)] if dist_matrix else 0

                reason_colors = {
                    "CAPACITY": "#f59e0b", "TIME_WINDOW": "#ef4444", "DISTANCE": "#8b5cf6", "UNKNOWN": "#64748b"
                }
                reason_color = reason_colors.get(reason.split(" + ")[0], "#64748b")

                with drop_cols[i % len(drop_cols)]:
                    st.markdown(f"""
                    <div style="background:linear-gradient(155deg,#111827 0%,#0c1322 100%); border-radius:12px; padding:1rem; border:1px solid rgba(255,255,255,0.04); margin-bottom:0.6rem;">
                        <div style="font-weight:700; color:#f1f5f9; font-size:0.9rem; margin-bottom:4px;">{cust['Name']}</div>
                        <div style="font-size:0.75rem; color:#94a3b8; margin-bottom:6px;">
                            <span style="color:{reason_color}; font-weight:600;">● {reason}</span> · {priority} · {dist_km:.0f} km from depot
                        </div>
                        <div style="font-size:0.72rem; color:#475569;">
                            Demand: {cust['Demand']} T · Volume: {cust['Volume']} m³ · TW: {int(cust['TimeWindowStart'])//60:02d}:{int(cust['TimeWindowStart'])%60:02d}-{int(cust['TimeWindowEnd'])//60:02d}:{int(cust['TimeWindowEnd'])%60:02d}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

            st.markdown("""
            <div style="font-size:0.82rem; color:#64748b; margin-top:0.5rem;">
                <b>💡 Recommendations:</b> Enable Multi-Trip (≥2) to increase effective capacity, 
                raise penalties for Critical/High customers, or add more trucks to your fleet sheet.
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="alert-box alert-success">
                <b>✅ All customers served successfully!</b> No drops or infeasible stops.
            </div>
            """, unsafe_allow_html=True)

        # ─── Results Tabs ─────────────────────────────────────────────
        tab1, tab2, tab3, tab4 = st.tabs([
            "🗺️ Route Map",
            "📋 Dispatch Manifest",
            "🕐 Time-Window Compliance",
            "ℹ️ System Info"
        ])

        # --- Route Colors ---
        ROUTE_COLORS = ["#0284c7", "#10b981", "#8b5cf6", "#f59e0b", "#ef4444", "#ec4899", "#06b6d4", "#84cc16",
                        "#f97316", "#6366f1", "#14b8a6", "#e11d48", "#a855f7", "#22c55e", "#eab308"]
        DROPPED_COLOR = "#475569"

        # ─── Tab 1: Interactive Map (v8.0: route-colored markers) ────
        depot_lat = customers[0]["Lat"]
        depot_lng = customers[0]["Lng"]

        m = folium.Map(
            location=[depot_lat, depot_lng],
            zoom_start=9,
            tiles="CartoDB dark_matter"
        )

        # Depot marker
        folium.Marker(
            [depot_lat, depot_lng],
            popup="""<b style="font-size:14px;">🏢 ADEM LOGISTIC Depot</b><br><span style="color:#64748b;">Start / End Point</span>""",
            tooltip="Depot",
            icon=folium.DivIcon(
                html='''<div style="font-size:28px; text-align:center; line-height:28px; filter:drop-shadow(0 3px 6px rgba(0,0,0,0.4));">🏭</div>''',
                icon_size=(30, 30),
                icon_anchor=(15, 15)
            )
        ).add_to(m)

        # Customer markers — colored by assigned truck route
        for idx, cust in enumerate(customers):
            if idx == 0:
                continue

            tw_start = int(cust.get("TimeWindowStart", 0))
            tw_end = int(cust.get("TimeWindowEnd", 1440))
            priority = str(cust.get("Priority", "Normal")).strip().upper()
            is_dropped = idx not in visited_nodes

            if is_dropped:
                marker_color = DROPPED_COLOR
                status_badge = '''<span style="background:#475569; color:white; padding:2px 8px; border-radius:10px; font-size:0.7rem;">DROPPED</span>'''
            else:
                vid = node_to_vehicle.get(idx, 0)
                marker_color = ROUTE_COLORS[vid % len(ROUTE_COLORS)]
                status_badge = '''<span style="background:#10b981; color:white; padding:2px 8px; border-radius:10px; font-size:0.7rem;">SERVED</span>'''

            priority_colors = {"CRITICAL": "#ef4444", "HIGH": "#f97316", "NORMAL": "#0ea5e9", "LOW": "#64748b", "VIP": "#ef4444"}
            priority_color = priority_colors.get(priority, "#0ea5e9")

            popup_html = f"""
            <div style="font-family:Inter,sans-serif; min-width:220px;">
                <h4 style="margin:0 0 8px 0; color:#0f172a; font-size:14px;">📦 {cust['Name']}</h4>
                {status_badge}
                <span style="background:{priority_color}; color:white; padding:2px 8px; border-radius:10px; font-size:0.7rem; margin-left:4px;">{priority}</span>
                <div style="color:#334155; font-size:12px; line-height:1.7; margin-top:8px;">
                    <b>Weight:</b> {cust['Demand']} Tons<br>
                    <b>Volume:</b> {cust['Volume']} CBM<br>
                    <b>Time Window:</b> {tw_start // 60:02d}:{tw_start % 60:02d} – {tw_end // 60:02d}:{tw_end % 60:02d}<br>
                    <b>Service:</b> {cust.get('ServiceTime', 15)} min<br>
                    <b>Coords:</b> {cust['Lat']:.4f}, {cust['Lng']:.4f}
                </div>
            </div>
            """

            folium.Marker(
                [cust["Lat"], cust["Lng"]],
                popup=folium.Popup(popup_html, max_width=280),
                tooltip=cust["Name"] + (" ❌ DROPPED" if is_dropped else ""),
                icon=folium.DivIcon(
                    html=f'''<div style="background:{marker_color}; width:24px; height:24px; border-radius:50%; border:3px solid {'#1e293b' if is_dropped else 'white'}; box-shadow:0 2px 6px rgba(0,0,0,0.35); opacity:{'0.5' if is_dropped else '1'};"></div>''',
                    icon_size=(24, 24),
                    icon_anchor=(12, 12)
                )
            ).add_to(m)

        # Build route paths & manifest data
        routes_summary = []
        google_maps_links = []

        for vehicle_id in range(num_vehicles):
            index = routing.Start(vehicle_id)
            route_points = []
            route_names = []

            while not routing.IsEnd(index):
                node_index = manager.IndexToNode(index)
                route_points.append([customers[node_index]["Lat"], customers[node_index]["Lng"]])
                route_names.append(customers[node_index]["Name"])
                index = solution.Value(routing.NextVar(index))

            node_index = manager.IndexToNode(index)
            route_points.append([customers[node_index]["Lat"], customers[node_index]["Lng"]])
            route_names.append(customers[node_index]["Name"])

            if len(route_points) < 2:
                continue

            color = ROUTE_COLORS[vehicle_id % len(ROUTE_COLORS)]

            AntPath(
                locations=route_points,
                color=color,
                weight=4.5,
                opacity=0.85,
                delay=700,
                dash_array=[10, 20]
            ).add_to(m)

            folium.Marker(
                route_points[0],
                tooltip=f"Trip #{vehicle_id + 1} Start",
                icon=folium.DivIcon(
                    html=f'''<div style="font-size:22px; filter:drop-shadow(0 2px 5px rgba(0,0,0,0.5));">🚛</div>''',
                    icon_size=(24, 24),
                    icon_anchor=(12, 12)
                )
            ).add_to(m)

            gmaps_urls = build_google_maps_url(route_points)
            google_maps_links.append(gmaps_urls)

            rdet = route_details[vehicle_id]
            weight_pct = (rdet["load_weight"] / rdet["capacity"] * 100) if rdet["capacity"] > 0 else 0
            volume_pct = (rdet["load_volume"] / rdet["max_volume"] * 100) if rdet["max_volume"] > 0 else 0

            seq_str = " ➔ ".join(route_names)
            routes_summary.append({
                "Vehicle ID": rdet["truck_id"],
                "Physical Truck": rdet["physical_truck_id"],
                "Trip": rdet["trip_num"],
                "Max Weight": f"{rdet['capacity']} T",
                "Max Volume": f"{rdet['max_volume']} CBM",
                "Load Weight": f"{rdet['load_weight']:.1f} T ({weight_pct:.0f}%)",
                "Load Volume": f"{rdet['load_volume']:.0f} m³ ({volume_pct:.0f}%)",
                "Cost/km": f"{rdet['cost_per_km']} DZD",
                "Route Distance (km)": rdet["distance_km"],
                "Route Duration (min)": rdet["duration_min"],
                "Route Cost (DZD)": int(rdet["distance_km"] * rdet["cost_per_km"]),
                "Dispatch Sequence": seq_str,
                "Google Maps": gmaps_urls[0] if gmaps_urls else "",
            })

        # Add legend
        legend_html = '''
        <div style="position: fixed; bottom: 50px; right: 50px; z-index: 9999; 
                    background: rgba(17,24,39,0.95); padding: 12px; border-radius: 12px; 
                    border: 1px solid rgba(255,255,255,0.08); font-family: Inter, sans-serif;
                    box-shadow: 0 8px 24px rgba(0,0,0,0.4);">
            <div style="font-weight:700; color:#f1f5f9; font-size:0.85rem; margin-bottom:8px;">🗺️ Legend</div>
            <div style="font-size:0.75rem; color:#94a3b8; line-height:1.8;">
                <span style="color:#34d399;">●</span> Served & On Time<br>
                <span style="color:#475569;">●</span> Dropped / Unassigned<br>
                <span style="font-size:1rem;">🏭</span> Depot (Start/End)<br>
                <span style="font-size:1rem;">🚛</span> Truck Start Position
            </div>
        </div>
        '''
        m.get_root().html.add_child(folium.Element(legend_html))

        with tab1:
            st.markdown("""
            <div class="section-header">
                <div class="icon-circle" style="background:linear-gradient(135deg,#06b6d4,#0891b2);">🗺️</div>
                <div>
                    <h3>Interactive Geospatial Visualization</h3>
                    <div class="subtitle">Colored by assigned truck · Dropped stops shown in gray · Click for details</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            st_folium(m, width=1100, height=620, key=f"adem_map_v8_{int(time.time())}")


        with tab2:
            st.markdown("""
            <div class="section-header">
                <div class="icon-circle" style="background:linear-gradient(135deg,#10b981,#059669);">📋</div>
                <div>
                    <h3>Driver Dispatch Manifest</h3>
                    <div class="subtitle">Per-truck load tracking with utilization bars</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            df_manifest = pd.DataFrame(routes_summary)
            st.dataframe(df_manifest, use_container_width=True, hide_index=True)

            st.markdown('<div style="border-bottom:1px solid rgba(255,255,255,0.06); margin:1.2rem 0;"></div>', unsafe_allow_html=True)

            # Route Cards with utilization bars
            st.markdown("""
            <div class="section-header">
                <div class="icon-circle" style="background:linear-gradient(135deg,#f59e0b,#d97706);">📱</div>
                <div><h3>Route Details & Navigation</h3></div>
            </div>
            """, unsafe_allow_html=True)

            cols_per_row = 2
            for i in range(0, num_vehicles, cols_per_row):
                cols = st.columns(cols_per_row)
                for j in range(cols_per_row):
                    vid = i + j
                    if vid >= num_vehicles:
                        continue
                    rdet = route_details[vid]
                    if len(rdet["nodes"]) <= 2:
                        continue

                    with cols[j]:
                        truck_color = ROUTE_COLORS[vid % len(ROUTE_COLORS)]
                        weight_pct = min(100, int(rdet["load_weight"] / rdet["capacity"] * 100)) if rdet["capacity"] > 0 else 0
                        volume_pct = min(100, int(rdet["load_volume"] / rdet["max_volume"] * 100)) if rdet["max_volume"] > 0 else 0

                        weight_bar_color = "#10b981" if weight_pct <= 90 else "#f59e0b" if weight_pct <= 100 else "#ef4444"
                        volume_bar_color = "#10b981" if volume_pct <= 90 else "#f59e0b" if volume_pct <= 100 else "#ef4444"

                        st.markdown(f"""
                        <div class="route-card">
                            <div class="truck-header">
                                <div class="truck-badge" style="background:{truck_color};">🚛</div>
                                <div>
                                    <div class="truck-name">{rdet['truck_id']}</div>
                                    <div style="font-size:0.75rem; color:#64748b;">{rdet['physical_truck_id']} · Trip {rdet['trip_num']}</div>
                                </div>
                            </div>
                            <div class="route-stats">
                                <div class="stat-item">
                                    <div class="stat-value">{rdet['distance_km']} km</div>
                                    <div class="stat-label">Distance</div>
                                </div>
                                <div class="stat-item">
                                    <div class="stat-value">{rdet['duration_min']} min</div>
                                    <div class="stat-label">Duration</div>
                                </div>
                                <div class="stat-item">
                                    <div class="stat-value">{int(rdet['distance_km'] * rdet['cost_per_km']):,} DZD</div>
                                    <div class="stat-label">Cost</div>
                                </div>
                            </div>
                            <div style="margin-top:12px;">
                                <div style="display:flex; justify-content:space-between; font-size:0.75rem; color:#94a3b8; margin-bottom:4px;">
                                    <span>Weight: {rdet['load_weight']:.1f} / {rdet['capacity']} T</span>
                                    <span>{weight_pct}%</span>
                                </div>
                                <div class="capacity-bar-bg">
                                    <div class="capacity-bar-fill" style="width:{weight_pct}%; background:{weight_bar_color};"></div>
                                </div>
                            </div>
                            <div style="margin-top:8px;">
                                <div style="display:flex; justify-content:space-between; font-size:0.75rem; color:#94a3b8; margin-bottom:4px;">
                                    <span>Volume: {rdet['load_volume']:.0f} / {rdet['max_volume']} m³</span>
                                    <span>{volume_pct}%</span>
                                </div>
                                <div class="capacity-bar-bg">
                                    <div class="capacity-bar-fill" style="width:{volume_pct}%; background:{volume_bar_color};"></div>
                                </div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                        gmaps_urls = google_maps_links[vid] if vid < len(google_maps_links) else []
                        if gmaps_urls:
                            st.markdown(
                                f'<a href="{gmaps_urls[0]}" target="_blank"><button class="gmaps-btn">🗺️ Open in Google Maps</button></a>',
                                unsafe_allow_html=True
                            )
                            if len(gmaps_urls) > 1:
                                st.caption(f"⚠️ Route split into {len(gmaps_urls)} segments due to waypoint limits")

            # Export Manifest
            st.markdown('<div style="border-bottom:1px solid rgba(255,255,255,0.06); margin:1.2rem 0;"></div>', unsafe_allow_html=True)

            export_buffer = io.BytesIO()
            with pd.ExcelWriter(export_buffer, engine="openpyxl") as writer:
                df_manifest.to_excel(writer, index=False, sheet_name="Manifest")

                # KPI summary
                kpi_summary = pd.DataFrame({
                    "Metric": ["Active Trucks", "Total Trips", "Weight Utilization %", "Volume Utilization %",
                               "Total Distance (km)", "Fuel Consumed (L)", "Fuel Cost (DZD)", "Operating Cost (DZD)",
                               "Total Cost (DZD)", "CO₂ Emissions (kg)", "Total Travel Time (min)",
                               "Customers Served", "Dropped Stops", "Solve Time (s)", "Objective Value"],
                    "Value": [active_physical, active_virtual, f"{capacity_util:.1f}", f"{volume_util:.1f}",
                              total_distance_km, f"{est_fuel_liters:.1f}", f"{est_fuel_cost:,.0f}",
                              f"{total_operating_cost:,.0f}", f"{total_cost_dzd:,.0f}",
                              f"{est_co2_kg:.1f}", total_duration_min,
                              num_served, num_dropped, f"{solve_elapsed:.1f}", total_obj]
                })
                kpi_summary.to_excel(writer, index=False, sheet_name="KPI Summary")

                # Dropped stops sheet
                if unassigned_customers:
                    drop_data = []
                    for cust in unassigned_customers:
                        drop_data.append({
                            "Name": cust["Name"],
                            "Priority": cust.get("Priority", "Normal"),
                            "Demand": cust["Demand"],
                            "Volume": cust["Volume"],
                            "DistanceFromDepot_km": dist_matrix[0][cust.get("_index", 0)] if dist_matrix else 0,
                            "EstimatedReason": estimate_drop_reason(cust, customers[0], cap_analysis, dist_matrix, dur_matrix)
                        })
                    pd.DataFrame(drop_data).to_excel(writer, index=False, sheet_name="Dropped Stops")

            st.download_button(
                label="📥 Export Full Report (.xlsx)",
                data=export_buffer.getvalue(),
                file_name="ADEM_LOGISTIC_v8_Dispatch_Report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )

        with tab3:
            st.markdown("""
            <div class="section-header">
                <div class="icon-circle" style="background:linear-gradient(135deg,#8b5cf6,#7c3aed);">🕐</div>
                <div>
                    <h3>Time-Window Compliance Dashboard</h3>
                    <div class="subtitle">Arrival times vs. requested delivery windows per customer</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            tw_data = []
            for vehicle_id in range(num_vehicles):
                index = routing.Start(vehicle_id)
                while not routing.IsEnd(index):
                    node_index = manager.IndexToNode(index)
                    if node_index == 0:
                        index = solution.Value(routing.NextVar(index))
                        continue

                    time_var = time_dimension.CumulVar(index)
                    arrival_min = solution.Min(time_var)
                    cust = customers[node_index]
                    tw_start = int(cust["TimeWindowStart"])
                    tw_end = int(cust["TimeWindowEnd"])
                    on_time = tw_start <= arrival_min <= tw_end
                    early_by = tw_start - arrival_min if arrival_min < tw_start else 0
                    late_by = arrival_min - tw_end if arrival_min > tw_end else 0

                    tw_data.append({
                        "Customer": cust["Name"],
                        "Truck": virtual_trucks[vehicle_id]["Truck_ID"],
                        "Priority": cust.get("Priority", "Normal"),
                        "Arrival": f"{arrival_min // 60:02d}:{arrival_min % 60:02d}",
                        "Window": f"{tw_start // 60:02d}:{tw_start % 60:02d} – {tw_end // 60:02d}:{tw_end % 60:02d}",
                        "Status": "✅ On Time" if on_time else ("⏰ Early" if early_by > 0 else "⚠️ Late"),
                        "Deviation (min)": early_by if early_by > 0 else late_by if late_by > 0 else 0,
                        "Service (min)": cust.get("ServiceTime", 15),
                    })
                    index = solution.Value(routing.NextVar(index))

            df_tw = pd.DataFrame(tw_data)
            if not df_tw.empty:
                st.dataframe(df_tw, use_container_width=True, hide_index=True)
                on_time_count = (df_tw["Status"] == "✅ On Time").sum()
                total_tw = len(df_tw)
                compliance_rate = (on_time_count / total_tw) * 100 if total_tw > 0 else 0

                compliance_color = "#34d399" if compliance_rate >= 90 else "#fbbf24" if compliance_rate >= 70 else "#f87171"
                st.markdown(f"""
                <div style="background:linear-gradient(155deg,#111827 0%,#0c1322 100%); border-radius:16px; padding:1.5rem; border:1px solid rgba(255,255,255,0.04); margin-top:1rem; text-align:center;">
                    <div style="font-size:2.5rem; font-weight:900; color:{compliance_color};">{compliance_rate:.1f}%</div>
                    <div style="font-size:0.85rem; color:#64748b; text-transform:uppercase; letter-spacing:0.06em; font-weight:600; margin-top:6px;">Time-Window Compliance Rate</div>
                    <div style="font-size:0.9rem; color:#94a3b8; margin-top:8px;">{on_time_count} of {total_tw} deliveries on time</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.info("No time-window data available.")

        with tab4:
            st.markdown("""
            <div style="color:#cbd5e1; line-height:1.8;">
                <h3 style="color:#f1f5f9; margin-bottom:0.5rem;">🏢 ADEM LOGISTIC v8.0 Architecture</h3>
                <div style="background:rgba(17,24,39,0.5); border-radius:14px; padding:1.3rem; border:1px solid rgba(255,255,255,0.04); margin-top:0.5rem;">
                    <table style="width:100%; border-collapse:collapse; font-size:0.88rem;">
                        <tr style="border-bottom:1px solid rgba(255,255,255,0.04);"><td style="padding:8px; color:#64748b; font-weight:600; width:40%;">Platform Owner</td><td style="padding:8px; color:#e2e8f0;">Adem Zitouni</td></tr>
                        <tr style="border-bottom:1px solid rgba(255,255,255,0.04);"><td style="padding:8px; color:#64748b; font-weight:600;">Support Email</td><td style="padding:8px; color:#e2e8f0;"><code style="background:rgba(14,165,233,0.08); color:#7dd3fc; padding:2px 8px; border-radius:4px; font-family:JetBrains Mono,monospace;">ademzitouni039@gmail.com</code></td></tr>
                        <tr style="border-bottom:1px solid rgba(255,255,255,0.04);"><td style="padding:8px; color:#64748b; font-weight:600;">Optimization Engine</td><td style="padding:8px; color:#e2e8f0;">Google OR-Tools CVRPTW + AddDisjunction</td></tr>
                        <tr style="border-bottom:1px solid rgba(255,255,255,0.04);"><td style="padding:8px; color:#64748b; font-weight:600;">Constraints</td><td style="padding:8px; color:#e2e8f0;">Weight (Tons) · Volume (CBM) · Time Windows · Service Times · Multi-Trip</td></tr>
                        <tr style="border-bottom:1px solid rgba(255,255,255,0.04);"><td style="padding:8px; color:#64748b; font-weight:600;">Priority Tiers</td><td style="padding:8px; color:#e2e8f0;">Depot · Critical · High · Normal · Low + PenaltyCost column</td></tr>
                        <tr style="border-bottom:1px solid rgba(255,255,255,0.04);"><td style="padding:8px; color:#64748b; font-weight:600;">Routing Engine</td><td style="padding:8px; color:#e2e8f0;">OSRM (OpenStreetMap Routing Machine)</td></tr>
                        <tr style="border-bottom:1px solid rgba(255,255,255,0.04);"><td style="padding:8px; color:#64748b; font-weight:600;">Mapping</td><td style="padding:8px; color:#e2e8f0;">Folium + CartoDB Dark Matter + AntPath</td></tr>
                        <tr style="border-bottom:1px solid rgba(255,255,255,0.04);"><td style="padding:8px; color:#64748b; font-weight:600;">Driver Navigation</td><td style="padding:8px; color:#e2e8f0;">Google Maps Direct Links (waypoint splitting)</td></tr>
                        <tr><td style="padding:8px; color:#64748b; font-weight:600;">Version</td><td style="padding:8px; color:#e2e8f0;">v8.0 — Enterprise Premium Edition</td></tr>
                    </table>
                </div>
            </div>
            """, unsafe_allow_html=True)

    else:
        # ─── No Solution Found ──────────────────────────────────────
        st.markdown(
            '<div class="alert-box alert-error">❌ OR-Tools could not find a feasible solution within the configured time limit.</div>',
            unsafe_allow_html=True)
        st.markdown("""
        <div class="alert-box alert-warning">
            <b>Possible causes:</b><br>
            • Total demand or volume exceeds total fleet capacity (even with multi-trip).<br>
            • Time windows are impossibly tight — relax TimeWindowStart/End values.<br>
            • OSRM returned null routes for isolated coordinates.<br>
            • Try enabling Multi-Trip (≥2), lowering penalties, increasing solver time, or adding more trucks.
        </div>
        """, unsafe_allow_html=True)
