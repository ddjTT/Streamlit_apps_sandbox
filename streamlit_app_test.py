import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Restaurant Tips Dashboard", layout="wide", page_icon="money")

@st.cache_data
def load_data():
    df = pd.read_csv("data/tip.csv")
    df['tip_percentage']  = (df['tip'] / df['total_bill'] * 100).round(2)
    df['bill_per_person'] = (df['total_bill'] / df['size']).round(2)
    df['tip_per_person']   = (df['tip'] / df['size']).round(2)

    def tip_category(pct):
        if pct < 10:   return "Low (<10%)"
        elif pct <= 20: return "Standard (10–20%)"
        else:          return "Generous (>20%)"

    df['tip_quality'] = df['tip_percentage'].apply(tip_category)
    return df

df = load_data()

st.title("Restaurant Tips Dashboard")

# === SIDEBAR FILTERS ===
st.sidebar.header("Filters")
days      = st.sidebar.multiselect("Day",          options=sorted(df['day'].unique()),    default=sorted(df['day'].unique()))
times     = st.sidebar.multiselect("Meal Time",    options=df['time'].unique(),       default=df['time'].unique())
smoker    = st.sidebar.multiselect("Smoker",       options=df['smoker'].unique(),     default=df['smoker'].unique())
gender    = st.sidebar.multiselect("Gender",       options=df['sex'].unique(),        default=df['sex'].unique())
size_range= st.sidebar.slider("Party size", 1, 6, (1, 6))
tip_quality_filter = st.sidebar.multiselect(
    "Tip Quality",
    options=["Low (<10%)", "Standard (10–20%)", "Generous (>20%)"],
    default=["Low (<10%)", "Standard (10–20%)", "Generous (>20%)"]
)

# Apply filters
filtered = df[
    df['day'].isin(days) &
    df['time'].isin(times) &
    df['smoker'].isin(smoker) &
    df['sex'].isin(gender) &
    df['size'].between(size_range[0], size_range[1]) &
    df['tip_quality'].isin(tip_quality_filter)
].copy().reset_index(drop=True)

# === METRICS (fixed typo here) ===
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Bills", len(filtered))
c2.metric("Total Tips", f"${filtered['tip'].sum():,.2f}")          # ← fixed
c3.metric("Avg Tip %", f"{filtered['tip_percentage'].mean():.2f}%")
c4.metric("Avg Bill/Person", f"${filtered['bill_per_person'].mean():.2f}")
c5.metric("Avg Tip/Person", f"${filtered['tip_per_person'].mean():.2f}")

st.markdown("---")

# === CHARTS + INTERACTIVE SCATTER ===
col1, col2 = st.columns([3,2])

with col1:
    st.subheader("Click/drag here → table updates instantly")
    fig_scatter = px.scatter(
        filtered,
        x="total_bill", y="tip",
        color="tip_quality", size="size",
        hover_data=["tip_percentage", "bill_per_person", "tip_per_person", "day", "time"],
        color_discrete_map={"Low (<10%)":"#ff6b6b", "Standard (10–20%)":"#f7b731", "Generous (>20%)":"#1abc9c"},
        title="Tip vs Total Bill — Interactive Selection"
    )
    fig_scatter.update_layout(dragmode="select", height=600)
    selected_points = st.plotly_chart(fig_scatter, use_container_width=True, key="scatter", on_select="rerun")

with col2:
    tip_by_day = filtered.groupby(['day','time'])['tip_percentage'].mean().reset_index()
    fig_bar = px.bar(tip_by_day, x='day', y='tip_percentage', color='time', barmode='group',
                     title="Average Tip % by Day & Meal")
    st.plotly_chart(fig_bar, use_container_width=True)

    counts = filtered['tip_quality'].value_counts()
    fig_pie = px.pie(values=counts.values, names=counts.index, title="Tip Quality Distribution",
                     color_discrete_map={"Low (<10%)":"#ff6b6b", "Standard (10–20%)":"#f7b731", "Generous (>20%)":"#1abc9c"})
    fig_pie.update_traces(textposition='inside', textinfo='percent+label')
    st.plotly_chart(fig_pie, use_container_width=True)

# Heatmap
st.markdown("---")
heatmap = filtered.groupby(['day', 'tip_quality']).size().unstack(fill_value=0)
fig_heat = px.imshow(heatmap, text_auto=True, aspect="auto", color_continuous_scale="RdYlGn",
                     title="Number of Bills by Day & Tip Quality")
st.plotly_chart(fig_heat, use_container_width=True)

# === INTERACTIVE TABLE ===
st.markdown("### Selected Records")
if selected_points and selected_points["selection"]["points"]:
    indices = [p["point_index"] for p in selected_points["selection"]["points"]]
    display_df = filtered.iloc[indices].reset_index(drop=True)
    st.success(f"{len(display_df)} record(s) selected")
else:
    display_df = filtered.copy()
    st.info("Showing all filtered records (click or drag on scatter plot to filter)")

st.dataframe(
    display_df[["total_bill","tip","tip_percentage","sex","smoker","day","time","size",
                "bill_per_person","tip_per_person","tip_quality"]],
    use_container_width=True,
    height=500
)

# === SUMMARY TABLE ===
st.markdown("### Summary by Tip Quality")
summary = filtered.groupby('tip_quality').agg({
    'total_bill':'mean', 'tip':'mean', 'tip_percentage':'mean',
    'bill_per_person':'mean', 'tip_per_person':'mean', 'size':'mean'
}).round(2).reindex(["Low (<10%)", "Standard (10–20%)", "Generous (>20%)"])
st.dataframe(summary, use_container_width=True)