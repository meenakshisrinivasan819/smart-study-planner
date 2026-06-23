from flask import Flask, request, render_template_string, redirect, url_for
import sqlite3
import pandas as pd
from sklearn.linear_model import LogisticRegression
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io, base64
from datetime import datetime

app = Flask(__name__)
DB = "study.db"



def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS tasks (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    subject TEXT,
                    topic TEXT,
                    deadline TEXT,
                    status TEXT

                )""")
    conn.commit()
    conn.close()

init_db()


template = """
<!DOCTYPE html>
<html>
<head>
    <title>AI Study Planner 📚⏰</title>

    <link rel="stylesheet"
          href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css">
    <style>.alert-warning{color:orange}.alert-danger{color:red}</style>
</head>
<body class="bg-light">
<div class="container mt-5">
    <h1 class="text-center text-primary">AI Study Planner 📚⏰</h1>

    <!-- Task Form -->

    <form method="POST" action="/add" class="mt-4">
        <div class="row">
            <div class="col"><input type="text" name="subject" class="form-control" placeholder="Subject" required></div>
            <div class="col"><input type="text" name="topic" class="form-control" placeholder="Topic" required></div>
            <div class="col"><input type="date" name="deadline" class="form-control" required></div>
            <div class="col"><button class="btn btn-success">Add Task</button></div>
        </div>
    </form>

    <h2 class="mt-5">Tasks</h2>
    <table class="table table-bordered">
        <tr><th>Subject</th><th>Topic</th><th>Deadline</th><th>Status</th><th>Actions</th></tr>
        {% for t in tasks %}
        <tr>
            <td>{{ t[1] }}</td><td>{{ t[2] }}</td><td>{{ t[3] }}</td><td>{{ t[4] }}</td>
            <td>
                {% if t[4] == "Pending" %}
                    <a href="/complete/{{ t[0] }}" class="btn btn-success btn-sm">Mark Complete</a>
                {% endif %}
                <a href="/delete/{{ t[0] }}" class="btn btn-danger btn-sm">Delete</a>

            </td>
        </tr>
        {% endfor %}
    </table>

    <h2 class="mt-5">Progress</h2>
    {% if chart %}
    <img src="data:image/png;base64,{{ chart }}" class="img-fluid"/>
    {% endif %}


    <h2 class="mt-5">Prediction</h2>
    <p>Subjects at risk of missing deadlines: <b>{{ prediction }}</b></p>
</div>
</body>
</html>
"""


@app.route('/')
def home():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT * FROM tasks")
    tasks = c.fetchall()
    conn.close()

    # Progress chart
    chart = ""
    if tasks:
        df = pd.DataFrame(tasks, columns=["id","subject","topic","deadline","status"])
        progress = df["status"].value_counts()
        plt.figure(figsize=(5,5))
        progress.plot(kind="bar", color=["green","red"])
        buf = io.BytesIO()
        plt.savefig(buf, format="png")
        buf.seek(0)
        chart = base64.b64encode(buf.getvalue()).decode()
        plt.close()

    # ML Prediction: risk of missing deadlines
    prediction = "N/A"
    if tasks:
        df = pd.DataFrame(tasks, columns=["id","subject","topic","deadline","status"])
        df["deadline"] = pd.to_datetime(df["deadline"])
        df["days_left"] = (df["deadline"] - datetime.now()).dt.days
        df["completed"] = (df["status"]=="Completed").astype(int)
        if len(df) > 2:
            X = df[["days_left"]]
            y = df["completed"]

            model = LogisticRegression()
            model.fit(X, y)
            risky = df[df["completed"]==0]["subject"].unique()
            prediction = ", ".join(risky) if len(risky)>0 else "None"

    return render_template_string(template, tasks=tasks, chart=chart, prediction=prediction)


@app.route('/add', methods=['POST'])
def add():
    subject = request.form['subject']
    topic = request.form['topic']
    deadline = request.form['deadline']

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("INSERT INTO tasks (subject, topic, deadline, status) VALUES (?,?,?,?)",
              (subject, topic, deadline, "Pending"))

    conn.commit()
    conn.close()
    return redirect(url_for('home'))

@app.route('/complete/<int:id>')
def complete(id):

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("UPDATE tasks SET status=? WHERE id=?", ("Completed", id))

    conn.commit()
    conn.close()
    return redirect(url_for('home'))

@app.route('/delete/<int:id>')
def delete(id):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("DELETE FROM tasks WHERE id=?", (id,))

    conn.commit()
    conn.close()
    return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True)