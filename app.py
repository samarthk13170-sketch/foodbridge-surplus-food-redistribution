import streamlit as st

# Page configuration
st.set_page_config(
    page_title="FoodBridge",
    page_icon="🍱",
    layout="wide"
)

# Main heading
st.title("🍱 FoodBridge")

st.subheader(
    "AI-Powered Surplus Food Identification "
    "and Redistribution Platform"
)

# Introduction
st.write(
    "Connecting food donors with NGOs "
    "to reduce food waste and support communities."
)

st.divider()

# Welcome section
st.header("Welcome to FoodBridge")

st.write(
    "Our platform helps restaurants, hotels, "
    "and event organizers redistribute surplus food "
    "through verified NGOs."
)

st.info("Application development is in progress.")

st.success("FoodBridge project setup completed!")