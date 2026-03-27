import streamlit as st
from datetime import datetime
import requests
import time
st.set_page_config(page_title="Earth Monitor", layout="wide")


#sidebar
option = st.sidebar.selectbox(
    "Select Metric",
    ["Temperature", "Wind", "CO2", "Sea Level", "All"]
)

cities = {
    "Austin": {"lat": 30.27, "lon": -97.74},
    "New York": {"lat": 40.71, "lon": -74.01}
}

city = st.sidebar.selectbox("City", ["Austin", "New York"])
refresh_rate = st.sidebar.slider("Refresh every seconds", 10, 300, 60)
if "last_run" not in st.session_state:
    st.session_state.last_run = 0

st.write(f"Monitoring: {city}")
col1, col2, col3, col4 = st.columns(4)

# placeholders (these update live)
temp_box = col1.empty()
wind_box = col2.empty()
co2_box = col3.empty()
sea_box = col4.empty()

status_box = st.empty()
chart = st.empty()
table_box = st.empty()
trend_box = st.empty()




if "temps" not in st.session_state:
    st.session_state.temps = []
    st.session_state.winds = []
    st.session_state.times = []
    st.session_state.co2_values = []
    st.session_state.sea_levels = []


def get_co2():
    url = "https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_daily_mlo.csv"
    response = requests.get(url)
    lines = response.text.splitlines()

    data_lines = []
    for line in lines:
        if not line.startswith("#"):
            data_lines.append(line)

    last_line = data_lines[-1]
    parts = last_line.split(",")

    year = parts[0]
    month = parts[1]
    day = parts[2]
    co2 = float(parts[3])

    return co2, f"{year}-{month}-{day}"

def get_sea_level():
    url = (
        "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"
        "?product=water_level"
        "&application=global_monitor"
        "&date=latest"
        "&station=8518750"
        "&time_zone=gmt"
        "&units=metric"
        "&datum=MSL"
        "&format=json"
    )

    response = requests.get(url, timeout=10)
    response.raise_for_status()
    data = response.json()

    sea_level = float(data["data"][0]["v"])
    timestamp = data["data"][0]["t"]

    return sea_level, timestamp

selected = cities[city]
map_data = {
    "lat": [selected["lat"]],
    "lon": [selected["lon"]]
}
st.map(map_data)

def get_weather(selected):
    url = "https://api.open-meteo.com/v1/forecast?latitude={selected['lat']}&longitude={selected['lon']}&current_weather=true"
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    data = response.json()
    temp = data["current_weather"]["temperature"]
    wind = data["current_weather"]["windspeed"]
    return temp, wind

def log_weather(current_time, city, wind, temp):
    with open("weather_log.txt", "a") as file:
        file.write(f"{current_time},{city},{temp},{wind}\n")

def trim_data():
    if len(st.session_state.temps) > 20:
        st.session_state.temps.pop(0)
        st.session_state.winds.pop(0)
        st.session_state.times.pop(0)

    if len(st.session_state.co2_values) > 20:
        st.session_state.co2_values.pop(0)

    if len(st.session_state.sea_levels) > 20:
        st.session_state.sea_levels.pop(0)

def update_session_data(current_time, temp, wind, co2, sea_level): 
    st.session_state.temps.append(temp)
    st.session_state.winds.append(wind)
    st.session_state.times.append(current_time)
    st.session_state.co2_values.append(co2)
    st.session_state.sea_levels.append(sea_level)


def render_metrics(temp, wind, co2, sea_level):
    if len(st.session_state.temps) > 1:
        temp_change = temp - st.session_state.temps[-2]
    else:
        temp_change = 0

    temp_box.metric("Temperature", temp, temp_change)

    if len(st.session_state.winds) > 1:
        wind_change = wind - st.session_state.winds[-2]
    else:
        wind_change = 0
    wind_box.metric("Wind", wind, wind_change)

    if len(st.session_state.co2_values) > 1:
        co2_change = co2 - st.session_state.co2_values[-2]
    else:
        co2_change = 0

    co2_box.metric("CO2 (ppm)", co2, co2_change)

    if len(st.session_state.sea_levels) > 1:
        sea_change = sea_level - st.session_state.sea_levels[-2]
    else:
        sea_change = 0

    sea_box.metric("Sea Level (m)", sea_level, sea_change)


def render_chart(option):
    if option == "Temperature":
        chart.line_chart(st.session_state.temps)
    elif option == "Wind":
        chart.line_chart(st.session_state.winds)
    elif option == "CO2":
        chart.line_chart(st.session_state.co2_values)
    elif option == "Sea Level":
        chart.line_chart(st.session_state.sea_levels)
    else:
        chart.line_chart({
            "Temperature": st.session_state.temps,
            "Wind": st.session_state.winds,
            "CO2": st.session_state.co2_values,
            "Sea Level": st.session_state.sea_levels
        })

def render_trend():
    if len(st.session_state.temps) > 1:
        if st.session_state.temps[-1] > st.session_state.temps[-2]:
            trend_box.write("Temperature rising 🔥")
        elif st.session_state.temps[-1] < st.session_state.temps[-2]:
            trend_box.write("Temperature dropping ❄️")
        else:
            trend_box.write("Temperature is steady 🌤️")



st.title("Weather Monitor Dashboard")
st.caption("Live environmental tracking for weather, CO2, and sea level")

st.markdown("### 📍 Location Overview")
st.write(f"Monitoring: **{city}**")
st.write(f"Today: **{time.strftime('%Y-%m-%d')}**")

st.markdown("### Current Status")

if time.time() - st.session_state.last_run > refresh_rate:
    st.session_state.last_run = time.time()

   
    url = f"https://api.open-meteo.com/v1/forecast?latitude={selected['lat']}&longitude={selected['lon']}&current_weather=true"

    try:
        temp,wind = get_weather(selected)
        st.write(f"{city}: {temp}°C, Wind {wind} km/h")
        co2, co2_date = get_co2()
        sea_level, sea_time = get_sea_level()

    except Exception as e:
        trend_box.write(f"Error: {e}")
        st.stop()

    current_time = time.strftime("%H:%M:%S")
    
    log_weather(current_time, city, wind, temp)

    status_box.write(f"Date: {time.strftime('%Y-%m-%d')} | Last updated: {current_time}")

    update_session_data(current_time, temp, wind, co2, sea_level)
    trim_data()

    render_metrics(temp, wind, co2, sea_level)

    st.markdown("###Live Chart")
    render_chart(option)
    render_trend()

    st.markdown("### Recent Readings")
    table_box.dataframe({
        "Time": st.session_state.times[-5:],
        "Temperature": st.session_state.temps[-5:],
        "Wind": st.session_state.winds[-5:]
    })

    time.sleep(refresh_rate)
    st.rerun()
else:
    st.write("Waiting for next update...")