import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Corrected EPC Interpretation Dashboard",
    layout="wide"
)

st.title("Corrected EPC Interpretation Dashboard")

st.write(
    """
    This Streamlit app combines the original diagnostic dashboard with a corrected
    EPC interpretation model. It compares absolute energy performance,
    area-normalized indicators, denominator effects, and fixed-reference-area
    corrected indicators before and after a retrofit intervention.
    """
)

st.warning(
    """
    This is a simplified supporting tool for thesis analysis. It does not replace
    official EPC/APE or TerMus BIM calculations. It is intended to support the
    interpretation of absolute, area-normalized, and corrected energy indicators.
    """
)

# =========================================================
# SIDEBAR INPUTS
# =========================================================

st.sidebar.header("Project Information")

project_name = st.sidebar.text_input(
    "Project name",
    value="Residential retrofit case study"
)

location = st.sidebar.text_input(
    "Location",
    value="Aosta / Valle d'Aosta"
)

st.sidebar.header("Geometry Inputs")

area_before = st.sidebar.number_input(
    "Floor area before intervention [m²]",
    min_value=1.0,
    value=137.49,
    step=0.01
)

area_after = st.sidebar.number_input(
    "Floor area after intervention [m²]",
    min_value=1.0,
    value=141.20,
    step=0.01
)

st.sidebar.header("Corrected EPC Reference Area")

ref_choice = st.sidebar.selectbox(
    "Reference area method",
    [
        "Before intervention (recommended)",
        "After intervention",
        "Average of before and after",
        "User-defined"
    ]
)

if ref_choice == "Before intervention (recommended)":
    A_ref = area_before
elif ref_choice == "After intervention":
    A_ref = area_after
elif ref_choice == "Average of before and after":
    A_ref = (area_before + area_after) / 2
else:
    A_ref = st.sidebar.number_input(
        "Reference area [m²]",
        min_value=1.0,
        value=140.0,
        step=0.01
    )

st.sidebar.header("Absolute Energy Inputs")

heating_before = st.sidebar.number_input(
    "Total heating demand before [kWh/year]",
    min_value=0.0,
    value=10197.0,
    step=100.0
)

heating_after = st.sidebar.number_input(
    "Total heating demand after [kWh/year]",
    min_value=0.0,
    value=3258.0,
    step=100.0
)

primary_before = st.sidebar.number_input(
    "Total primary energy before [kWh/year]",
    min_value=0.0,
    value=11749.0,
    step=100.0
)

primary_after = st.sidebar.number_input(
    "Total primary energy after [kWh/year]",
    min_value=0.0,
    value=5387.0,
    step=100.0
)

co2_before = st.sidebar.number_input(
    "Operational CO₂ emissions before [kgCO₂/year]",
    min_value=0.0,
    value=686.2,
    step=10.0
)

co2_after = st.sidebar.number_input(
    "Operational CO₂ emissions after [kgCO₂/year]",
    min_value=0.0,
    value=0.0,
    step=10.0
)

st.sidebar.header("Optional Official EPC Indicator")

st.sidebar.caption(
    "These values are optional official EPC/APE indicators. They are displayed separately from the corrected indicators calculated from absolute energy values."
)

epgl_before = st.sidebar.number_input(
    "EPgl,nren before [kWh/m²·year]",
    min_value=0.0,
    value=69.6675,
    step=0.1
)

epgl_after = st.sidebar.number_input(
    "EPgl,nren after [kWh/m²·year]",
    min_value=0.0,
    value=28.1696,
    step=0.1
)

# =========================================================
# HELPER FUNCTIONS
# =========================================================

def pct_change(before, after):
    """Returns percentage change from before to after."""
    if before == 0:
        return 0.0
    return (after - before) / before * 100


def pct_reduction(before, after):
    """Returns percentage reduction from before to after."""
    if before == 0:
        return 0.0
    return (before - after) / before * 100


def normalized(value, area):
    """Returns an area-normalized value."""
    if area == 0:
        return 0.0
    return value / area


def classify_effect(abs_reduction, norm_reduction, denominator_influence):
    """Classifies whether the apparent improvement is real or area-driven."""
    if abs_reduction > 5 and norm_reduction > 5 and abs(denominator_influence) < 5:
        return "Mainly real energy reduction"
    elif abs_reduction > 5 and norm_reduction > abs_reduction + 5:
        return "Real reduction + denominator effect"
    elif abs_reduction <= 5 and norm_reduction > 5:
        return "Mainly denominator effect"
    elif abs_reduction < 0 and norm_reduction > 0:
        return "Normalized improvement hides absolute increase"
    elif abs_reduction > 0 and norm_reduction < 0:
        return "Absolute improvement hidden by area decrease"
    else:
        return "Limited or unclear improvement"


def safe_ylim(values, multiplier=1.2):
    """Returns a safe upper y-axis limit for matplotlib bar charts."""
    maximum = max(values) if len(values) else 1
    if maximum <= 0:
        return 1
    return maximum * multiplier

# =========================================================
# CALCULATIONS
# =========================================================

area_change_pct = pct_change(area_before, area_after)

# Absolute reductions: true total energy/emission change
heating_abs_reduction_pct = pct_reduction(heating_before, heating_after)
primary_abs_reduction_pct = pct_reduction(primary_before, primary_after)
co2_abs_reduction_pct = pct_reduction(co2_before, co2_after)

# Classical area-normalized indicators using before area for before state
# and after area for after state
heating_norm_before = normalized(heating_before, area_before)
heating_norm_after = normalized(heating_after, area_after)

primary_norm_before = normalized(primary_before, area_before)
primary_norm_after = normalized(primary_after, area_after)

co2_norm_before = normalized(co2_before, area_before)
co2_norm_after = normalized(co2_after, area_after)

heating_norm_reduction_pct = pct_reduction(heating_norm_before, heating_norm_after)
primary_norm_reduction_pct = pct_reduction(primary_norm_before, primary_norm_after)
co2_norm_reduction_pct = pct_reduction(co2_norm_before, co2_norm_after)

epgl_reduction_pct = pct_reduction(epgl_before, epgl_after)

# Denominator-only scenario:
# What normalized value would appear if the absolute before value stayed constant,
# but only the denominator changed to the post-intervention area?
heating_denominator_only = normalized(heating_before, area_after)
primary_denominator_only = normalized(primary_before, area_after)
co2_denominator_only = normalized(co2_before, area_after)

heating_denominator_reduction_pct = pct_reduction(
    heating_norm_before,
    heating_denominator_only
)

primary_denominator_reduction_pct = pct_reduction(
    primary_norm_before,
    primary_denominator_only
)

co2_denominator_reduction_pct = pct_reduction(
    co2_norm_before,
    co2_denominator_only
)

# Influence of denominator on the classical normalized result
heating_denominator_influence = heating_norm_reduction_pct - heating_abs_reduction_pct
primary_denominator_influence = primary_norm_reduction_pct - primary_abs_reduction_pct
co2_denominator_influence = co2_norm_reduction_pct - co2_abs_reduction_pct

# Fixed-reference-area corrected indicators
# E_ref = E / A_ref
heating_ref_before = normalized(heating_before, A_ref)
heating_ref_after = normalized(heating_after, A_ref)

primary_ref_before = normalized(primary_before, A_ref)
primary_ref_after = normalized(primary_after, A_ref)

co2_ref_before = normalized(co2_before, A_ref)
co2_ref_after = normalized(co2_after, A_ref)

heating_ref_reduction_pct = pct_reduction(heating_ref_before, heating_ref_after)
primary_ref_reduction_pct = pct_reduction(primary_ref_before, primary_ref_after)
co2_ref_reduction_pct = pct_reduction(co2_ref_before, co2_ref_after)

# Corrected EPC indicator for the post-intervention state adjusted to reference area
# This is the post-intervention absolute energy divided by A_ref, instead of A_after.
ep_corr_primary_after = primary_ref_after
ep_corr_heating_after = heating_ref_after
ep_corr_co2_after = co2_ref_after

# Difference between classical EPC reduction and corrected fixed-area reduction
heating_epc_bias_points = heating_norm_reduction_pct - heating_ref_reduction_pct
primary_epc_bias_points = primary_norm_reduction_pct - primary_ref_reduction_pct
co2_epc_bias_points = co2_norm_reduction_pct - co2_ref_reduction_pct

# Automatic interpretations
heating_interpretation = classify_effect(
    heating_abs_reduction_pct,
    heating_norm_reduction_pct,
    heating_denominator_influence
)

primary_interpretation = classify_effect(
    primary_abs_reduction_pct,
    primary_norm_reduction_pct,
    primary_denominator_influence
)

co2_interpretation = classify_effect(
    co2_abs_reduction_pct,
    co2_norm_reduction_pct,
    co2_denominator_influence
)

# =========================================================
# DATAFRAMES
# =========================================================

absolute_df = pd.DataFrame(
    {
        "Indicator": [
            "Floor area",
            "Heating demand",
            "Primary energy demand",
            "Operational CO₂ emissions",
            "EPgl,nren"
        ],
        "Before": [
            area_before,
            heating_before,
            primary_before,
            co2_before,
            epgl_before
        ],
        "After": [
            area_after,
            heating_after,
            primary_after,
            co2_after,
            epgl_after
        ],
        "Absolute change": [
            area_after - area_before,
            heating_after - heating_before,
            primary_after - primary_before,
            co2_after - co2_before,
            epgl_after - epgl_before
        ],
        "Percentage reduction / change": [
            area_change_pct,
            heating_abs_reduction_pct,
            primary_abs_reduction_pct,
            co2_abs_reduction_pct,
            epgl_reduction_pct
        ],
        "Unit": [
            "m²",
            "kWh/year",
            "kWh/year",
            "kgCO₂/year",
            "kWh/m²·year"
        ]
    }
)

normalized_df = pd.DataFrame(
    {
        "Indicator": [
            "Heating demand intensity",
            "Primary energy intensity",
            "CO₂ intensity"
        ],
        "Before": [
            heating_norm_before,
            primary_norm_before,
            co2_norm_before
        ],
        "After": [
            heating_norm_after,
            primary_norm_after,
            co2_norm_after
        ],
        "Reduction [%]": [
            heating_norm_reduction_pct,
            primary_norm_reduction_pct,
            co2_norm_reduction_pct
        ],
        "Unit": [
            "kWh/m²·year",
            "kWh/m²·year",
            "kgCO₂/m²·year"
        ]
    }
)

denominator_df = pd.DataFrame(
    {
        "Indicator": [
            "Heating demand",
            "Primary energy demand",
            "Operational CO₂ emissions"
        ],
        "Absolute reduction [%]": [
            heating_abs_reduction_pct,
            primary_abs_reduction_pct,
            co2_abs_reduction_pct
        ],
        "Normalized reduction [%]": [
            heating_norm_reduction_pct,
            primary_norm_reduction_pct,
            co2_norm_reduction_pct
        ],
        "Denominator-only reduction if absolute value stayed constant [%]": [
            heating_denominator_reduction_pct,
            primary_denominator_reduction_pct,
            co2_denominator_reduction_pct
        ],
        "Estimated denominator influence [% points]": [
            heating_denominator_influence,
            primary_denominator_influence,
            co2_denominator_influence
        ],
        "Interpretation": [
            heating_interpretation,
            primary_interpretation,
            co2_interpretation
        ]
    }
)

corrected_df = pd.DataFrame(
    {
        "Indicator": [
            "Heating demand",
            "Primary energy demand",
            "Operational CO₂ emissions"
        ],
        "Classical before": [
            heating_norm_before,
            primary_norm_before,
            co2_norm_before
        ],
        "Classical after": [
            heating_norm_after,
            primary_norm_after,
            co2_norm_after
        ],
        "Fixed-area before": [
            heating_ref_before,
            primary_ref_before,
            co2_ref_before
        ],
        "Fixed-area after / corrected indicator": [
            heating_ref_after,
            primary_ref_after,
            co2_ref_after
        ],
        "Absolute reduction [%]": [
            heating_abs_reduction_pct,
            primary_abs_reduction_pct,
            co2_abs_reduction_pct
        ],
        "Classical normalized reduction [%]": [
            heating_norm_reduction_pct,
            primary_norm_reduction_pct,
            co2_norm_reduction_pct
        ],
        "Fixed-area corrected reduction [%]": [
            heating_ref_reduction_pct,
            primary_ref_reduction_pct,
            co2_ref_reduction_pct
        ],
        "Estimated EPC bias [% points]": [
            heating_epc_bias_points,
            primary_epc_bias_points,
            co2_epc_bias_points
        ],
        "Unit": [
            "kWh/m²·year",
            "kWh/m²·year",
            "kgCO₂/m²·year"
        ]
    }
)

summary_export_df = pd.concat(
    [
        denominator_df.assign(Table="Denominator effect analysis"),
        corrected_df[[
            "Indicator",
            "Absolute reduction [%]",
            "Classical normalized reduction [%]",
            "Fixed-area corrected reduction [%]",
            "Estimated EPC bias [% points]"
        ]].rename(
            columns={
                "Classical normalized reduction [%]": "Normalized reduction [%]",
                "Fixed-area corrected reduction [%]": "Corrected reduction [%]",
                "Estimated EPC bias [% points]": "EPC bias [% points]"
            }
        ).assign(Table="Fixed-area corrected EPC analysis")
    ],
    ignore_index=True,
    sort=False
)

# =========================================================
# PROJECT SUMMARY
# =========================================================

st.subheader("Project Summary")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Project", project_name)

with col2:
    st.metric("Location", location)

with col3:
    st.metric("Floor area change", f"{area_change_pct:.1f}%")

with col4:
    st.metric("Reference area", f"{A_ref:.2f} m²")

# =========================================================
# MAIN COMPARISON METRICS
# =========================================================

st.subheader("Main Comparison Indicators")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Floor area before", f"{area_before:.2f} m²")

with col2:
    st.metric("Floor area after", f"{area_after:.2f} m²")

with col3:
    st.metric("Official EPgl,nren reduction", f"{epgl_reduction_pct:.1f}%")

with col4:
    st.metric("Primary corrected EPC reduction", f"{primary_ref_reduction_pct:.1f}%")

col5, col6, col7 = st.columns(3)

with col5:
    st.metric("Heating absolute reduction", f"{heating_abs_reduction_pct:.1f}%")

with col6:
    st.metric("Primary absolute reduction", f"{primary_abs_reduction_pct:.1f}%")

with col7:
    st.metric("CO₂ absolute reduction", f"{co2_abs_reduction_pct:.1f}%")

col8, col9, col10 = st.columns(3)

with col8:
    st.metric("Heating normalized reduction", f"{heating_norm_reduction_pct:.1f}%")

with col9:
    st.metric("Primary normalized reduction", f"{primary_norm_reduction_pct:.1f}%")

with col10:
    st.metric("CO₂ normalized reduction", f"{co2_norm_reduction_pct:.1f}%")

# =========================================================
# TABS
# =========================================================

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    [
        "Diagnostic Dashboard",
        "Corrected EPC Model",
        "Charts",
        "Download Results",
        "Method + Thesis Text"
    ]
)

# =========================================================
# TAB 1: ORIGINAL DIAGNOSTIC DASHBOARD
# =========================================================

with tab1:
    st.subheader("Absolute Energy Comparison")

    st.dataframe(
        absolute_df.style.format(
            {
                "Before": "{:.2f}",
                "After": "{:.2f}",
                "Absolute change": "{:.2f}",
                "Percentage reduction / change": "{:.1f}"
            }
        ),
        use_container_width=True
    )

    st.subheader("Area-Normalized Indicators: Classical EPC Logic")

    st.dataframe(
        normalized_df.style.format(
            {
                "Before": "{:.2f}",
                "After": "{:.2f}",
                "Reduction [%]": "{:.1f}"
            }
        ),
        use_container_width=True
    )

    st.subheader("Denominator Effect Analysis")

    st.dataframe(
        denominator_df.style.format(
            {
                "Absolute reduction [%]": "{:.1f}",
                "Normalized reduction [%]": "{:.1f}",
                "Denominator-only reduction if absolute value stayed constant [%]": "{:.1f}",
                "Estimated denominator influence [% points]": "{:.1f}"
            }
        ),
        use_container_width=True
    )

    st.subheader("Automatic Interpretation")

    if area_after > area_before and epgl_reduction_pct > primary_abs_reduction_pct + 5:
        st.warning(
            """
            The official normalized EPC indicator improves more than the absolute
            primary energy demand. This suggests that part of the apparent improvement
            may be caused by the denominator effect due to increased floor area.
            """
        )
    elif primary_abs_reduction_pct > 5 and epgl_reduction_pct > 5:
        st.success(
            """
            Both absolute and normalized indicators improve. This suggests that the
            retrofit produces a real reduction in energy demand, not only an apparent
            improvement caused by area normalization.
            """
        )
    else:
        st.info(
            """
            The relationship between absolute and normalized indicators is mixed.
            Both types of indicators should be discussed carefully in the thesis.
            """
        )

    st.write(
        f"""
        The floor area changes from **{area_before:.2f} m²** to **{area_after:.2f} m²**,
        corresponding to a change of **{area_change_pct:.1f}%**.
        """
    )

    st.write(
        f"""
        The absolute primary energy demand changes from **{primary_before:,.0f} kWh/year**
        to **{primary_after:,.0f} kWh/year**, corresponding to an absolute reduction of
        **{primary_abs_reduction_pct:.1f}%**.
        """
    )

    st.write(
        f"""
        The classical area-normalized primary energy intensity changes from
        **{primary_norm_before:.2f} kWh/m²·year** to
        **{primary_norm_after:.2f} kWh/m²·year**, corresponding to a normalized reduction
        of **{primary_norm_reduction_pct:.1f}%**.
        """
    )

    st.write(
        f"""
        If total primary energy demand had remained constant but the floor area had
        changed to the post-intervention value, the normalized primary energy indicator
        would still show an apparent reduction of approximately
        **{primary_denominator_reduction_pct:.1f}%**. This isolates the denominator effect.
        """
    )

# =========================================================
# TAB 2: CORRECTED EPC MODEL
# =========================================================

with tab2:
    st.subheader("Fixed-Reference-Area EPC Correction")

    st.info(
        f"""
        The corrected EPC model uses a constant reference area, **A_ref = {A_ref:.2f} m²**.
        The corrected indicator is calculated as **E_ref = E / A_ref**. This removes
        distortion caused by using different denominators before and after the retrofit.
        """
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Corrected heating indicator after",
            f"{ep_corr_heating_after:.2f} kWh/m²·year"
        )

    with col2:
        st.metric(
            "Corrected primary indicator after",
            f"{ep_corr_primary_after:.2f} kWh/m²·year"
        )

    with col3:
        st.metric(
            "Corrected CO₂ indicator after",
            f"{ep_corr_co2_after:.2f} kgCO₂/m²·year"
        )

    st.subheader("Corrected EPC Summary Table")

    st.dataframe(
        corrected_df.style.format(
            {
                "Classical before": "{:.2f}",
                "Classical after": "{:.2f}",
                "Fixed-area before": "{:.2f}",
                "Fixed-area after / corrected indicator": "{:.2f}",
                "Absolute reduction [%]": "{:.1f}",
                "Classical normalized reduction [%]": "{:.1f}",
                "Fixed-area corrected reduction [%]": "{:.1f}",
                "Estimated EPC bias [% points]": "{:.2f}"
            }
        ),
        use_container_width=True
    )

    st.subheader("True Performance Change vs Area-Driven Change")

    decomposition_df = pd.DataFrame(
        {
            "Indicator": ["Heating", "Primary energy", "CO₂"],
            "True performance change / fixed-area reduction [%]": [
                heating_ref_reduction_pct,
                primary_ref_reduction_pct,
                co2_ref_reduction_pct
            ],
            "Classical normalized reduction [%]": [
                heating_norm_reduction_pct,
                primary_norm_reduction_pct,
                co2_norm_reduction_pct
            ],
            "Area-driven EPC bias [% points]": [
                heating_epc_bias_points,
                primary_epc_bias_points,
                co2_epc_bias_points
            ]
        }
    )

    st.dataframe(
        decomposition_df.style.format(
            {
                "True performance change / fixed-area reduction [%]": "{:.1f}",
                "Classical normalized reduction [%]": "{:.1f}",
                "Area-driven EPC bias [% points]": "{:.2f}"
            }
        ),
        use_container_width=True
    )

    if abs(primary_epc_bias_points) > 1:
        st.warning(
            f"""
            For primary energy, the classical normalized indicator differs from the
            corrected fixed-area indicator by **{primary_epc_bias_points:.2f} percentage points**.
            This is the estimated EPC bias caused by the change in denominator.
            """
        )
    else:
        st.success(
            """
            For primary energy, the estimated bias between the classical normalized
            indicator and the corrected fixed-area indicator is small.
            """
        )

# =========================================================
# TAB 3: CHARTS
# =========================================================

with tab3:
    st.subheader("Charts")

    absolute_chart = pd.DataFrame(
        {
            "Scenario": ["Before", "After"],
            "Heating demand": [heating_before, heating_after],
            "Primary energy": [primary_before, primary_after],
            "CO₂ emissions": [co2_before, co2_after]
        }
    )

    st.write("Absolute annual indicators")
    st.bar_chart(
        absolute_chart.set_index("Scenario")[["Heating demand", "Primary energy", "CO₂ emissions"]]
    )

    col1, col2 = st.columns(2)

    with col1:
        fig1, ax1 = plt.subplots(figsize=(5, 3.2))
        ax1.bar(["Before", "After"], [primary_before, primary_after])
        ax1.set_ylabel("Primary energy demand [kWh/year]")
        ax1.set_title("Absolute primary energy demand")
        ax1.set_ylim(0, safe_ylim([primary_before, primary_after]))
        plt.tight_layout()
        st.pyplot(fig1, use_container_width=True)

    with col2:
        fig2, ax2 = plt.subplots(figsize=(5, 3.2))
        ax2.bar(["Before", "After"], [primary_norm_before, primary_norm_after])
        ax2.set_ylabel("Primary energy intensity [kWh/m²·year]")
        ax2.set_title("Classical area-normalized primary indicator")
        ax2.set_ylim(0, safe_ylim([primary_norm_before, primary_norm_after]))
        plt.tight_layout()
        st.pyplot(fig2, use_container_width=True)

    col3, col4 = st.columns(2)

    with col3:
        fig3, ax3 = plt.subplots(figsize=(5, 3.2))
        ax3.bar(["Before", "After"], [area_before, area_after])
        ax3.set_ylabel("Floor area [m²]")
        ax3.set_title("Floor area before and after intervention")
        ax3.set_ylim(0, safe_ylim([area_before, area_after]))
        plt.tight_layout()
        st.pyplot(fig3, use_container_width=True)

    with col4:
        fig4, ax4 = plt.subplots(figsize=(5, 3.2))
        ax4.bar(["Before", "After"], [primary_ref_before, primary_ref_after])
        ax4.set_ylabel("Corrected primary indicator [kWh/m²·year]")
        ax4.set_title("Fixed-area corrected primary indicator")
        ax4.set_ylim(0, safe_ylim([primary_ref_before, primary_ref_after]))
        plt.tight_layout()
        st.pyplot(fig4, use_container_width=True)

    st.subheader("Absolute vs Normalized vs Corrected Reductions")

    comparison_chart_df = pd.DataFrame(
        {
            "Indicator": ["Heating", "Primary energy", "CO₂"],
            "Absolute change": [
                heating_abs_reduction_pct,
                primary_abs_reduction_pct,
                co2_abs_reduction_pct
            ],
            "Classical area-normalized EPC": [
                heating_norm_reduction_pct,
                primary_norm_reduction_pct,
                co2_norm_reduction_pct
            ],
            "Fixed-area corrected EPC": [
                heating_ref_reduction_pct,
                primary_ref_reduction_pct,
                co2_ref_reduction_pct
            ],
            "Denominator-only effect": [
                heating_denominator_reduction_pct,
                primary_denominator_reduction_pct,
                co2_denominator_reduction_pct
            ]
        }
    )

    x = np.arange(len(comparison_chart_df["Indicator"]))
    width = 0.20

    fig5, ax5 = plt.subplots(figsize=(8, 4.5))

    ax5.bar(
        x - 1.5 * width,
        comparison_chart_df["Absolute change"],
        width,
        label="Absolute change"
    )
    ax5.bar(
        x - 0.5 * width,
        comparison_chart_df["Classical area-normalized EPC"],
        width,
        label="Classical area-normalized EPC"
    )
    ax5.bar(
        x + 0.5 * width,
        comparison_chart_df["Fixed-area corrected EPC"],
        width,
        label="Fixed-area corrected EPC"
    )
    ax5.bar(
        x + 1.5 * width,
        comparison_chart_df["Denominator-only effect"],
        width,
        label="Denominator-only effect"
    )

    ax5.set_xticks(x)
    ax5.set_xticklabels(comparison_chart_df["Indicator"])
    ax5.set_ylabel("Reduction [%]")
    ax5.set_title("EPC Bias Correction: Absolute, Normalized, and Fixed-Area Methods")
    ax5.legend()

    plt.tight_layout()
    st.pyplot(fig5, use_container_width=True)

# =========================================================
# TAB 4: DOWNLOAD RESULTS
# =========================================================

with tab4:
    st.subheader("Download Results")

    denominator_csv = denominator_df.to_csv(index=False).encode("utf-8")
    corrected_csv = corrected_df.to_csv(index=False).encode("utf-8")
    summary_csv = summary_export_df.to_csv(index=False).encode("utf-8")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.download_button(
            label="Download denominator effect CSV",
            data=denominator_csv,
            file_name="denominator_effect_results.csv",
            mime="text/csv"
        )

    with col2:
        st.download_button(
            label="Download corrected EPC CSV",
            data=corrected_csv,
            file_name="corrected_epc_results.csv",
            mime="text/csv"
        )

    with col3:
        st.download_button(
            label="Download full thesis summary CSV",
            data=summary_csv,
            file_name="epc_correction_thesis_summary.csv",
            mime="text/csv"
        )

# =========================================================
# TAB 5: METHOD + THESIS TEXT
# =========================================================

with tab5:
    st.subheader("Calculation Method")

    st.write("Classical area-normalized indicators are calculated as:")
    st.latex(r"I_{norm} = \frac{E}{A}")

    st.write(
        """
        where **E** is the absolute annual value, such as heating demand,
        primary energy demand, or CO₂ emissions, and **A** is the floor area.
        """
    )

    st.write("The percentage reduction is calculated as:")
    st.latex(r"Reduction\ [\%] = \frac{X_{before} - X_{after}}{X_{before}} \times 100")

    st.write("To isolate the denominator effect:")
    st.latex(r"I_{denominator-only} = \frac{E_{before}}{A_{after}}")

    st.write(
        """
        This shows the apparent improvement that would occur if the absolute energy
        demand did not change, but the floor area denominator changed.
        """
    )

    st.write("The corrected fixed-reference-area indicator is calculated as:")
    st.latex(r"E_{ref} = \frac{E}{A_{ref}}")

    st.write(
        """
        Using the same reference area before and after the intervention removes
        denominator distortion and makes the before/after comparison more consistent.
        """
    )

    st.write("The corrected post-intervention EPC indicator is:")
    st.latex(r"EP_{corr,after} = \frac{E_{after}}{A_{ref}}")

    st.subheader("Suggested Thesis Wording")

    st.write(
        f"""
        A corrected area-normalized indicator was developed using a fixed reference
        area of **{A_ref:.2f} m²**. Unlike the conventional before/after EPC comparison,
        where the denominator may change from **{area_before:.2f} m²** to
        **{area_after:.2f} m²**, the corrected indicator applies a constant denominator
        to both states. This allows the change in energy performance to be interpreted
        without distortion caused by floor-area variation.
        """
    )

    st.write(
        f"""
        In the case study, the absolute primary energy demand decreased by
        **{primary_abs_reduction_pct:.1f}%**, while the classical area-normalized
        indicator decreased by **{primary_norm_reduction_pct:.1f}%**. After applying
        the fixed-reference-area correction, the corrected primary energy reduction
        was **{primary_ref_reduction_pct:.1f}%**. The difference of
        **{primary_epc_bias_points:.2f} percentage points** represents the estimated
        influence of the changing denominator on the conventional normalized result.
        """
    )

    st.success(
        """
        Thesis claim: A fixed-reference-area EPC correction can distinguish true
        energy-performance improvement from apparent improvement caused by changes
        in the floor-area denominator.
        """
    )
