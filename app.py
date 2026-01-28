from pathlib import Path

import pandas as pd
import plotly.express as px 
import plotly.graph_objects as go

import numpy as np

from shiny import reactive
from shiny.express import ui, render, input
from shinywidgets import render_plotly



path = Path(__file__).parent

Data_Dir = path / "Data"


#Processing Python Code

@reactive.calc
def all_data():

    content_df = pd.read_csv(Data_Dir / "Content.csv")
    overview_df = pd.read_csv(Data_Dir / "Overview.csv")
    viewers_df = pd.read_csv(Data_Dir / "Viewers.csv")
    follower_history_df = pd.read_csv(Data_Dir / "Followers" / "FollowerHistory.csv")


    current_year = pd.Timestamp.now().year

    content_df.rename(columns={"Post time" : "Date"}, inplace= True)
    content_df["Date"] = pd.to_datetime(content_df["Date"], format = "%B %d")
    overview_df["Date"] = pd.to_datetime(overview_df["Date"], format = "%B %d")
    viewers_df["Date"] = pd.to_datetime(viewers_df["Date"], format = "%B %d")
    follower_history_df["Date"] = pd.to_datetime(follower_history_df["Date"], format = "%B %d")

    merged_data = pd.merge(viewers_df, overview_df, on="Date", how="inner").merge(right=content_df, on= "Date", how="left").merge(right=follower_history_df, on= "Date", how="left")


    merged_data["Total Viewers"] = merged_data["Total Viewers"].replace("undefined", pd.NA)
    merged_data = merged_data[merged_data["Total Viewers"].notna()]

    date_of_data = pd.to_datetime(merged_data["Date"].iloc[-1])

    ## Fix the date 
    for i, date in merged_data["Date"].items():
        if (date > date_of_data):
            new_date = date.replace(year = (current_year - 1))
        else:
            new_date = date.replace(year = (current_year))
        
        merged_data.loc[i, "Date"] = new_date

    merged_data["Total Viewers"] = pd.to_numeric(merged_data["Total Viewers"], errors="coerce")
    merged_data["Better_Date"] = merged_data["Date"].dt.strftime("%b %-d")

    merged_data = merged_data.sort_values( by="Date", ascending= True).reset_index(drop = True)

    merged_data["Followers"] = pd.to_numeric(merged_data["Followers"], errors="coerce")
    merged_data["Followers"] = merged_data["Followers"].ffill()

    merged_data["Difference in followers from previous day"] = (
        pd.to_numeric(merged_data["Difference in followers from previous day"], errors="coerce")
        .fillna(0)
    )


    merged_data["Post Day"] = merged_data["Video title"].notna()


    # KPI Data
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




    ## Make the numerica data into numerical

    metric_cols = [
        "Video Views",
        "Profile Views",
        "Likes",
        "Comments",
        "Shares",
        "New Viewers",
        "Returning Viewers",
        "Total Viewers",
        "Engagement Rate %",
        "Returning Viewers %",
        "Profile Conversion %",
        "Followers", 
        "Difference in followers from previous day"
    ]


    for col in metric_cols:
        merged_data[col] = pd.to_numeric(merged_data[col], errors = "coerce")

    return merged_data

def load_and_merge():

    merged_data = all_data()
    daysTimeframe = int(input.daysTimeframe())

    return merged_data.tail(daysTimeframe)


def videos_dataframe():
    df = load_and_merge()
    videos_df = df[df["Post Day"] == True]
    return videos_df


def weekday_stats_dataframe():
    df = videos_dataframe()
    
    cols_to_drop = [
        "Total Viewers",
        "New Viewers",
        "Returning Viewers",
        "Video Views",
        "Profile Views",
        "Likes",
        "Comments",
        "Shares",
        "Time",
        "Post Day"
    ]

    cleaner_video_df = df.drop(columns=cols_to_drop, errors="ignore")

    percent_cols = [
        "Engagement Rate %",
        "Returning Viewers %",
        "Profile Conversion %"
    ]

    cleaner_video_df[percent_cols] = cleaner_video_df[percent_cols]
    cleaner_video_df["Weekday"] = cleaner_video_df["Date"].dt.day_name()

    # Group
    out = cleaner_video_df.groupby("Weekday", as_index=False).agg(
        **{
            "Number of Posts": ("Video link", "nunique"),
            "Engagement Rate %": ("Engagement Rate %", "mean"),
            "Returning Viewers %": ("Returning Viewers %", "mean"),
            "Profile Conversion %": ("Profile Conversion %", "mean"),
            "Total views": ("Total views", "mean"),
            "Total likes": ("Total likes", "mean"),
            "Total comments": ("Total comments", "mean"),
            "Total shares": ("Total shares", "mean"),
        }
    ).round(2)

    order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    out["Weekday"] = pd.Categorical(out["Weekday"], categories=order, ordered=True)
    out = out.sort_values("Weekday")

    return out


def best_day_by_metric(metric_col, label):
    stats = weekday_stats_dataframe()

    best_row = stats.loc[stats[metric_col].idxmax()]
    best_day = best_row["Weekday"]
    best_value = round(best_row[metric_col], 2)

    return f"Post on {best_day} to increase {label.title()}."


def decision_log(new_row=None):
    path = Data_Dir / "DecisionLog.csv"


    try:
        df = pd.read_csv(path)
    except FileNotFoundError:
        df = pd.DataFrame(
            columns=[
                "Date",
                "Insight",
                "Action",
                "Metric Tested",
                "Before (Median)",
                "After (Post)",
                "Result",
                "Notes",
            ]
        )
        df.to_csv(path, index=False)

    if new_row is not None:
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        df.to_csv(path, index=False)

    return df


def style_fig(fig):
    fig.update_layout(
        hoverlabel = dict(
            bgcolor = "white"
        ),
        template = "plotly_white",
    )

    fig.update_xaxes(
        showgrid = False
    )

    fig.update_yaxes(
        gridcolor = "rgba(0,0,0,0.08)"
    )


    fig.update_traces(
        line = dict(
            width = 2,
        )
    )

    
    for tr in fig.data:
        if tr.type == "scatter":
            tr.line.shape = "spline"

    return fig


def stat_overview(df, title, colname):
    x = df[colname].sum()
    return ui.div(
        ui.div(f"{title}", class_ = "stat-title"),
        ui.div(f"{x}", class_ = "stat-value"),
        ui.div("change in data, WIP"),
        class_ = "stat-card"
    )


def stat_card_overview(df, title, colname):
    window = int(input.daysTimeframe())

    recent = df.tail(window)
    previous = df.iloc[-(window*2):-window] if len(df) >= window*2 else df.iloc[0:0]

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
    previous = df.iloc[-(window*2):-window]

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
        theme="bg-light"
    )


def follower_activity():
    follower_activity_df = pd.read_csv(Data_Dir / "Followers" / "FollowerActivity.csv")


    return follower_activity_df

def follower_gender():
    follower_gender_df = pd.read_csv(Data_Dir / "Followers" / "FollowerGender.csv")


    return follower_gender_df



def follower_territory():
    follower_gender_df = pd.read_csv(Data_Dir / "Followers" / "FollowerTopTerritories.csv")
    return follower_gender_df





ui.tags.style("""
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

def kpi_card_number(df, title):
    post_df = df[df["Post Day"] == True]

    return post_df[title].mean()
    
def videos_df():
    df = videos_dataframe()
    cols_to_drop = [
        "Total Viewers",
        "New Viewers",
        "Returning Viewers",
        "Video Views",
        "Profile Views",
        "Likes",
        "Comments",
        "Shares",
        "Time",
        "Post Day"
    ]
    cleaner_video_df = df.drop(columns= cols_to_drop, errors= "ignore")

    percent_cols = [
        "Engagement Rate %",
        "Returning Viewers %",
        "Profile Conversion %"
    ]


    cleaner_video_df[percent_cols] = cleaner_video_df[percent_cols].round(2)
    cleaner_video_df["Weekday"] = cleaner_video_df["Date"].dt.weekday < 5


    return cleaner_video_df

def weekday_table_stats(df):
    return df.groupby(["Weekday"]).agg({
            "Engagement Rate %": "mean",
            "Total views": "mean",
            "Total likes": "mean",
            "Total comments": "mean",
            "Total shares": "mean",
        }).round(2).reset_index()

def video_table_setup(df):
    MAX_LEN = 70

    df["Video title"] = (
        df["Video title"]
        .astype(str)
        .apply(lambda x: x if len(x) <= MAX_LEN else x[:MAX_LEN] + "…")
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
                        "Date","Title","Link","Likes","Comments","Shares",
                        "Views","Engagement Rate %","Returning Viewers %","Profile Conversion %"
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
                        df["Video link"].tolist(),
                        df["Total likes"].tolist(),
                        df["Total comments"].tolist(),
                        df["Total shares"].tolist(),
                        df["Total views"].tolist(),
                        df["Engagement Rate %"].tolist(),
                        df["Returning Viewers %"].tolist(),
                        df["Profile Conversion %"].tolist()
                    ],
                    fill_color=cell_fill,
                    font=dict(color="#0f172a", size=11),
                    align="left",
                    height=36,
                    line_color="rgba(15, 23, 42, 0.06)",
                )
            )
        ]
    )

    fig.update_layout(
        margin=dict(l=10, r=10, t=8, b=8),
        paper_bgcolor="white",
        plot_bgcolor="white",
    )

    return fig



# Actual UI below

ui.head_content(
    ui.tags.link(
        rel="stylesheet",
        href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/7.0.1/css/all.min.css"
    )
)




ui.input_selectize("daysTimeframe",
                   "Timeframe",
                   {"30" :"Past 30 Days", 
                    "60" : "Past 60 Days", 
                    "90" : "Past 90 Days", 
                    "180" : "Past 180 Days", 
                    "365" : "Past 365 Days"},
                    selected= "30"
                )


with ui.navset_card_tab(id="bigger_tab"):  

    # KPI and Overview
    with ui.nav_panel("Overview"):

        # KPI Cards
        with ui.layout_columns():

 
            with ui.card():
                ui.card_header("Engagement Rate %")
                @render.ui
                def engagement_text():
                    df = load_and_merge()
                    value = kpi_card_number(df, 'Engagement Rate %')
                    days = int(input.daysTimeframe())
                    return ui.div(
                        ui.h1(f"{value:.2f}%"),
                        ui.p(f"Avg past {days} days", style="color: #6b7280; font-size: 0.85rem;")
                    )
            with ui.card():
                ui.card_header("Returning Viewers %")
                @render.ui
                def returning_text():
                    df = load_and_merge()
                    value = kpi_card_number(df, 'Returning Viewers %')
                    days = int(input.daysTimeframe())
                    return ui.div(
                        ui.h1(f"{value:.2f}%"),
                        ui.p(f"Avg past {days} days", style="color: #6b7280; font-size: 0.85rem;")
                    )
            with ui.card():
                ui.card_header("Profile Conversion %")
                @render.ui
                def profile_text():
                    df = load_and_merge()
                    value = kpi_card_number(df, 'Profile Conversion %')
                    days = int(input.daysTimeframe())
                    return ui.div(
                        ui.h1(f"{value:.2f}%"),
                        ui.p(f"Avg past {days} days", style="color: #6b7280; font-size: 0.85rem;")
                    )


        #Overview Graph
        with ui.navset_card_tab(id="overview_tab"):

            with ui.nav_panel("Overall Graph"):

                @render_plotly
                def overview_graph_all():
                    df = load_and_merge()
                    daysTimeframe = int(input.daysTimeframe())
                    num_ticks = 10
                    if (daysTimeframe == 365):
                        df["Better_Date"] = df["Date"].dt.strftime("%b %-d, %Y")
                        num_ticks = 8

                    fig = px.line(
                        df,
                        x = "Better_Date",
                        y = ["Video Views","Followers","Profile Views", "Likes", "Comments", "Shares"]
                    )


                    fig.update_xaxes(
                        tickangle= 0,
                        nticks = num_ticks,
                        title_text = "Date"
                    )

                    fig.update_yaxes(
                        title_text = "Video Views",
                        tickformat = ","
                    )

                    fig.update_traces(
                        hovertemplate="Date: %{x} <br> Value: %{y}"
                    )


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
                    if (daysTimeframe == 365):
                        df["Better_Date"] = df["Date"].dt.strftime("%b %-d, %Y")
                        num_ticks = 8

                    fig = px.area(
                        df,
                        x = "Better_Date",
                        y = "Video Views"
                    )


                    fig.update_xaxes(
                        tickangle= 0,
                        nticks = num_ticks,
                        title_text = "Date"
                    )

                    fig.update_yaxes(
                        title_text = "Video Views",
                        tickformat = ","
                    )

                    fig.update_traces(
                        hovertemplate="Date: %{x} <br> Views: %{y}"
                    )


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
                    if (daysTimeframe == 365):
                        df["Better_Date"] = df["Date"].dt.strftime("%b %-d, %Y")
                        num_ticks = 8

                    fig = px.area(
                        df,
                        x = "Better_Date",
                        y = "Followers"
                    )


                    fig.update_xaxes(
                        tickangle= 0,
                        nticks = num_ticks,
                        title_text = "Date"
                    )

                    fig.update_yaxes(
                        title_text = "Followers",
                        tickformat = ","
                    )

                    fig.update_traces(
                        hovertemplate="Date: %{x} <br> Followers: %{y}"
                    )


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
                    if (daysTimeframe == 365):
                        df["Better_Date"] = df["Date"].dt.strftime("%b %-d, %Y")
                        num_ticks = 8

                    fig = px.area(
                        df,
                        x = "Better_Date",
                        y = "Profile Views"
                    )


                    fig.update_xaxes(
                        tickangle= 0,
                        nticks = num_ticks,
                        title_text = "Date"
                    )

                    fig.update_yaxes(
                        title_text = "Profile Views",
                        tickformat = ","
                    )

                    fig.update_traces(
                        hovertemplate="Date: %{x} <br> Profile Views: %{y}"
                    )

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
                    if (daysTimeframe == 365):
                        df["Better_Date"] = df["Date"].dt.strftime("%b %-d, %Y")
                        num_ticks = 8

                    fig = px.area(
                        df,
                        x = "Better_Date",
                        y = "Likes"
                    )


                    fig.update_xaxes(
                        tickangle= 0,
                        nticks = num_ticks,
                        title_text = "Date"
                    )

                    fig.update_yaxes(
                        title_text = "Likes",
                        tickformat = ","
                    )


                    fig.update_traces(
                        hovertemplate="Date: %{x} <br> Likes: %{y}"
                    )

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
                    if (daysTimeframe == 365):
                        df["Better_Date"] = df["Date"].dt.strftime("%b %-d, %Y")
                        num_ticks = 8

                    fig = px.area(
                        df,
                        x = "Better_Date",
                        y = "Comments"
                    )


                    fig.update_xaxes(
                        tickangle= 0,
                        nticks = num_ticks,
                        title_text = "Date"
                    )

                    fig.update_yaxes(
                        title_text = "Comments",
                        tickformat = ","
                    )

                    fig.update_traces(
                        hovertemplate="Date: %{x} <br> # of Comments: %{y}"
                    )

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
                    if (daysTimeframe == 365):
                        df["Better_Date"] = df["Date"].dt.strftime("%b %-d, %Y")
                        num_ticks = 8

                    fig = px.area(
                        df,
                        x = "Better_Date",
                        y = "Shares"
                    )


                    fig.update_xaxes(
                        tickangle= 0,
                        nticks = num_ticks,
                        title_text = "Date"
                    )

                    fig.update_yaxes(
                        title_text = "Shares",
                        tickformat = ","
                    )


                    fig.update_traces(
                        hovertemplate="Date: %{x} <br> Shares: %{y}"
                    )

                    style_fig(fig)

                    return fig
    

    with ui.nav_panel("Viewers"):

        # Viewers Cards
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
                        ui.p(f"Total past {days} days", style="color: #6b7280; font-size: 0.85rem;")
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
                        ui.p(f"Total past {days} days", style="color: #6b7280; font-size: 0.85rem;")
                    ) 
            with ui.card():
                ui.card_header("Conversion %")
                @render.ui
                def conversion_text():
                    df = load_and_merge()
                    days = int(input.daysTimeframe())
                    text = kpi_card_number(df, 'Returning Viewers %')
                    return ui.div(
                        ui.h1(f"{text:,.2f}%"),
                        ui.p(f"Avg past {days} days", style="color: #6b7280; font-size: 0.85rem;")
                    ) 


        # Viewers Graph
        with ui.navset_card_tab(id="viewers_tab"): 
            with ui.nav_panel("Viewers Data"):
            
                @render_plotly
                def viewers_data():
                    df = load_and_merge()
                    daysTimeframe = int(input.daysTimeframe())
                    num_ticks = 10
                    if (daysTimeframe == 365):
                        df["Better_Date"] = df["Date"].dt.strftime("%b %-d, %Y")
                        num_ticks = 8

                    fig = px.line(
                        df,
                        x = "Better_Date",
                        y = ["Returning Viewers", "New Viewers", "Total Viewers"]
                    )



                    fig.update_xaxes(
                        tickangle= 0,
                        nticks = num_ticks,
                        title_text = "Date"
                    )

                    fig.update_yaxes(
                        title_text = "Viewers",
                        tickformat = ","
                    )

                    fig.update_traces(
                        hovertemplate="Date: %{x} <br> Views: %{y}"
                    )

                    fig.update_layout(legend_title_text="Viewer Type")

                    style_fig(fig)

                    return fig



    with ui.nav_panel("Videos"):  
        

        with ui.navset_card_tab(id="videos_tab"): 
            with ui.nav_panel("Videos Data"):
                @render_plotly
                def videos_data():
                    df  = videos_df().copy()
                    df = df.sort_values(by = "Date", ascending= False)
                    return video_table_setup(df)
                

            with ui.nav_panel("Top 10 Engagement"):
                @render_plotly
                def top_10_engagement():
                    df = videos_df().copy()
                    df.sort_values(by  = "Engagement Rate %", ascending = False, inplace= True)
                    df = df.head(10)

                    return video_table_setup(df)



            with ui.nav_panel("Bottom 10 Engagement"):
                @render_plotly
                def bottom_10_engagement():
                    df = videos_df().copy()
                    df.sort_values(by  = "Engagement Rate %", ascending = True, inplace= True)
                    df = df.head(10)
                    return video_table_setup(df)


    with ui.nav_panel("Audience"):
        with ui.navset_card_tab(id="audience_history_tab"): 
            with ui.nav_panel("Audience History"):

                @render_plotly
                def audience_history():
                    df = follower_activity()
                    df.loc[df["Active followers"] == 0, "Active followers"] = pd.NA

                    heat = df.pivot_table(
                        index="Date",
                        columns="Hour",
                        values="Active followers",
                        aggfunc="mean"
                    )

                    heat = heat.replace([np.inf, -np.inf], np.nan)
                    heat = heat.astype(object).where(heat.notna(), None)

                    fig = px.imshow(
                        heat,
                        aspect="auto",
                        labels=dict(x="Hour", y="Date", color="Active Followers"),
                        color_continuous_scale="Turbo", 
                    )

                    fig.update_xaxes(dtick=1)
                    fig.update_layout(
                        title="Audience Activity by Hour",
                        margin=dict(l=10, r=10, t=40, b=10)
                    )

                    
                    return fig
                
            with ui.nav_panel("Audience Gender"):

                @render_plotly
                def audience_gender():
                    df = follower_gender()
                    fig = px.pie(
                        df,
                        values="Distribution",
                        names="Gender",
                        hole=0.45,
                        title="Gender Distribution"
                    )

                    fig.update_traces(
                        textposition="inside",
                        textinfo="percent+label",
                        insidetextorientation="radial",
                        hovertemplate="%{label}<br>%{value}%<br>%{percent}<extra></extra>"
                    )

                    fig.update_layout(
                        showlegend=True,
                        legend_title_text="",
                        margin=dict(l=10, r=10, t=60, b=10),
                        title_x=0.02
                    )
                    return fig
                
            with ui.nav_panel("Audience Territory"):

                @render_plotly
                def audience_territory():
                    df = follower_territory().copy()

                    # Clean
                    df.columns = df.columns.str.strip()
                    df["Distribution"] = pd.to_numeric(df["Distribution"], errors="coerce") * 100

                    # Sort by size
                    df = df.sort_values("Distribution", ascending=True)

                    # Horizontal ranked bars
                    fig = px.bar(
                        df,
                        x="Distribution",
                        y="Top territories",
                        orientation="h",
                        title="Audience by Territory (%)",
                        text="Distribution"
                    )

                    # Labels + formatting
                    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")

                    fig.update_layout(
                        xaxis_title="Percentage of Audience",
                        yaxis_title="",
                        margin=dict(l=120, r=30, t=60, b=20),
                        plot_bgcolor="white"
                    )

                    fig.update_xaxes(showgrid=True)
                    fig.update_yaxes(showgrid=False)

                    return fig







## Day of the week Stats
with ui.card():
    ui.card_header("Day of The Week Stats")
    @render.data_frame
    def weekday_stats():
        return weekday_stats_dataframe()

    @render.ui
    def weekday_insights():
        engagement = best_day_by_metric("Engagement Rate %", "Engagement rate")
        returning = best_day_by_metric("Returning Viewers %", "Returning viewers")
        conversion = best_day_by_metric("Profile Conversion %", "Profile conversion")

        return ui.HTML(
            f"""
            <p>
            {engagement}<br>
            {returning}<br>
            {conversion}<br>
            <span style="color:#6b7280; font-size:0.9rem;">
                *Note that this isn’t based on all the videos (TikTok export returned only 15 videos even with a 365-day range).
            </span>
            </p>
            """
        )





