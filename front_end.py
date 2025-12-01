# To run: streamlit run front_end.py

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import os

# =========================
# Load Benchmark File (NIFTY)
# =========================
@st.cache_data
def load_benchmark():
    df = pd.read_csv("benchmark_nifty.csv", parse_dates=["date"])
    df = df.sort_values("date")
    df["benchmark_normalized"] = df["equity"] / df["equity"].iloc[0]
    return df

# =========================
# Load Master File (Summary)
# =========================
@st.cache_data
def load_master_results():
    return pd.read_csv("backtest_results/master_results.csv")

def load_equity_curve(strategy_id):
    path = f"backtest_results/{strategy_id}/equity_curve.csv"
    if os.path.exists(path):
        df = pd.read_csv(path, parse_dates=["date"])
        df = df.sort_values("date")
        df["strategy_normalized"] = df["equity"] / df["equity"].iloc[0]
        return df
    return None

# =========================
# Streamlit Front-End
# =========================
st.title("📈 P/BV Backtest Result Dashboard")

# Load master results
master_df = load_master_results()

# ---------------------- Sidebar Features ----------------------
st.sidebar.header("📊 Strategy Selection")

mode = st.sidebar.radio(
    "Select Mode:",
    ("Filter Manually", "Filter by Best")
)

# ---------------------- Mode 1: Manual Selection ----------------------
if mode == "Filter Manually":
    lookback = st.selectbox("Select Lookback Quarters", sorted(master_df["lookback_quarters"].unique()))
    threshold = st.selectbox("Select Threshold", sorted(master_df["threshold"].unique()))
    holding = st.selectbox("Select Holding Period", sorted(master_df["holding_period"].unique()))

    selected = master_df[
        (master_df["lookback_quarters"] == lookback) &
        (master_df["threshold"] == threshold) &
        (master_df["holding_period"] == holding)
    ]

# ---------------------- Mode 2: Best Strategy Finder ----------------------
else:
    st.sidebar.write("📌 Choose Optimization Criteria")
    criteria = st.sidebar.selectbox(
        "Optimize by:",
        ["CAGR", "Sharpe", "Calmar", "Max Drawdown (Minimize)", "Trades"]
    )

    if criteria == "Max Drawdown (Minimize)":
        selected = master_df.loc[master_df["Max Drawdown"].idxmax()]
    else:
        selected = master_df.loc[master_df[criteria].idxmax()]

    selected = pd.DataFrame([selected])  # convert to DataFrame

    st.success(f"🏆 Best Strategy Selected by **{criteria}**")

# ---------------------- Display Strategy Results ----------------------

if selected.empty:
    st.warning("No strategy found matching your criteria.")
else:
    lookback = selected["lookback_quarters"].values[0]
    threshold = selected["threshold"].values[0]
    holding = selected["holding_period"].values[0]
    strategy_id = f"L{lookback}_th{int(threshold*100)}_{holding}"

    st.write(f"📌 **Strategy ID:** `{strategy_id}`")

    # Display Metrics
    st.subheader("📊 Performance Metrics")
    st.write(f"**CAGR:** {selected['CAGR'].values[0]:.2%}")
    st.write(f"**Max Drawdown:** {selected['Max Drawdown'].values[0]:.2%}")
    st.write(f"**Sharpe Ratio:** {selected['Sharpe'].values[0]:.2f}")
    st.write(f"**Calmar Ratio:** {selected['Calmar'].values[0]:.2f}")
    st.write(f"**Trades:** {int(selected['Trades'].values[0])}")

    # Load Equity Curve
    equity_df = load_equity_curve(strategy_id)
    trades_path = f"backtest_results/{strategy_id}/trades.csv"

    # 🚀 New: Show Download Buttons if files exist
    st.subheader("📂 Download Strategy Files")

    col1, col2 = st.columns(2)
    with col1:
        if os.path.exists(trades_path):
            with open(trades_path, "rb") as f:
                st.download_button(
                    label="📥 Download Trade Log (CSV)",
                    data=f,
                    file_name=f"{strategy_id}_trades.csv",
                    mime="text/csv"
                )
        else:
            st.error("Trade log not found.")

    with col2:
        if equity_df is not None:
            equity_csv = equity_df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Equity Curve (CSV)",
                data=equity_csv,
                file_name=f"{strategy_id}_equity_curve.csv",
                mime="text/csv"
            )
        else:
            st.error("Equity curve not found.")

    # ======================
    # 📉 Plot Strategy vs Benchmark
    # ======================
    if equity_df is not None:

        benchmark_df = load_benchmark()

        # Merge both on date
        merged = pd.merge(equity_df, benchmark_df, on="date", how="inner")

        st.subheader("📈 Performance vs Benchmark")

        fig, ax = plt.subplots(figsize=(10, 4))
        ax.plot(merged["date"], merged["strategy_normalized"], label="Strategy", linewidth=2)
        ax.plot(merged["date"], merged["benchmark_normalized"], label="NIFTY Benchmark", linestyle="--", linewidth=2)

        ax.set_title(f"Strategy vs Benchmark | {strategy_id}")
        ax.set_xlabel("Date")
        ax.set_ylabel("Normalized Value (Indexed to 1)")
        ax.grid(True)
        ax.legend()
        st.pyplot(fig)

# ================================
# 🚀 Performance Heatmap Section
# ================================
st.subheader("🔥 Strategy Performance Heatmap")

metric = st.selectbox(
    "Select metric to visualize:",
    ["CAGR", "Sharpe", "Calmar", "Max Drawdown", "Trades"]
)

# Pivot table: Rows = Lookback, Columns = Threshold
heatmap_df = master_df.pivot_table(
    index="lookback_quarters",
    columns="threshold",
    values=metric
)

st.write(f"📊 Heatmap of **{metric}** by Lookback & Threshold")
st.dataframe(heatmap_df.style.format("{:.2%}" if metric != "Trades" else "{:.0f}"))

# Plot the heatmap
fig, ax = plt.subplots(figsize=(8, 5))
cax = ax.matshow(heatmap_df, interpolation='nearest')
fig.colorbar(cax)

# Label formatting
ax.set_xticks(range(len(heatmap_df.columns)))
ax.set_xticklabels(heatmap_df.columns, rotation=45)
ax.set_yticks(range(len(heatmap_df.index)))
ax.set_yticklabels(heatmap_df.index)
ax.set_xlabel("Threshold")
ax.set_ylabel("Lookback Quarters")
ax.set_title(f"Heatmap of {metric}")

st.pyplot(fig)
