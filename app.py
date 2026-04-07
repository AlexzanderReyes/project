from flask import Flask, render_template, request, jsonify
import csv
import os
import joblib

app = Flask(__name__)

# =========================
# LOAD MODEL
# =========================
try:
    model = joblib.load("model.pkl")
except:
    model = None
    print("⚠️ Model not found, using fallback.")


# =========================
# LOAD USERS
# =========================
def load_users():
    users = {}

    if os.path.exists("users.csv"):
        with open("users.csv", newline='') as file:
            reader = csv.DictReader(file)
            for row in reader:
                users[row["username"]] = {
                    "fullname": row["fullname"],
                    "password": row["password"],
                    "enrolled": row["enrolled"] == "True"
                }

    return users


# =========================
# SAVE USER
# =========================
def save_user(username, fullname, password):

    file_exists = os.path.exists("users.csv")

    with open("users.csv", mode='a', newline='') as file:
        writer = csv.writer(file)

        if not file_exists:
            writer.writerow(["username","fullname","password","enrolled"])

        writer.writerow([username, fullname, password, False])


# =========================
# SAVE DATASET (WITH USER)
# =========================
def save_dataset(username, data, label):

    file_exists = os.path.exists("dataset.csv")

    with open("dataset.csv", mode='a', newline='') as file:
        writer = csv.writer(file)

        if not file_exists:
            writer.writerow(["username","wpm","accuracy","dwell","flight","label"])

        writer.writerow([
            username,
            data["wpm"],
            data["accuracy"],
            data["dwell"],
            data["flight"],
            label
        ])


# =========================
# COUNT USER SESSIONS (PERSISTENT)
# =========================
def count_user_sessions(username):

    if not os.path.exists("dataset.csv"):
        return 0

    count = 0

    with open("dataset.csv", newline='') as file:
        reader = csv.DictReader(file)

        for row in reader:
            if row["username"] == username and row["label"] == "1":
                count += 1

    return count


# =========================
# SAVE AUTH LOG
# =========================
def save_auth_log(username, data, result):

    file_exists = os.path.exists("auth_log.csv")

    with open("auth_log.csv", mode='a', newline='') as file:
        writer = csv.writer(file)

        if not file_exists:
            writer.writerow(["username","wpm","accuracy","dwell","flight","result"])

        writer.writerow([
            username,
            data["wpm"],
            data["accuracy"],
            data["dwell"],
            data["flight"],
            result
        ])


# =========================
# UPDATE ENROLLED FLAG
# =========================
def update_user_enrollment(username):

    rows = []

    with open("users.csv", newline='') as file:
        reader = csv.DictReader(file)
        for row in reader:
            if row["username"] == username:
                row["enrolled"] = "True"
            rows.append(row)

    with open("users.csv", mode='w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=["username","fullname","password","enrolled"])
        writer.writeheader()
        writer.writerows(rows)


# =========================
# INIT USERS
# =========================
users = load_users()


# =========================
# ROUTES
# =========================
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/typing")
def typing():
    return render_template("typing.html")


@app.route("/result")
def result():
    return render_template("result.html")


# =========================
# REGISTER
# =========================
@app.route("/register", methods=["POST"])
def register():

    data = request.json

    fullname = data.get("fullname")
    username = data.get("username")
    password = data.get("password")

    if not fullname or not username or not password:
        return jsonify({"status": "error", "message": "Fill all fields"})

    if len(fullname.split()) < 2:
        return jsonify({"status": "error", "message": "Enter first and last name"})

    if username in users:
        return jsonify({"status": "error", "message": "Username already exists"})

    save_user(username, fullname, password)

    users[username] = {
        "fullname": fullname,
        "password": password,
        "enrolled": False
    }

    return jsonify({"status": "success", "message": "Registered successfully"})


# =========================
# LOGIN
# =========================
@app.route("/login", methods=["POST"])
def login():

    data = request.json

    username = data.get("username")
    password = data.get("password")

    if username not in users:
        return jsonify({"status": "error", "message": "User not found"})

    if users[username]["password"] != password:
        return jsonify({"status": "error", "message": "Wrong password"})

    session_count = count_user_sessions(username)

    return jsonify({
        "status": "success",
        "session_count": session_count,
        "enrolled": users[username]["enrolled"]
    })

# =========================
# SUBMIT
# =========================
@app.route("/submit", methods=["POST"])
def submit():

    data = request.json
    username = data.get("username")

    if username not in users:
        return jsonify({"error": "Invalid user"})

    user = users[username]
    mode = data.get("mode")

    session_data = {
        "wpm": data.get("wpm", 0),
        "accuracy": data.get("accuracy", 0),
        "errors": data.get("errors", 0),
        "dwell": data.get("dwell", 0),
        "flight": data.get("flight", 0)
    }

    # =========================
    # ENROLLMENT (PERSISTENT)
    # =========================
    if mode == "enroll":

        # Save dataset first
        save_dataset(username, session_data, 1)

        # Count sessions from dataset
        session_count = count_user_sessions(username)

        if session_count >= 5:
            user["enrolled"] = True
            update_user_enrollment(username)

        return jsonify({
            "mode": "enroll",
            "session_count": session_count,
            "completed": user["enrolled"],
            **session_data
        })


    # =========================
    # AUTHENTICATION
    # =========================
    if mode == "auth":

        if not user["enrolled"]:
            return jsonify({"error": "Complete enrollment first"})

        if model:
            features = [[
                session_data["wpm"],
                session_data["accuracy"],
                session_data["dwell"],
                session_data["flight"]
            ]]

            prediction = model.predict(features)[0]

            if prediction == 1:
                result = "Legitimate User"
                confidence = 0.95
            else:
                result = "Intruder"
                confidence = 0.60
        else:
            if session_data["accuracy"] >= 80:
                result = "Legitimate User"
                confidence = 0.80
            else:
                result = "Intruder"
                confidence = 0.50

        save_auth_log(username, session_data, result)

        return jsonify({
            "mode": "auth",
            "result": result,
            "confidence": confidence,
            **session_data
        })


# =========================
# RUN
# =========================
if __name__ == "__main__":
    app.run(debug=True)