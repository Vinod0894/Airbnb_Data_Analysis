import pandas as pd
import pymongo
import streamlit as st
import plotly.express as px
from streamlit_option_menu import option_menu
from PIL import Image
import requests
from pymongo import MongoClient
from bson.json_util import loads

# Page Configuration
icon = Image.open("bnb.png")
st.set_page_config(
    page_title="Airbnb Data Visualization | By Vinod",
    page_icon=icon,
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={'About': "# Created by Vinod R. Data sourced via MongoDB Atlas."}
)

# Sidebar Navigation
with st.sidebar:
    selected = option_menu(
        "Menu", ["Home", "Overview", "Explore"], 
        icons=["house", "graph-up-arrow", "bar-chart-line"],
        menu_icon="menu-button-wide",
        default_index=0,
        styles={
            "nav-link": {"font-size": "20px", "text-align": "left", "margin": "-2px", "--hover-color": "#FF5A5F"},
            "nav-link-selected": {"background-color": "#FF5A5F"}
        }
    )

# Remote dataset mirror
DATA_URL = "https://raw.githubusercontent.com/neelabalan/mongodb-sample-dataset/main/sample_airbnb/listingsAndReviews.json"

# Ingest and load to local Mongo instance
response = requests.get(DATA_URL, timeout=60)
response.raise_for_status()

documents = []
for line in response.text.strip().split("\n"):
    if line.strip():
        documents.append(loads(line))

client = MongoClient("mongodb://localhost:27017/")
db = client["sample_airbnb"]
coll = db["listingsAndReviews"]

coll.delete_many({})
if documents:
    coll.insert_many(documents)

# Load CSV layer for analytical performance
df = pd.read_csv('Airbnb_data.csv')

# --- HOME PAGE ---
if selected == "Home":
    st.image("title.png")
    col1, col2 = st.columns(2, gap='medium')
    col1.markdown("## :blue[Domain] : Travel Industry, Property Management and Tourism")
    col1.markdown("## :blue[Technologies used] : Python, Pandas, Plotly, Streamlit, MongoDB")
    col1.markdown("## :blue[Overview] : Analyze Airbnb listings data, handle preprocessing routines, and isolate distribution, pricing structure, and geographic trends.")
    col2.image("home.png")
    
# --- OVERVIEW PAGE ---
if selected == "Overview":
    tab1, tab2 = st.tabs(["📝 RAW DATA", "🚀 INSIGHTS"])
    
    # Database inspection controls
    with tab1:
        col1, col2 = st.columns(2)
        if col1.button("View Single Document (JSON)"):
            col1.write(coll.find_one())
        if col2.button("Preview Cleaned Dataframe"):
            col2.dataframe(df.head(100))
       
    # Aggregations & distributions
    with tab2:
        country = st.sidebar.multiselect('Select a Country', sorted(df.Country.unique()), sorted(df.Country.unique()))
        prop = st.sidebar.multiselect('Select Property_type', sorted(df.Property_type.unique()), sorted(df.Property_type.unique()))
        room = st.sidebar.multiselect('Select Room_type', sorted(df.Room_type.unique()), sorted(df.Room_type.unique()))
        price = st.slider('Select Price Range', df.Price.min(), df.Price.max(), (df.Price.min(), df.Price.max()))
        
        query = f'Country in {country} & Room_type in {room} & Property_type in {prop} & Price >= {price[0]} & Price <= {price[1]}'
        col1, col2 = st.columns(2, gap='medium')
        
        with col1:
            # Property Breakdown
            df1 = df.query(query).groupby(["Property_type"]).size().reset_index(name="Listings").sort_values(by='Listings', ascending=False)[:10]
            fig = px.bar(df1, title='Top 10 Property Types', x='Listings', y='Property_type', orientation='h', color='Property_type')
            st.plotly_chart(fig, use_container_width=True) 
        
            # Top performing Hosts
            df2 = df.query(query).groupby(["Host_name"]).size().reset_index(name="Listings").sort_values(by='Listings', ascending=False)[:10]
            fig = px.bar(df2, title='Top 10 Hosts with Highest Listings', x='Listings', y='Host_name', orientation='h', color='Host_name')
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Room configurations mix
            df1 = df.query(query).groupby(["Room_type"]).size().reset_index(name="counts")
            fig = px.pie(df1, title='Total Listings by Room Type', names='Room_type', values='counts', color_discrete_sequence=px.colors.sequential.Rainbow)
            fig.update_traces(textposition='outside', textinfo='value+label')
            st.plotly_chart(fig, use_container_width=True)
            
            # Global presence map
            country_df = df.query(query).groupby(['Country'], as_index=False)['Name'].count().rename(columns={'Name': 'Total_Listings'})
            fig = px.choropleth(country_df, title='Total Listings by Country', locations='Country', locationmode='country names', color='Total_Listings', color_continuous_scale=px.colors.sequential.Plasma)
            st.plotly_chart(fig, use_container_width=True)
        
# --- EXPLORE PAGE ---
if selected == "Explore":
    st.markdown("## Explore more about the Airbnb data")
    
    country = st.sidebar.multiselect('Select a Country', sorted(df.Country.unique()), sorted(df.Country.unique()))
    prop = st.sidebar.multiselect('Select Property_type', sorted(df.Property_type.unique()), sorted(df.Property_type.unique()))
    room = st.sidebar.multiselect('Select Room_type', sorted(df.Room_type.unique()), sorted(df.Room_type.unique()))
    price = st.slider('Select Price Range', df.Price.min(), df.Price.max(), (df.Price.min(), df.Price.max()))
    
    query = f'Country in {country} & Room_type in {room} & Property_type in {prop} & Price >= {price[0]} & Price <= {price[1]}'
    
    st.markdown("## Price Analysis")
    col1, col2 = st.columns(2, gap='medium')
    
    with col1:
        # Cost metrics by space configuration
        pr_df = df.query(query).groupby('Room_type', as_index=False)['Price'].mean().sort_values(by='Price')
        fig = px.bar(data_frame=pr_df, x='Room_type', y='Price', color='Price', title='Avg Price in each Room type')
        st.plotly_chart(fig, use_container_width=True)
        
        st.markdown("## Availability Analysis")
        
        # Operational limits / seasonal window spreads
        fig = px.box(data_frame=df.query(query), x='Room_type', y='Availability_365', color='Room_type', title='Availability by Room_type')
        st.plotly_chart(fig, use_container_width=True)
        
    with col2:
        # Geo pricing clusters
        country_df = df.query(query).groupby('Country', as_index=False)['Price'].mean()
        fig = px.scatter_geo(data_frame=country_df, locations='Country', color='Price', hover_data=['Price'], locationmode='country names', size='Price', title='Avg Price in each Country', color_continuous_scale='agsunset')
        st.plotly_chart(fig, use_container_width=True)
        
        # Geo booking availability variance
        country_avail = df.query(query).groupby('Country', as_index=False)['Availability_365'].mean()
        country_avail.Availability_365 = country_avail.Availability_365.astype(int)
        fig = px.scatter_geo(data_frame=country_avail, locations='Country', color='Availability_365', hover_data=['Availability_365'], locationmode='country names', size='Availability_365', title='Avg Availability in each Country', color_continuous_scale='agsunset')
        st.plotly_chart(fig, use_container_width=True)