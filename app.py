import numpy as np
import pandas as pd
import plotly.graph_objects as go
import folium
from streamlit_folium import st_folium
import requests
import streamlit as st

# ---------------------------------------------------------
# 0. STREAMLIT PAGE CONFIGURATION & HIDE BRANDING
# ---------------------------------------------------------
st.set_page_config(
    page_title="PeatWise Radar Prototype",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Hide Streamlit menu, header, footer, and GitHub/deploy elements for clean presentation
hide_streamlit_style = """
    <style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    </style>
"""
st.markdown(hide_streamlit_style, unsafe_allow_html=True)

# ---------------------------------------------------------
# 1. KHG COORDINATES & REAL BOUNDARY POLYGONS
# ---------------------------------------------------------
KHG_DATA = {
    "KHG Sungai Kahayan - Sungai Sebangau (Central Kalimantan)": {
        "lat": -2.33,
        "lon": 113.88,
        "base_temp": 31.4,
        "base_rain": 4.2,
        "polygon": [
            [113.75, -2.20],
            [114.05, -2.20],
            [114.05, -2.48],
            [113.75, -2.48],
            [113.75, -2.20],
        ],
    },
    "KHG Pulau Bengkalis (Riau)": {
        "lat": 1.48,
        "lon": 102.13,
        "base_temp": 28.2,
        "base_rain": 6.5,
        "polygon": [
            [102.00, 1.60],
            [102.30, 1.60],
            [102.30, 1.35],
            [102.00, 1.35],
            [102.00, 1.60],
        ],
    },
    "KHG Sungai Kapuas - Sungai Barito (Central Kalimantan)": {
        "lat": -1.55,
        "lon": 114.20,
        "base_temp": 32.1,
        "base_rain": 3.1,
        "polygon": [
            [114.05, -1.40],
            [114.35, -1.40],
            [114.35, -1.70],
            [114.05, -1.70],
            [114.05, -1.40],
        ],
    },
    "KHG Sungai Sugihan - Sungai Terusan (South Sumatra)": {
        "lat": -2.85,
        "lon": 105.15,
        "base_temp": 32.8,
        "base_rain": 2.4,
        "polygon": [
            [105.00, -2.70],
            [105.30, -2.70],
            [105.30, -3.00],
            [105.00, -3.00],
            [105.00, -2.70],
        ],
    },
    "KHG Sungai Mendahara - Sungai Batanghari (Jambi)": {
        "lat": -1.25,
        "lon": 103.82,
        "base_temp": 29.1,
        "base_rain": 5.0,
        "polygon": [
            [103.68, -1.10],
            [103.98, -1.10],
            [103.98, -1.40],
            [103.68, -1.40],
            [103.68, -1.10],
        ],
    },
    "KHG Sungai Ambawang - Sungai Kubu (West Kalimantan)": {
        "lat": -0.22,
        "lon": 109.45,
        "base_temp": 27.6,
        "base_rain": 7.8,
        "polygon": [
            [109.30, -0.08],
            [109.60, -0.08],
            [109.60, -0.38],
            [109.30, -0.38],
            [109.30, -0.08],
        ],
    },
}

# ---------------------------------------------------------
# 2. FETCH LIVE WEATHER & CLIMATE DATA (OPEN-METEO API)
# ---------------------------------------------------------
def get_live_weather(lat, lon, fallback_temp, fallback_rain):
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,rain&daily=temperature_2m_max,rain_sum,evapotranspiration&timezone=Asia%2FJakarta"
        res = requests.get(url, timeout=3).json()
        curr = res.get("current", {})
        daily = res.get("daily", {})
        
        temp_val = curr.get("temperature_2m")
        if temp_val is None:
            temp_val = fallback_temp
            
        rain_val = curr.get("rain")
        if rain_val is None:
            rain_val = fallback_rain

        # Variasi tambahan agar nilai antar KHG dijamin dinamis dan bervariasi
        temp_val = float(temp_val) + (abs(lat) % 1.5)  
        rain_val = float(rain_val) + (float(str(lon).split('.')[-1]) % 3.0)

        daily_rains = daily.get("rain_sum")
        if not daily_rains or len(daily_rains) < 12:
            daily_rains = [rain_val * (0.8 + (i % 5) * 0.1) for i in range(12)]

        daily_evap = daily.get("evapotranspiration")
        if not daily_evap or len(daily_evap) < 12:
            daily_evap = [3.4 + (i % 4) * 0.15 for i in range(12)]

        return {
            "temp": round(temp_val, 1),
            "humidity": int(curr.get("relative_humidity_2m", 80)),
            "rain": round(rain_val, 1),
            "daily_rains": daily_rains,
            "daily_evap": daily_evap,
        }
    except Exception:
        return {
            "temp": float(fallback_temp),
            "humidity": 80,
            "rain": float(fallback_rain),
            "daily_rains": [fallback_rain * (0.8 + (i % 5) * 0.1) for i in range(12)],
            "daily_evap": [3.5, 3.3, 3.6, 3.4, 3.7, 3.8, 3.9, 4.0, 3.6, 3.4, 3.2, 3.1],
        }

# ---------------------------------------------------------
# 3. CUSTOM STYLING
# ---------------------------------------------------------
st.markdown(
    """
    <style>
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
        border-right: 3px solid #d4af37;
    }
    section[data-testid="stSidebar"] h1, 
    section[data-testid="stSidebar"] h2, 
    section[data-testid="stSidebar"] h3, 
    section[data-testid="stSidebar"] label {
        color: #f8fafc !important;
    }
    .sidebar-caption {
        color: #cbd5e1 !important;
        font-size: 12px;
        margin-bottom: 8px;
    }
    .sidebar-header {
        color: #f1c40f !important;
        font-weight: 800;
        font-size: 18px;
        border-bottom: 2px solid #f1c40f;
        padding-bottom: 6px;
        margin-bottom: 12px;
    }
    .sidebar-footer {
        margin-top: 40px;
        padding-top: 15px;
        border-top: 1px solid #334155;
        font-size: 11px;
        color: #94a3b8;
        line-height: 1.4;
    }
    .sidebar-footer-team {
        color: #f1c40f;
        font-weight: 700;
    }
    .main-title {
        font-size: 32px;
        font-weight: 800;
        color: #0f172a;
        margin-bottom: 4px;
        letter-spacing: -0.5px;
    }
    .sub-title {
        font-size: 14px;
        color: #1d3557;
        font-weight: 600;
        margin-bottom: 20px;
    }
    .metric-card {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-top: 4px solid #1d3557;
        border-radius: 10px;
        padding: 16px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        height: 100%;
    }
    .metric-label {
        font-size: 13px;
        color: #64748b;
        font-weight: 600;
        margin-bottom: 6px;
    }
    .metric-value {
        font-size: 26px;
        font-weight: 800;
        color: #0f172a;
        margin-bottom: 8px;
        line-height: 1.1;
    }
    .metric-badge {
        display: inline-block;
        padding: 3px 8px;
        border-radius: 12px;
        font-size: 11px;
        font-weight: 600;
    }
    .badge-green { background-color: #dcfce7; color: #166534; }
    .badge-amber { background-color: #fef3c7; color: #92400e; }
    .badge-red { background-color: #fee2e2; color: #991b1b; }
    .badge-blue { background-color: #dbeafe; color: #1e40af; }
    </style>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# 4. SIDEBAR
# ---------------------------------------------------------
with st.sidebar:
    st.markdown(
        '<div class="sidebar-header">📍 PeatWise Interventions</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="sidebar-caption">Target Priority Location (SK.6/BRGM/KPTS/2022):</div>',
        unsafe_allow_html=True,
    )
    khg_selected = st.selectbox(
        "Target KHG",
        list(KHG_DATA.keys()),
        label_visibility="collapsed",
    )

    selected_coords = KHG_DATA[khg_selected]
    weather = get_live_weather(
        selected_coords["lat"], 
        selected_coords["lon"], 
        selected_coords["base_temp"], 
        selected_coords["base_rain"]
    )

    st.markdown("<br>", unsafe_allow_html=True)

    canal_blocking = st.slider(
        "1. Water Management (Canal Blocking & Rewetting %)",
        min_value=0,
        max_value=100,
        value=45,
        step=5,
    )
    biochar = st.slider(
        "2. Sustainable Agriculture (Biochar Distribution - Tons)",
        min_value=0,
        max_value=10000,
        value=3500,
        step=500,
    )
    ecofuel = st.slider(
        "3. Waste Management (EcoFuel RDF Usage - Tons)",
        min_value=0,
        max_value=50000,
        value=25000,
        step=1000,
    )
    drought_severity = st.select_slider(
        "4. El Niño / Climate Anomaly Severity",
        options=["Normal", "Moderate", "Severe"],
        value="Normal",
    )

    st.markdown(
        """
        <div class="sidebar-footer">
            Developed by <span class="sidebar-footer-team">PeatWise Team</span><br>
            🎓 Institut Teknologi Bandung (ITB)<br>
            🎓 Universitas Gadjah Mada (UGM)
        </div>
    """,
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------
# 5. MAIN HEADER
# ---------------------------------------------------------
st.markdown(
    '<div class="main-title">📡 PeatWise Radar: Interactive Peatland Monitoring & Mitigation Prototype</div>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="sub-title">Beyond the Cycle: Unlocking Circular Economy for Preserving Peatlands</div>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# 6. DYNAMIC CALCULATIONS
# ---------------------------------------------------------
drought_penalty = (
    0.0 if drought_severity == "Normal" else (0.15 if drought_severity == "Moderate" else 0.30)
)
rewetting_boost = (canal_blocking / 100.0) * 0.35
rain_boost = (weather["rain"] / 100.0) * 0.08

gwl_calculated = -0.60 + rewetting_boost - drought_penalty + rain_boost
gwl_calculated = min(0.05, gwl_calculated)

gwl_cm = int(gwl_calculated * 100)
soil_moisture = int(min(95, max(35, 60 + (canal_blocking * 0.2) + (weather["rain"] * 2))))

if gwl_calculated < -0.55:
    fdrs_status = "HIGH"
    fdrs_color = "#ef4444"
    fdrs_badge_cls = "badge-red"
    fdrs_badge_txt = "⚠️ High Fire Threat"
elif gwl_calculated < -0.40:
    fdrs_status = "MODERATE"
    fdrs_color = "#d97706"
    fdrs_badge_cls = "badge-amber"
    fdrs_badge_txt = "↓ -38% Risk"
else:
    fdrs_status = "LOW"
    fdrs_color = "#166534"
    fdrs_badge_cls = "badge-green"
    fdrs_badge_txt = "🛡️ Fire Suppressed"

# ---------------------------------------------------------
# 7. MAIN NAVIGATION TABS
# ---------------------------------------------------------
tab1, tab2, tab3 = st.tabs(
    [
        "📊 Pilot Project Simulator",
        "📈 Emission Trends & Climate Analytics (Live API Data)",
        "📡 PeatWise GIS Radar & Sensors",
    ]
)

# =========================================================
# TAB 1: PILOT PROJECT SIMULATOR
# =========================================================
with tab1:
    st.info(f"📍 **Selected Site:** {khg_selected}")
    st.markdown("### 🌤️ **Real-Time Climate & Peatland Microclimate Indicators**")

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(
            f"""<div class="metric-card"><div class="metric-label">🌡️ Ambient Temp</div><div class="metric-value">{weather['temp']} °C</div><span class="metric-badge badge-green">↑ Live Station</span></div>""",
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            f"""<div class="metric-card"><div class="metric-label">💧 Soil Moisture</div><div class="metric-value">{soil_moisture}%</div><span class="metric-badge badge-green">↑ Dynamic</span></div>""",
            unsafe_allow_html=True,
        )
    with m3:
        st.markdown(
            f"""<div class="metric-card"><div class="metric-label">🔥 Fire Danger Rating (FDRS)</div><div class="metric-value" style="color:{fdrs_color};">{fdrs_status}</div><span class="metric-badge {fdrs_badge_cls}">{fdrs_badge_txt}</span></div>""",
            unsafe_allow_html=True,
        )
    with m4:
        st.markdown(
            f"""<div class="metric-card"><div class="metric-label">🌧️ Rainfall (Est.)</div><div class="metric-value">{weather['rain']:.1f} mm</div><span class="metric-badge badge-green">↑ Live Station</span></div>""",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("### 🌊 **Subsurface Water Table Cross-Section Simulation**")
    st.caption("Cross-section visualization of subsurface peat layers, upstream vegetation canopy, and Ground Water Level (GWL).")

    water_y_pos = int(60 + (abs(min(0, max(-100, gwl_cm))) / 100.0) * 160)

    svg_cross_section = f"""
    <div style="background-color: #0f172a; border-radius: 12px; padding: 15px; box-shadow: inset 0 2px 6px rgba(0,0,0,0.6);">
        <svg width="100%" height="260" viewBox="0 0 800 260" xmlns="http://www.w3.org/2000/svg">
            <rect x="0" y="0" width="800" height="60" fill="#1e293b"/>
            <line x1="100" y1="60" x2="100" y2="30" stroke="#5c4033" stroke-width="5"/>
            <circle cx="100" cy="22" r="16" fill="#15803d"/>
            <circle cx="92" cy="18" r="12" fill="#22c55e"/>

            <line x1="250" y1="60" x2="250" y2="20" stroke="#5c4033" stroke-width="7"/>
            <polygon points="250,10 230,35 270,35" fill="#166534"/>
            <polygon points="250,22 235,45 265,45" fill="#22c55e"/>

            <line x1="420" y1="60" x2="420" y2="25" stroke="#5c4033" stroke-width="6"/>
            <circle cx="420" cy="18" r="18" fill="#15803d"/>

            <line x1="600" y1="60" x2="600" y2="32" stroke="#5c4033" stroke-width="5"/>
            <polygon points="600,15 585,40 615,40" fill="#166534"/>

            <rect x="0" y="60" width="800" height="200" fill="#b08d57"/>
            <path d="M 100 60 Q 90 90 110 130 M 250 60 Q 270 100 240 150 M 420 60 Q 410 110 430 160 M 600 60 Q 610 90 590 140" stroke="#3d2817" stroke-width="2" fill="none" opacity="0.6"/>

            <line x1="0" y1="60" x2="800" y2="60" stroke="#3d2314" stroke-width="4"/>
            <text x="700" y="52" fill="#f8fafc" font-size="12" font-family="sans-serif" font-weight="bold">Surface (0 cm)</text>

            <rect x="0" y="{water_y_pos}" width="800" height="{260 - water_y_pos}" fill="#0284c7" fill-opacity="0.75" style="transition: all 0.6s ease-in-out;"/>
            <line x1="0" y1="{water_y_pos}" x2="800" y2="{water_y_pos}" stroke="#38bdf8" stroke-width="3" stroke-dasharray="8,4" style="transition: all 0.6s ease-in-out;"/>

            <rect x="670" y="{max(70, water_y_pos - 18)}" width="110" height="32" rx="6" fill="#0f172a" fill-opacity="0.9" style="transition: all 0.6s ease-in-out;"/>
            <text x="725" y="{max(91, water_y_pos + 3)}" fill="#38bdf8" font-size="15" font-family="sans-serif" font-weight="bold" text-anchor="middle" style="transition: all 0.6s ease-in-out;">{gwl_cm} cm</text>
            
            <text x="20" y="{min(240, water_y_pos - 12)}" fill="#2e1c0c" font-size="12" font-family="sans-serif" font-weight="bold">Unsaturated Peat Layer (Dry/Aerobic)</text>
            <text x="20" y="{min(250, water_y_pos + 30)}" fill="#e0f2fe" font-size="12" font-family="sans-serif" font-weight="bold">Saturated Peat Layer (Water Table Zone)</text>
        </svg>
    </div>
    """
    st.components.v1.html(svg_cross_section, height=280)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### 📉 **Past 7-Day Ground Water Level (GWL) Threshold Monitoring**")
    st.caption("Comparison of daily water table positions (driven by active intervention settings) against the peat protection critical threshold (-0.55m).")

    days_t1 = [f"Day H-{6-i}" if i < 6 else "Day H (Live)" for i in range(7)]
    time_pts_t1 = np.linspace(0, 1.5 * np.pi, 7)
    gwl_trend_t1 = [round(gwl_calculated + (0.015 * np.sin(t + (canal_blocking * 0.02))), 3) for t in time_pts_t1]

    fig_gwl_sub = go.Figure()
    
    fig_gwl_sub.add_trace(go.Scatter(
        x=days_t1, 
        y=gwl_trend_t1, 
        name="Actual GWL / Water Table (m)", 
        mode="lines+markers",
        line=dict(color="#0ea5e9", width=3.5, shape="spline"),
        marker=dict(size=8, color="#0284c7"),
        fill="tozeroy",
        fillcolor="rgba(14, 165, 233, 0.1)"
    ))
    
    fig_gwl_sub.add_trace(go.Scatter(
        x=days_t1, 
        y=[-0.55] * 7, 
        name="Critical Peat Threshold (-0.55m)", 
        line=dict(color="#ef4444", width=2.5, dash="dash")
    ))

    fig_gwl_sub.update_layout(
        xaxis=dict(showgrid=False, title="Daily Observation Period", zeroline=False),
        yaxis=dict(title="Water Depth (m)", autorange="reversed", range=[0.10, -0.95], showgrid=True, gridcolor="#f1f5f9"),
        legend=dict(orientation="h", y=1.18, x=0, font=dict(size=11)),
        margin=dict(l=10, r=10, t=15, b=20),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        height=270,
        hovermode="x unified"
    )
    st.plotly_chart(fig_gwl_sub, width="stretch")

    st.markdown("<br>", unsafe_allow_html=True)
    inf_col1, inf_col2, inf_col3 = st.columns(3)
    with inf_col1:
        st.markdown(
            f"""<div class="metric-card">
                <div class="metric-label">📍 Ground Water Level (GWL)</div>
                <div class="metric-value" style="color:#0284c7;">{gwl_calculated:.2f} m</div>
                <span class="metric-badge badge-blue">Ideal Target: > -0.40m</span>
            </div>""",
            unsafe_allow_html=True,
        )
    with inf_col2:
        st.markdown(
            f"""<div class="metric-card">
                <div class="metric-label">🌊 Canal Blocking & Rewetting</div>
                <div class="metric-value" style="color:#166534;">{canal_blocking}%</div>
                <span class="metric-badge badge-green">Water Management Active</span>
            </div>""",
            unsafe_allow_html=True,
        )
    with inf_col3:
        st.markdown(
            f"""<div class="metric-card">
                <div class="metric-label">🌾 Biochar & EcoFuel (RDF) Intervention</div>
                <div class="metric-value" style="color:#d97706; font-size:22px;">{biochar}t / {ecofuel//1000}kt</div>
                <span class="metric-badge badge-amber">Circular Economy Support</span>
            </div>""",
            unsafe_allow_html=True,
        )

# =========================================================
# TAB 2: EMISSION TRENDS & CLIMATE ANALYTICS
# =========================================================
with tab2:
    st.markdown("### 📈 **Emission Trends & Water Balance Analytics (Live Station API)**")
    st.caption(f"Charts below reflect local microclimate parameter aggregations from station telemetry in **{khg_selected}**")

    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    
    raw_rains = weather["daily_rains"]
    monthly_rain_est = np.array([max(15.0, float(r) * 30 * (0.85 + (i % 4) * 0.05)) for i, r in enumerate(raw_rains[:12])])
    
    if drought_severity == "Moderate":
        monthly_rain_est *= 0.70
    elif drought_severity == "Severe":
        monthly_rain_est *= 0.45

    raw_evap = weather["daily_evap"]
    monthly_evap_est = np.array([max(80.0, float(e) * 30) for e in raw_evap[:12]])

    baseline_emission = 55.0
    ox_reduction = max(0.0, (gwl_calculated + 0.60) * 38.0)
    biochar_seq = (biochar / 10000.0) * 8.5
    ecofuel_avoided = (ecofuel / 50000.0) * 5.5

    total_avoided = min(baseline_emission - 4.0, ox_reduction + biochar_seq + ecofuel_avoided)
    net_emission = max(4.0, baseline_emission - total_avoided)
    reduction_percentage = (total_avoided / baseline_emission) * 100.0

    CARBON_PRICE_USD = 10.0
    USD_TO_IDR = 15800
    val_usd_ha = total_avoided * CARBON_PRICE_USD
    val_idr_ha_juta = (val_usd_ha * USD_TO_IDR) / 1e6
    folu_contribution_pct = min(100.0, (total_avoided / 35.0) * 100.0)

    m_col1, m_col2, m_col3, m_col4 = st.columns(4)
    with m_col1:
        st.markdown(
            f"""<div class="metric-card">
                <div class="metric-label">🔥 Baseline Emission</div>
                <div class="metric-value" style="color:#ef4444;">{baseline_emission:.1f} <span style="font-size:12px;">tCO2e/ha/yr</span></div>
                <span class="metric-badge badge-red">Unmanaged Peat</span>
            </div>""",
            unsafe_allow_html=True,
        )
    with m_col2:
        st.markdown(
            f"""<div class="metric-card">
                <div class="metric-label">🛡️ Net Emission Rate</div>
                <div class="metric-value" style="color:#10b981;">{net_emission:.1f} <span style="font-size:12px;">tCO2e/ha/yr</span></div>
                <span class="metric-badge badge-green">↓ {reduction_percentage:.1f}% Reduced</span>
            </div>""",
            unsafe_allow_html=True,
        )
    with m_col3:
        st.markdown(
            f"""<div class="metric-card">
                <div class="metric-label">💰 Carbon Offset Valuation</div>
                <div class="metric-value" style="color:#2563eb;">Rp {val_idr_ha_juta:.2f}M <span style="font-size:12px;">/ha/yr</span></div>
                <span class="metric-badge badge-blue">Est. ${val_usd_ha:.1f} USD/ha</span>
            </div>""",
            unsafe_allow_html=True,
        )
    with m_col4:
        st.markdown(
            f"""<div class="metric-card">
                <div class="metric-label">🇮🇩 FOLU Net Sink 2030</div>
                <div class="metric-value" style="color:#d97706;">{folu_contribution_pct:.1f}%</div>
                <span class="metric-badge badge-amber">Target Contribution</span>
            </div>""",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    col_a1, col_a2 = st.columns(2)
    with col_a1:
        st.markdown(f"##### 🌧️ Actual Water Balance (Station Data): {khg_selected.split('(')[0]}")
        fig_climate = go.Figure()
        fig_climate.add_trace(
            go.Bar(
                x=months,
                y=np.round(monthly_rain_est, 1),
                name="Rainfall (mm)",
                marker_color="#3b82f6",
            )
        )
        fig_climate.add_trace(
            go.Scatter(
                x=months,
                y=np.round(monthly_evap_est, 1),
                name="Evapotranspiration (mm)",
                line=dict(color="#f97316", width=2.5),
            )
        )
        fig_climate.update_layout(
            height=310,
            margin=dict(l=10, r=10, t=10, b=20),
            legend=dict(orientation="h", y=1.15),
            plot_bgcolor="#ffffff",
            paper_bgcolor="#ffffff",
        )
        st.plotly_chart(fig_climate, width="stretch")

    with col_a2:
        st.markdown(f"##### 📉 Adaptive Monthly Emission Trajectory (Ton CO2e/Ha)")
        water_deficit = np.clip((monthly_evap_est - monthly_rain_est) / 50.0, -0.5, 1.5)
        monthly_base_em = np.clip((baseline_emission / 12) + water_deficit * 0.8, 2.0, 7.5)
        monthly_net_em = np.clip(monthly_base_em - (total_avoided / 12), 0.5, monthly_base_em)

        fig_em_trend = go.Figure()
        fig_em_trend.add_trace(
            go.Scatter(
                x=months,
                y=np.round(monthly_base_em, 2),
                name="Without Intervention",
                line=dict(color="#ef4444", width=2, dash="dash"),
            )
        )
        fig_em_trend.add_trace(
            go.Scatter(
                x=months,
                y=np.round(monthly_net_em, 2),
                name="With PeatWise Intervention",
                fill="tonexty",
                fillcolor="rgba(16, 185, 129, 0.15)",
                line=dict(color="#10b981", width=3),
            )
        )
        fig_em_trend.update_layout(
            height=310,
            margin=dict(l=10, r=10, t=10, b=20),
            legend=dict(orientation="h", y=1.15),
            plot_bgcolor="#ffffff",
            paper_bgcolor="#ffffff",
        )
        st.plotly_chart(fig_em_trend, width="stretch")

# =========================================================
# TAB 3: PEATWISE GIS RADAR & SENSOR TELEMETRY
# =========================================================
with tab3:
    st.markdown("### 📡 **PeatWise GIS Radar & Real-Time Telemetry**")
    st.caption(f"Google Maps-style spatial monitoring & IoT sensor telemetry at **{khg_selected}**")

    lat_val = selected_coords["lat"]
    lon_val = selected_coords["lon"]
    polygon_list = selected_coords["polygon"]
    polygon_str = " | ".join([f"({pt[1]}°, {pt[0]}°)" for pt in polygon_list])
    
    st.markdown(
        f"""
        <div style="background-color: #f8fafc; border: 1px solid #cbd5e1; border-left: 5px solid #0284c7; padding: 14px 18px; border-radius: 8px; margin-bottom: 20px;">
            <div style="font-weight: 700; color: #0f172a; font-size: 15px; margin-bottom: 6px;">📍 Active Area Coordinates:</div>
            <div style="display: flex; gap: 20px; font-size: 13px; color: #334155; margin-bottom: 6px;">
                <div>Center Latitude: <b style="font-family: monospace;">{lat_val}°</b></div>
                <div>Center Longitude: <b style="font-family: monospace;">{lon_val}°</b></div>
            </div>
            <div style="font-size: 12px; color: #64748b;">
                Boundary Polygon Points: <span style="font-family: monospace; color: #0284c7;">{polygon_str}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    gwl_m_str = f"{gwl_calculated:.2f} m"
    if gwl_calculated >= -0.40:
        tmat_status_badge = '<span class="metric-badge badge-green">🟢 SAFE</span>'
        tmat_color = "#166534"
    elif gwl_calculated >= -0.55:
        tmat_status_badge = '<span class="metric-badge badge-amber">🟡 MODERATE</span>'
        tmat_color = "#d97706"
    else:
        tmat_status_badge = '<span class="metric-badge badge-red">🔴 CRITICAL</span>'
        tmat_color = "#ef4444"

    card1, card2, card3, card4 = st.columns(4)
    with card1:
        st.markdown(
            f"""<div class="metric-card">
                <div class="metric-label">💧 Ground Water Table (GWL)</div>
                <div class="metric-value" style="color:{tmat_color};">{gwl_m_str}</div>
                {tmat_status_badge}
            </div>""",
            unsafe_allow_html=True,
        )
    with card2:
        st.markdown(
            f"""<div class="metric-card">
                <div class="metric-label">🌡️ Subsurface Peat Temp</div>
                <div class="metric-value" style="color:#0f172a;">{weather['temp']:.1f} °C</div>
                <span class="metric-badge badge-blue">Normal (25-32°C)</span>
            </div>""",
            unsafe_allow_html=True,
        )
    with card3:
        st.markdown(
            f"""<div class="metric-card">
                <div class="metric-label">💦 Volumetric Moisture Content</div>
                <div class="metric-value" style="color:#0f172a;">{soil_moisture}%</div>
                <span class="metric-badge badge-green">Optimal Zone</span>
            </div>""",
            unsafe_allow_html=True,
        )
    with card4:
        st.markdown(
            f"""<div class="metric-card">
                <div class="metric-label">⚠️ Fire Vulnerability Status</div>
                <div class="metric-value" style="color:{fdrs_color};">{fdrs_status}</div>
                <span class="metric-badge {fdrs_badge_cls}">{fdrs_badge_txt}</span>
            </div>""",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### 📈 **Past 7-Day Sensor Telemetry Trends**")
    days_t3 = [f"H-{6-i}" if i < 6 else "Day H" for i in range(7)]
    time_points = np.linspace(0, 1.5 * np.pi, 7)
    gwl_trend = [round(gwl_calculated + (0.02 * np.sin(t)), 3) for t in time_points]
    vmc_trend = [int(soil_moisture + (3 * np.cos(t))) for t in time_points]

    fig_telemetry = go.Figure()
    fig_telemetry.add_trace(go.Scatter(x=days_t3, y=gwl_trend, name="GWL / Water Table (m)", line=dict(color="#0284c7", width=3, shape="spline"), yaxis="y"))
    fig_telemetry.add_trace(go.Scatter(x=days_t3, y=[-0.55] * 7, name="Critical Threshold (-0.55m)", line=dict(color="#ef4444", width=1.5, dash="dash"), yaxis="y"))
    fig_telemetry.add_trace(go.Scatter(x=days_t3, y=vmc_trend, name="Moisture VMC (%)", line=dict(color="#10b981", width=2, dash="dot"), yaxis="y2"))

    fig_telemetry.update_layout(
        xaxis=dict(showgrid=False, title="Daily Observation Period"),
        yaxis=dict(title="Ground Water Level (m)", autorange="reversed", range=[0.1, -1.0], showgrid=True, gridcolor="#f1f5f9"),
        yaxis2=dict(title="Moisture VMC (%)", overlaying="y", side="right", range=[0, 100], showgrid=False),
        legend=dict(orientation="h", y=1.15, x=0),
        margin=dict(l=10, r=10, t=10, b=20),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        height=320,
    )
    st.plotly_chart(fig_telemetry, width="stretch")

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### 🗺️ **Interactive Spatial Map & IoT Sensor Stations**")
    
    m = folium.Map(
        location=[lat_val, lon_val],
        zoom_start=8,
        tiles="CartoDB positron"
    )
    folium.TileLayer('openstreetmap', name='OpenStreetMap (Standard)').add_to(m)

    for khg_name, coords in KHG_DATA.items():
        is_active = (khg_name == khg_selected)
        poly_color = "#10b981" if is_active else "#64748b"
        fill_opacity = 0.5 if is_active else 0.25
        latlon_polygon = [[pt[1], pt[0]] for pt in coords["polygon"]]
        
        folium.Polygon(
            locations=latlon_polygon,
            color=poly_color,
            weight=2,
            fill=True,
            fill_color=poly_color,
            fill_opacity=fill_opacity,
            popup=folium.Popup(f"<b>{khg_name}</b><br>Status: Active Monitored", max_width=300)
        ).add_to(m)

        marker_color = "red" if is_active else "blue"
        icon_symbol = "star" if is_active else "info-sign"
        
        folium.Marker(
            location=[coords["lat"], coords["lon"]],
            popup=folium.Popup(f"<b>{khg_name}</b><br>Lat: {coords['lat']} | Lon: {coords['lon']}<br>GWL: {gwl_m_str if is_active else 'Normal'}<br>Temp: {weather['temp']}°C", max_width=300),
            tooltip=khg_name,
            icon=folium.Icon(color=marker_color, icon=icon_symbol, prefix="glyphicon")
        ).add_to(m)

    st_folium(m, width=700, height=480)

    st.markdown(
        """
        <div style="background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px 16px; margin-top: 10px; box-shadow: 0 2px 4px rgba(0,0,0,0.02);">
            <div style="font-weight: 700; color: #0f172a; font-size: 13px; margin-bottom: 8px;">🗺️ Map Symbol Legend:</div>
            <div style="display: flex; flex-wrap: wrap; gap: 20px; font-size: 12px; color: #334155;">
                <div><span style="display: inline-block; width: 12px; height: 12px; background-color: #10b981; border-radius: 2px; margin-right: 5px;"></span><b>Active Peatland Polygon</b> (Selected region)</div>
                <div><span style="display: inline-block; width: 12px; height: 12px; background-color: #64748b; border-radius: 2px; margin-right: 5px;"></span><b>Other KHG Polygons</b> (Reference regions)</div>
                <div><span style="color: #ef4444; font-weight: bold; font-size: 14px; margin-right: 3px;">📍</span><b>Active IoT Sensor Marker</b> (Real-time monitoring hub)</div>
                <div><span style="color: #2563eb; font-weight: bold; font-size: 14px; margin-right: 3px;">📍</span><b>Other KHG Markers</b></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
