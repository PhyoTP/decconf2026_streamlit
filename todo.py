import streamlit as st

class Task:
    def __init__(self, title, description="", done=False):
        self.title = title
        self.description = description
        self.done = done
if "tasks" not in st.session_state:
    st.session_state["tasks"] = [Task("Walk the fish", done=True),Task("Feed the car", description="gas is getting way too expensive")]

st.title("Tasks")

new_task = st.text_input("What to do next?")
if st.button("Create", type="primary") and len(new_task.strip()) > 0:
    task = Task(new_task)
    st.session_state["tasks"].append(task)
st.header("Task list")
if len(st.session_state["tasks"]) == 0:
    st.info("No tasks")
for task in st.session_state["tasks"].copy():
    with st.container(horizontal=True):
        task.done = st.checkbox(task.title, value=task.done, key=f"done-{task.id}")
        st.space("stretch")
        if st.button("Delete", key=f"delete-{task.id}"):
            st.session_state["tasks"].remove(task)
            st.rerun()
if st.button("Clear completed tasks"):
    st.session_state["tasks"] = [t for t in st.session_state["tasks"] if not t.done]