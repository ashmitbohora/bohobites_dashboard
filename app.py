# app.py

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

from shiny import reactive
from shiny.express import ui, render, input
from shinywidgets import render_plotly

from functools import lru_cache
from processing import build_videos_df


path = Path(__file__).parent
Data_Dir = path / "Data"


 
# DAILY DATA (Overview/Viewers/Followers)
 
@reactive.calc
def all_data():
    overview_df = pd.read_csv(Data_Dir / "Overview.csv")
    viewers_df = pd.read_csv(Data_Dir / "Viewers.csv")
    follower_history_df = pd.read_csv(Data_Dir / "Followers" / "FollowerHistory.csv")

    current_year = pd.Timestamp.now().year

    overview_df["Date"] = pd.to_datetime(overview_df["Date"], format="%B %d")
    viewers_df["Date"] = pd.to_datetime(viewers_df["Date"], format="%B %d")
    follower_history_df["Date"] = pd.to_datetime(follower_history_df["Date"], format="%B %d")






    merged_data = (
        pd.merge(viewers_df, overview_df, on="Date", how="inner")
        .merge(right=follower_history_df, on="Date", how="left")
    )

    merged_data["Total Viewers"] = merged_data["Total Viewers"].replace("undefined", pd.NA)
    merged_data = merged_data[merged_data["Total Viewers"].notna()]

    date_of_data = pd.to_datetime(merged_data["Date"].iloc[-1])
    # Fix the year (TikTok export is Month Day only)
    for i, date in merged_data["Date"].items():
        if date > date_of_data:
            new_date = date.replace(year=(current_year - 1))
        else:
            new_date = date.replace(year=current_year)
        merged_data.loc[i, "Date"] = new_date

    merged_data["Total Viewers"] = pd.to_numeric(merged_data["Total Viewers"], errors="coerce")
    merged_data["Better_Date"] = merged_data["Date"].dt.strftime("%b %-d")

    merged_data = merged_data.sort_values(by="Date", ascending=True).reset_index(drop=True)

    merged_data["Followers"] = pd.to_numeric(merged_data["Followers"], errors="coerce")
    merged_data["Followers"] = merged_data["Followers"].ffill()

    merged_data["Difference in followers from previous day"] = (
        pd.to_numeric(merged_data["Difference in followers from previous day"], errors="coerce")
        .fillna(0)
    )

    metric_cols = [
        "Video Views",
        "Profile Views",
        "Likes",
        "Comments",
        "Shares",
        "New Viewers",
        "Returning Viewers",
        "Total Viewers",
        "Followers",
        "Difference in followers from previous day",
    ]
    for col in metric_cols:
        if col in merged_data.columns:
            merged_data[col] = pd.to_numeric(merged_data[col], errors="coerce")

    # KPI cols
    merged_data["Engagement Rate %"] = (
        (merged_data["Likes"] + merged_data["Comments"] + merged_data["Shares"])
        / merged_data["Video Views"].replace(0, pd.NA)
    ) * 100

    merged_data["Returning Viewers %"] = (
        merged_data["Returning Viewers"]
        / merged_data["Total Viewers"].replace(0, pd.NA)
    ) * 100

    merged_data["Profile Conversion %"] = (
        merged_data["Profile Views"]
        / merged_data["Video Views"].replace(0, pd.NA)
    ) * 100

    kpi_cols = ["Engagement Rate %", "Returning Viewers %", "Profile Conversion %"]
    for col in kpi_cols:
        merged_data[col] = pd.to_numeric(merged_data[col], errors="coerce")

    return merged_data


@reactive.calc
def load_and_merge():
    df = all_data()
    daysTimeframe = int(input.daysTimeframe())
    return df.tail(daysTimeframe)


 
# VIDEO DATA (Scraped videos)
@lru_cache(maxsize=1)
def _videos_cache():
    return build_videos_df(Data_Dir)


@reactive.calc
def videos_clean():
    return _videos_cache().copy()


def videos_df():
    df = videos_clean().copy()

    # timeframe filter relative to YOUR dataset
    days = int(input.daysTimeframe())
    max_day = df["post_date"].max()
    cutoff = max_day - pd.Timedelta(days=days)
    df = df[df["post_date"] >= cutoff].copy()

    df["Date"] = df["post_date"]
    df["Better_Date"] = df["post_date"].dt.strftime("%b %-d")

    df["Video title"] = df["caption"].fillna("")

    df["Total views"] = df["views"]
    df["Total likes"] = df["likes"]
    df["Total comments"] = df["comments"]
    df["Total shares"] = df["shares"]

    df["Engagement Rate %"] = df["engagement_rate_pct"]


    print(df["post_date"].min(), df["post_date"].max(), len(df))

    return df


def weekday_stats_dataframe():
    df = videos_clean().copy()
    df["Weekday"] = df["create_time"].dt.day_name()

    out = df.groupby("Weekday", as_index=False).agg(
        **{
            "Number of Posts": ("video_id", "nunique"),
            "Engagement Rate %": ("engagement_rate_pct", "mean"),
            "Total views": ("views", "mean"),
            "Total likes": ("likes", "mean"),
            "Total comments": ("comments", "mean"),
            "Total shares": ("shares", "mean"),
        }
    ).round(2)

    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    out["Weekday"] = pd.Categorical(out["Weekday"], categories=order, ordered=True)
    out = out.sort_values("Weekday")

    return out

def hour_stats_dataframe():
    df = videos_clean().copy()

    # hour 0-23 already exists in processing.py as df["hour"]
    # but just in case:
    if "hour" not in df.columns:
        df["hour"] = df["create_time"].dt.hour

    out = df.groupby("hour", as_index=False).agg(
        **{
            "Number of Posts": ("video_id", "nunique"),
            "Avg Engagement Rate %": ("engagement_rate_pct", "mean"),
            "Avg Views": ("views", "mean"),
            "Avg Likes": ("likes", "mean"),
            "Avg Comments": ("comments", "mean"),
            "Avg Shares": ("shares", "mean"),
        }
    ).round(2)

    out = out.sort_values("hour").reset_index(drop=True)
    return out


def best_hour_by_metric(metric_col, label):
    stats = hour_stats_dataframe()
    best_row = stats.loc[stats[metric_col].idxmax()]
    hr = int(best_row["hour"])
    return f"Best hour for {label}: {hr}:00"








def best_day_by_metric(metric_col, label):
    stats = weekday_stats_dataframe()
    best_row = stats.loc[stats[metric_col].idxmax()]
    best_day = best_row["Weekday"]
    best_value = round(best_row[metric_col], 2)
    return f"Post on {best_day} to increase {label.title()}."


# UTIL / UI HELPERS
def style_fig(fig):
    fig.update_layout(
        hoverlabel=dict(bgcolor="white"),
        template="plotly_white",
    )

    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(0,0,0,0.08)")

    fig.update_traces(line=dict(width=2))

    for tr in fig.data:
        if tr.type == "scatter":
            tr.line.shape = "spline"

    return fig


def stat_card_overview(df, title, colname):
    window = int(input.daysTimeframe())

    recent = df.tail(window)
    previous = df.iloc[-(window * 2) : -window] if len(df) >= window * 2 else df.iloc[0:0]

    recent_sum = pd.to_numeric(recent[colname], errors="coerce").sum()
    previous_sum = pd.to_numeric(previous[colname], errors="coerce").sum()

    recent_sum = int(0 if pd.isna(recent_sum) else recent_sum)
    previous_sum = int(0 if pd.isna(previous_sum) else previous_sum)

    delta = recent_sum - previous_sum

    if previous_sum == 0:
        percent_text = "—"
    else:
        percent_text = f"{(delta / previous_sum) * 100:.1f}%"

    if delta < 0:
        icon = ui.tags.i(class_="fa-solid fa-arrow-down")
        cls = "negative_data"
    elif delta == 0:
        icon = ui.tags.i(class_="fa-solid fa-minus")
        cls = "neutral_data"
    else:
        icon = ui.tags.i(class_="fa-solid fa-arrow-up")
        cls = "positive_data"

    subtext = ui.div(icon, ui.span(f" {delta:,} ({percent_text})"))

    return ui.value_box(
        title=title,
        value=ui.div(
            ui.div(f"{recent_sum:,}", class_="stat-value"),
            ui.div(subtext, class_=f"stat-subtitle {cls}"),
        ),
        showcase=None,
        theme="bg-light",
    )


def stat_card_overview_followers(df, title, colname):
    window = int(input.daysTimeframe())

    recent = df.iloc[-window:]
    previous = df.iloc[-(window * 2) : -window]

    recent_val = pd.to_numeric(recent[colname].iloc[-1], errors="coerce")
    previous_val = pd.to_numeric(previous[colname].iloc[-1], errors="coerce") if len(previous) else pd.NA

    recent_val = 0 if pd.isna(recent_val) else int(recent_val)
    previous_val = 0 if pd.isna(previous_val) else int(previous_val)

    delta = recent_val - previous_val
    percent_change = round((delta / previous_val) * 100 if previous_val != 0 else 0, 1)

    if delta < 0:
        icon = ui.tags.i(class_="fa-solid fa-arrow-down")
        cls = "negative_data"
    elif delta == 0:
        icon = ui.tags.i(class_="fa-solid fa-minus")
        cls = "neutral_data"
    else:
        icon = ui.tags.i(class_="fa-solid fa-arrow-up")
        cls = "positive_data"

    subtext = ui.div(icon, ui.span(f" {delta:,} ({percent_change:.1f}%)"))

    return ui.value_box(
        title=title,
        value=ui.div(
            ui.div(f"{recent_val:,}", class_="stat-value"),
            ui.div(subtext, class_=f"stat-subtitle {cls}"),
        ),
        showcase=None,
        theme="bg-light",
    )


def follower_activity():
    return pd.read_csv(Data_Dir / "Followers" / "FollowerActivity.csv")


def follower_gender():
    return pd.read_csv(Data_Dir / "Followers" / "FollowerGender.csv")


def follower_territory():
    return pd.read_csv(Data_Dir / "Followers" / "FollowerTopTerritories.csv")


ui.tags.style(
    """
        .stat-subtitle { 
            font-size: 1rem;
            width: fit-content; 
        }
              
        .positive_data{
            color: #22c55e;
            background-color: rgba(34, 197, 94, 0.12);
            padding: 0.25rem 0.6rem;
            border-radius: 8px;
        }

        .negative_data{
            color: #ef4444;
            background-color: rgba(239, 68, 68, 0.12);
            padding: 0.25rem 0.6rem;
            border-radius: 8px;
        }
              
        .neutral_data{
            color: #6b7280;
            background: rgba(107, 114, 128, 0.08);
            border: 1px solid rgba(107, 114, 128, 0.18);
            padding: 0.25rem 0.6rem;
            border-radius: 8px;
        }
    """
)


def kpi_daily_mean(df, col):
    return pd.to_numeric(df[col], errors="coerce").mean()


def video_table_setup(df):
    df = df.replace([np.inf, -np.inf], np.nan).fillna("")
    MAX_LEN = 70

    df["Video title"] = (
        df["Video title"].astype(str).apply(lambda x: x if len(x) <= MAX_LEN else x[:MAX_LEN] + "…")
    )

    row_colors = [
        "rgba(255,255,255,0.92)" if i % 2 == 0 else "rgba(248,250,252,0.92)"
        for i in range(len(df))
    ]

    cell_fill = [row_colors] * 10

    fig = go.Figure(
        data=[
            go.Table(
                header=dict(
                    values=[
                        "Date",
                        "Title",
                        "Likes",
                        "Comments",
                        "Shares",
                        "Views",
                        "Engagement Rate %",
                    ],
                    fill_color="rgba(248, 250, 252, 1)",
                    font=dict(color="#0f172a", size=12),
                    align="left",
                    height=34,
                    line_color="rgba(15, 23, 42, 0.10)",
                ),
                cells=dict(
                    values=[
                        df["Better_Date"].tolist(),
                        df["Video title"].tolist(),
                        df["Total likes"].tolist(),
                        df["Total comments"].tolist(),
                        df["Total shares"].tolist(),
                        df["Total views"].tolist(),
                        df["Engagement Rate %"].tolist(),
                    ],
                    fill_color=cell_fill,
                    font=dict(color="#0f172a", size=11),
                    align="left",
                    height=36,
                    line_color="rgba(15, 23, 42, 0.06)",
                ),
            )
        ]
    )

    fig.update_layout(
        margin=dict(l=10, r=10, t=8, b=8),
        paper_bgcolor="white",
        plot_bgcolor="white",
    )

    return fig


# UI
ui.head_content(
    ui.tags.link(
        rel="stylesheet",
        href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/7.0.1/css/all.min.css",
    )
)

ui.input_selectize(
    "daysTimeframe",
    "Timeframe",
    {
        "30": "Past 30 Days",
        "60": "Past 60 Days",
        "90": "Past 90 Days",
        "180": "Past 180 Days",
        "365": "Past 365 Days",
    },
    selected="30",
)

with ui.navset_card_tab(id="bigger_tab"):
    with ui.nav_panel("Overview"):
        with ui.layout_columns():
            with ui.card():
                ui.card_header("Engagement Rate %")

                @render.ui
                def engagement_text():
                    df = load_and_merge()
                    value = kpi_daily_mean(df, "Engagement Rate %")
                    days = int(input.daysTimeframe())
                    return ui.div(
                        ui.h1(f"{value:.2f}%"),
                        ui.p(f"Avg past {days} days", style="color: #6b7280; font-size: 0.85rem;"),
                    )

            with ui.card():
                ui.card_header("Returning Viewers %")

                @render.ui
                def returning_text():
                    df = load_and_merge()
                    value = kpi_daily_mean(df, "Returning Viewers %")
                    days = int(input.daysTimeframe())
                    return ui.div(
                        ui.h1(f"{value:.2f}%"),
                        ui.p(f"Avg past {days} days", style="color: #6b7280; font-size: 0.85rem;"),
                    )

            with ui.card():
                ui.card_header("Profile Conversion %")

                @render.ui
                def profile_text():
                    df = load_and_merge()
                    value = kpi_daily_mean(df, "Profile Conversion %")
                    days = int(input.daysTimeframe())
                    return ui.div(
                        ui.h1(f"{value:.2f}%"),
                        ui.p(f"Avg past {days} days", style="color: #6b7280; font-size: 0.85rem;"),
                    )

        with ui.navset_card_tab(id="overview_tab"):
            with ui.nav_panel("Overall Graph"):

                @render_plotly
                def overview_graph_all():
                    df = load_and_merge()
                    daysTimeframe = int(input.daysTimeframe())
                    num_ticks = 10
                    if daysTimeframe == 365:
                        df["Better_Date"] = df["Date"].dt.strftime("%b %-d, %Y")
                        num_ticks = 8

                    fig = px.line(
                        df,
                        x="Better_Date",
                        y=["Video Views", "Followers", "Profile Views", "Likes", "Comments", "Shares"],
                    )

                    fig.update_xaxes(tickangle=0, nticks=num_ticks, title_text="Date")
                    fig.update_yaxes(title_text="Video Views", tickformat=",")
                    fig.update_traces(hovertemplate="Date: %{x} <br> Value: %{y}")

                    style_fig(fig)
                    return fig

            with ui.nav_panel("Video Views"):

                @render.ui
                def overview_card_views():
                    df = all_data()
                    return stat_card_overview(df, "Video Views", "Video Views")

                @render_plotly
                def date_and_views():
                    df = load_and_merge()
                    daysTimeframe = int(input.daysTimeframe())
                    num_ticks = 10
                    if daysTimeframe == 365:
                        df["Better_Date"] = df["Date"].dt.strftime("%b %-d, %Y")
                        num_ticks = 8

                    fig = px.area(df, x="Better_Date", y="Video Views")
                    fig.update_xaxes(tickangle=0, nticks=num_ticks, title_text="Date")
                    fig.update_yaxes(title_text="Video Views", tickformat=",")
                    fig.update_traces(hovertemplate="Date: %{x} <br> Views: %{y}")

                    style_fig(fig)
                    return fig

            with ui.nav_panel("Followers"):

                @render.ui
                def overview_card_followers():
                    df = all_data()
                    return stat_card_overview_followers(df, "Followers", "Followers")

                @render_plotly
                def date_and_followers():
                    df = load_and_merge()
                    daysTimeframe = int(input.daysTimeframe())
                    num_ticks = 10
                    if daysTimeframe == 365:
                        df["Better_Date"] = df["Date"].dt.strftime("%b %-d, %Y")
                        num_ticks = 8

                    fig = px.area(df, x="Better_Date", y="Followers")
                    fig.update_xaxes(tickangle=0, nticks=num_ticks, title_text="Date")
                    fig.update_yaxes(title_text="Followers", tickformat=",")
                    fig.update_traces(hovertemplate="Date: %{x} <br> Followers: %{y}")

                    style_fig(fig)
                    return fig

            with ui.nav_panel("Profile Views"):

                @render.ui
                def overview_card_profile():
                    df = all_data()
                    return stat_card_overview(df, "Profile Views", "Profile Views")

                @render_plotly
                def date_and_profile():
                    df = load_and_merge()
                    daysTimeframe = int(input.daysTimeframe())
                    num_ticks = 10
                    if daysTimeframe == 365:
                        df["Better_Date"] = df["Date"].dt.strftime("%b %-d, %Y")
                        num_ticks = 8

                    fig = px.area(df, x="Better_Date", y="Profile Views")
                    fig.update_xaxes(tickangle=0, nticks=num_ticks, title_text="Date")
                    fig.update_yaxes(title_text="Profile Views", tickformat=",")
                    fig.update_traces(hovertemplate="Date: %{x} <br> Profile Views: %{y}")

                    style_fig(fig)
                    return fig

            with ui.nav_panel("Likes"):

                @render.ui
                def overview_card_likes():
                    df = all_data()
                    return stat_card_overview(df, "Likes", "Likes")

                @render_plotly
                def date_and_likes():
                    df = load_and_merge()
                    daysTimeframe = int(input.daysTimeframe())
                    num_ticks = 10
                    if daysTimeframe == 365:
                        df["Better_Date"] = df["Date"].dt.strftime("%b %-d, %Y")
                        num_ticks = 8

                    fig = px.area(df, x="Better_Date", y="Likes")
                    fig.update_xaxes(tickangle=0, nticks=num_ticks, title_text="Date")
                    fig.update_yaxes(title_text="Likes", tickformat=",")
                    fig.update_traces(hovertemplate="Date: %{x} <br> Likes: %{y}")

                    style_fig(fig)
                    return fig

            with ui.nav_panel("# of Comments"):

                @render.ui
                def overview_card_comments():
                    df = all_data()
                    return stat_card_overview(df, "# of Comments", "Comments")

                @render_plotly
                def date_and_comments():
                    df = load_and_merge()
                    daysTimeframe = int(input.daysTimeframe())
                    num_ticks = 10
                    if daysTimeframe == 365:
                        df["Better_Date"] = df["Date"].dt.strftime("%b %-d, %Y")
                        num_ticks = 8

                    fig = px.area(df, x="Better_Date", y="Comments")
                    fig.update_xaxes(tickangle=0, nticks=num_ticks, title_text="Date")
                    fig.update_yaxes(title_text="Comments", tickformat=",")
                    fig.update_traces(hovertemplate="Date: %{x} <br> # of Comments: %{y}")

                    style_fig(fig)
                    return fig

            with ui.nav_panel("Shares"):

                @render.ui
                def overview_card_shares():
                    df = all_data()
                    return stat_card_overview(df, "Shares", "Shares")

                @render_plotly
                def date_and_shares():
                    df = load_and_merge()
                    daysTimeframe = int(input.daysTimeframe())
                    num_ticks = 10
                    if daysTimeframe == 365:
                        df["Better_Date"] = df["Date"].dt.strftime("%b %-d, %Y")
                        num_ticks = 8

                    fig = px.area(df, x="Better_Date", y="Shares")
                    fig.update_xaxes(tickangle=0, nticks=num_ticks, title_text="Date")
                    fig.update_yaxes(title_text="Shares", tickformat=",")
                    fig.update_traces(hovertemplate="Date: %{x} <br> Shares: %{y}")

                    style_fig(fig)
                    return fig

    with ui.nav_panel("Viewers"):
        with ui.layout_columns():
            with ui.card():
                ui.card_header("Returning Viewers")

                @render.ui
                def returningg_text():
                    df = load_and_merge()
                    text = df["Returning Viewers"].sum()
                    days = int(input.daysTimeframe())
                    return ui.div(
                        ui.h1(f"{text:,.0f}"),
                        ui.p(f"Total past {days} days", style="color: #6b7280; font-size: 0.85rem;"),
                    )

            with ui.card():
                ui.card_header("New Viewers")

                @render.ui
                def new_text():
                    df = load_and_merge()
                    days = int(input.daysTimeframe())
                    text = df["New Viewers"].sum()
                    return ui.div(
                        ui.h1(f"{text:,.0f}"),
                        ui.p(f"Total past {days} days", style="color: #6b7280; font-size: 0.85rem;"),
                    )

            with ui.card():
                ui.card_header("Conversion %")

                @render.ui
                def conversion_text():
                    df = load_and_merge()
                    days = int(input.daysTimeframe())
                    text = kpi_daily_mean(df, "Returning Viewers %")
                    return ui.div(
                        ui.h1(f"{text:,.2f}%"),
                        ui.p(f"Avg past {days} days", style="color: #6b7280; font-size: 0.85rem;"),
                    )

        with ui.navset_card_tab(id="viewers_tab"):
            with ui.nav_panel("Viewers Data"):

                @render_plotly
                def viewers_data():
                    df = load_and_merge()
                    daysTimeframe = int(input.daysTimeframe())
                    num_ticks = 10
                    if daysTimeframe == 365:
                        df["Better_Date"] = df["Date"].dt.strftime("%b %-d, %Y")
                        num_ticks = 8

                    fig = px.line(df, x="Better_Date", y=["Returning Viewers", "New Viewers", "Total Viewers"])
                    fig.update_xaxes(tickangle=0, nticks=num_ticks, title_text="Date")
                    fig.update_yaxes(title_text="Viewers", tickformat=",")
                    fig.update_traces(hovertemplate="Date: %{x} <br> Views: %{y}")
                    fig.update_layout(legend_title_text="Viewer Type")

                    style_fig(fig)
                    return fig

    with ui.nav_panel("Videos"):
        with ui.navset_card_tab(id="videos_tab"):
            with ui.nav_panel("Videos Data"):

                @render_plotly
                def videos_data():
                    df = videos_df().copy()
                    df = df.sort_values(by="Date", ascending=False)
                    return video_table_setup(df)

            with ui.nav_panel("Top 10 Engagement"):

                @render_plotly
                def top_10_engagement():
                    df = videos_df().copy()
                    df.sort_values(by="Engagement Rate %", ascending=False, inplace=True)
                    df = df.head(10)
                    return video_table_setup(df)

            with ui.nav_panel("Bottom 10 Engagement"):

                @render_plotly
                def bottom_10_engagement():
                    df = videos_df().copy()
                    df.sort_values(by="Engagement Rate %", ascending=True, inplace=True)
                    df = df.head(10)
                    return video_table_setup(df)

    with ui.nav_panel("Audience"):
        with ui.navset_card_tab(id="audience_history_tab"):
            with ui.nav_panel("Audience History"):

                @render_plotly
                def audience_history():
                    df = follower_activity()
                    df.loc[df["Active followers"] == 0, "Active followers"] = pd.NA

                    heat = df.pivot_table(index="Date", columns="Hour", values="Active followers", aggfunc="mean")
                    heat = heat.replace([np.inf, -np.inf], np.nan)
                    heat = heat.astype(object).where(heat.notna(), None)

                    fig = px.imshow(
                        heat,
                        aspect="auto",
                        labels=dict(x="Hour", y="Date", color="Active Followers"),
                        color_continuous_scale="Turbo",
                    )

                    fig.update_xaxes(dtick=1)
                    fig.update_layout(title="Audience Activity by Hour", margin=dict(l=10, r=10, t=40, b=10))
                    return fig

            with ui.nav_panel("Audience Gender"):

                @render_plotly
                def audience_gender():
                    df = follower_gender()
                    fig = px.pie(df, values="Distribution", names="Gender", hole=0.45, title="Gender Distribution")

                    fig.update_traces(
                        textposition="inside",
                        textinfo="percent+label",
                        insidetextorientation="radial",
                        hovertemplate="%{label}<br>%{value}%<br>%{percent}<extra></extra>",
                    )

                    fig.update_layout(
                        showlegend=True,
                        legend_title_text="",
                        margin=dict(l=10, r=10, t=60, b=10),
                        title_x=0.02,
                    )
                    return fig

            with ui.nav_panel("Audience Territory"):

                @render_plotly
                def audience_territory():
                    df = follower_territory().copy()
                    df.columns = df.columns.str.strip()
                    df["Distribution"] = pd.to_numeric(df["Distribution"], errors="coerce") * 100
                    df = df.sort_values("Distribution", ascending=True)

                    fig = px.bar(
                        df,
                        x="Distribution",
                        y="Top territories",
                        orientation="h",
                        title="Audience by Territory (%)",
                        text="Distribution",
                    )

                    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                    fig.update_layout(
                        xaxis_title="Percentage of Audience",
                        yaxis_title="",
                        margin=dict(l=120, r=30, t=60, b=20),
                        plot_bgcolor="white",
                    )

                    fig.update_xaxes(showgrid=True)
                    fig.update_yaxes(showgrid=False)
                    return fig


with ui.card():
    ui.card_header("Day of The Week Stats")

    @render.data_frame
    def weekday_stats():
        return weekday_stats_dataframe()

    @render.ui
    def weekday_insights():
        engagement = best_day_by_metric("Engagement Rate %", "Engagement rate")
        return ui.HTML(
            f"""
            <p>
            {engagement}<br>
            <span style="color:#6b7280; font-size:0.9rem;">
                *This is based on scraped video data (all videos).
            </span>
            </p>
            """
        )
    


with ui.card():
    ui.card_header("Hour of Day Stats")

    @render.data_frame
    def hour_stats():
        return hour_stats_dataframe()

    @render.ui
    def hour_insights():
        best_views = best_hour_by_metric("Avg Views", "views")
        best_eng = best_hour_by_metric("Avg Engagement Rate %", "engagement")

        return ui.HTML(
            f"""
            <p>
            {best_views}<br>
            {best_eng}<br>
            <span style="color:#6b7280; font-size:0.9rem;">
                *Based on scraped videos (per-post metrics).
            </span>
            </p>
            """
        )