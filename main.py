import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from numpy.random import default_rng as rng

tab_names = ["Text", "Magic","Widgets", "Data elements","Charts","Containers"]
tabs = dict(zip(tab_names,st.tabs(tab_names)))
with tabs["Text"]:
    st.write("st.write")
    st.subheader("st.subheader")
    st.header("st.header")
    st.title("st.title")
    st.markdown("## st.markdown is *cool*")

    st.caption("st.caption")
    st.badge("st.badge")
    st.code("print('st.code')")
with tabs["Magic"]:
    df = pd.DataFrame({'col1': [1, 2, 3]})
    df  # 👈 Draw the dataframe

    # Also works with most supported chart types

    arr = np.random.normal(1, 1, size=100)
    fig, ax = plt.subplots()
    ax.hist(arr, bins=20)

    fig  # 👈 Draw a Matplotlib chart

with tabs["Widgets"]:
    st.button("Reset", type="primary")
    if st.button("Say hello"):
        st.write("Why hello there")
    else:
        st.write("Goodbye")

    if st.button("Aloha", type="tertiary"):
        st.write("Ciao")
    st.divider()
    agree = st.checkbox("I agree")

    if agree:
        st.write("Great!")

    option = st.selectbox(
        "How would you like to be contacted?",
        ("Email", "Home phone", "Mobile phone"),
        index=None,
        placeholder="Select contact method...",
    )

    st.write("You selected:", option)

    options = st.multiselect(
        "What are your favorite colors?",
        ["Green", "Yellow", "Red", "Blue"],
        default=["Yellow", "Red"],
    )

    st.write("You selected:", options)

    genre = st.radio(
        "What's your favorite movie genre",
        [":rainbow[Comedy]", "***Drama***", "Documentary :movie_camera:"],
        captions=[
            "Laugh out loud.",
            "Get the popcorn.",
            "Never stop learning.",
        ],
    )

    if genre == ":rainbow[Comedy]":
        st.write("You selected comedy.")
    else:
        st.write("You didn't select comedy.")

    st.divider()
    title = st.text_input("Movie title", "Life of Brian")
    st.write("The current movie title is", title)

    number = st.number_input("Insert a number")
    st.write("The current number is ", number)

    txt = st.text_area(
        "Text to analyze",
        "It was the best of times, it was the worst of times, it was the age of "
        "wisdom, it was the age of foolishness, it was the epoch of belief, it "
        "was the epoch of incredulity, it was the season of Light, it was the "
        "season of Darkness, it was the spring of hope, it was the winter of "
        "despair, (...)",
    )

    st.write(f"You wrote {len(txt)} characters.")

    from datetime import date

    d = st.date_input("When's your birthday", date(2019, 7, 6))
    st.write("Your birthday is:", d)

with tabs["Data elements"]:
    df = pd.DataFrame(
        rng(0).standard_normal((10, 20)), columns=("col %d" % i for i in range(20))
    )
    st.dataframe(df)
    st.dataframe(df.style.highlight_max(axis=0))
    st.metric(
       "Trend", 10, 0.5, chart_data=df, chart_type="line", border=True
    )

with tabs["Charts"]:
    import pandas as pd
    from numpy.random import default_rng as rng

    df = pd.DataFrame(rng(0).standard_normal((20, 3)), columns=["a", "b", "c"])
    chart_type = st.pills("Chart type:", ["Line", "Area", "Scatter", "Bar"], default="Line")
    if chart_type == "Line":
        st.line_chart(df)

    if chart_type == "Area":
        st.area_chart(df)

    if chart_type == "Scatter":
        st.scatter_chart(df)

    if chart_type == "Bar":
        st.bar_chart(df)
with tabs["Containers"]:
    with st.container(border=True):
        st.write("This is inside the container")

        # You can call any Streamlit command, including custom components:
        st.bar_chart(np.random.randn(50, 3))

    st.write("This is outside the container")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.header("A cat")
        st.image("cat.jpg")

    with col2:
        st.header("A dog")
        st.image("dog.jpg")

    col3.header("An owl")
    col3.image("owl.jpg")

    # Using object notation
    add_selectbox = st.sidebar.selectbox(
        "How would you like to be contacted?",
        ("Email", "Home phone", "Mobile phone")
    )

    # Using "with" notation
    with st.sidebar:
        add_radio = st.radio(
            "Choose a shipping method",
            ("Standard (5-15 days)", "Express (2-5 days)")
        )

    metrics = [
        ("Revenue", "$1.2M", "+8%"),
        ("Pipeline", "$4.8M", "+12%"),
        ("Conversion", "12.4%", "+1.1%"),
        ("Retention", "96%", "-0.4%"),
    ]
    grid = st.grid(4)
    for label, value, delta in metrics:
        grid.metric(label, value, delta, border=True)
