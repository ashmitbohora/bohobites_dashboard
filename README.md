# BohoBites Dashboard

An interactive creator analytics dashboard built to analyze TikTok
Studio export data and generate actionable insights for content
strategy, audience growth, and engagement optimization.

This project powers the **BohoBites** creator brand analytics system and
transforms raw TikTok CSV exports into a structured, decision-driven
dashboard using Python and Shiny.

------------------------------------------------------------------------

## 🚀 Features

### 📊 Performance Analytics

-   KPI cards for:
    -   Engagement Rate
    -   Returning Viewers %
    -   Profile Conversion %
-   Rolling timeframe analysis (30 / 60 / 90 / 180 / 365 days)
-   Time-series visualizations for growth and performance tracking

### 🎥 Content Intelligence

-   Full video performance table
-   Top 10 engagement videos
-   Bottom 10 engagement videos
-   Derived KPIs:
    -   Engagement Rate %
    -   Returning Viewer %
    -   Profile Conversion %

### 👥 Audience Analytics

-   Hourly activity heatmap (follower activity by day/hour)
-   Gender distribution visualization
-   Territory distribution analysis
-   Ranked geographic audience breakdown

### 📅 Strategy Optimization

-   Day-of-week performance modeling
-   Automated weekday insights:
    -   Best day for engagement
    -   Best day for returning viewers
    -   Best day for profile conversion

> ⚠️ **Data Limitation Note:**\
> TikTok Studio exports may not return all videos even when requesting a
> 365‑day range. Some analytics are based on partial export data.

------------------------------------------------------------------------

## 🧠 Data Pipeline

The system automatically: 
1. Ingests multiple TikTok Studio exports\
2. Normalizes inconsistent date formats\
3. Repairs missing year data\
4. Merges multi-source datasets\
5. Builds derived metrics\
6. Constructs KPI models\
7. Generates analytics-ready structures

------------------------------------------------------------------------

## 📁 Required Final Structure

```text

Data/
├── Content.csv
├── Overview.csv
├── Viewers.csv
└── Followers/
    ├── FollowerActivity.csv
    ├── FollowerGender.csv
    ├── FollowerHistory.csv
    └── FollowerTopTerritories.csv
    
```
If the filenames or folder names do not match exactly, the app will not
load the data.



------------------------------------------------------------------------

## 📥 How To Get Your Data From TikTok Studio

To run this dashboard with your own data, you must export directly from
**TikTok Studio**.

### Step-by-step:

1.  Go to **TikTok Studio**
2.  Click **Analytics** in the sidebar
3.  Select the **Overview** tab
4.  Set the date range to **Last 365 days**
5.  Click **Download data** → Export CSV

Then repeat this process for each tab: - **Content** - **Viewers** -
**Followers**

⚠️ TikTok does NOT export all data at once.\
You must manually export each tab separately.

### File Naming Rules (CRITICAL)

TikTok downloads files automatically — you must verify that the filenames match exactly.

-   `Content.csv`
-   `Overview.csv`
-   `Viewers.csv`
-   Folder: `Followers/`
    -   `FollowerActivity.csv`
    -   `FollowerGender.csv`
    -   `FollowerHistory.csv`
    -   `FollowerTopTerritories.csv`

The system depends on exact filenames and structure.

------------------------------------------------------------------------

## 🛠 Tech Stack

-   **Python**
-   **Pandas**
-   **Shiny for Python**
-   **Plotly**
-   **NumPy**

------------------------------------------------------------------------

## 📦 Installation

``` bash
pip install -r requirements.txt
```

------------------------------------------------------------------------

## ▶️ Run the Dashboard

``` bash
shiny run app.py
```

------------------------------------------------------------------------

## 🎯 Purpose

This dashboard is designed as a **real-world creator analytics
platform**, not a demo project.

It supports:
- Content strategy optimization  
- Audience growth modeling  
- Posting-time optimization  
- Engagement engineering  
- Retention analysis  
- Creator monetization readiness

Built for long-term scaling into:
- Multi-account analytics  
- Automated exports  
- Creator growth tooling  
- Brand partnership analytics


------------------------------------------------------------------------

## 🧩 Future Expansion

-   API ingestion
-   Automated TikTok export sync
-   Machine learning performance prediction
-   Recommendation engine for posting strategy
-   Creator growth scoring model
-   Sponsorship analytics
-   Revenue attribution modeling

------------------------------------------------------------------------

## 📌 Author

Built by **Ashmit Bohora**
Founder -- BohoBites Analytics Platform

------------------------------------------------------------------------

## 📝 Disclaimer

This project is for educational, analytical, and research purposes using
creator-owned data.
Not affiliated with TikTok.
