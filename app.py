
from flask import Flask, render_template, request, redirect, url_for
from database import initialize_database, create_connection

app = Flask(__name__)

initialize_database()




@app.route("/")
def home():
    sort_order = request.args.get("sort", "newest")

    connection = create_connection()

    assets = connection.execute("""
        SELECT *
        FROM assets
        ORDER BY id {}
    """.format("ASC" if sort_order == "oldest" else "DESC")).fetchall()

    total_assets = connection.execute(
        "SELECT COUNT(*) FROM assets"
    ).fetchone()[0]

    total_risks = connection.execute(
        "SELECT COUNT(*) FROM risk_assessments"
    ).fetchone()[0]

    high_risks = connection.execute(
        "SELECT COUNT(*) FROM risk_assessments WHERE priority = 'High'"
    ).fetchone()[0]

    medium_risks = connection.execute(
        "SELECT COUNT(*) FROM risk_assessments WHERE priority = 'Medium'"
    ).fetchone()[0]

    low_risks = connection.execute(
        "SELECT COUNT(*) FROM risk_assessments WHERE priority = 'Low'"
    ).fetchone()[0]

    open_risks = connection.execute(
        "SELECT COUNT(*) FROM risk_assessments WHERE status = 'Open'"
    ).fetchone()[0]

    pending_treatments = connection.execute(
        "SELECT COUNT(*) FROM risk_assessments WHERE treatment_status = 'Pending'"
    ).fetchone()[0]

    in_progress_treatments = connection.execute(
        "SELECT COUNT(*) FROM risk_assessments WHERE treatment_status = 'In Progress'"
    ).fetchone()[0]

    completed_treatments = connection.execute(
        "SELECT COUNT(*) FROM risk_assessments WHERE treatment_status = 'Completed'"
    ).fetchone()[0]

    connection.close()

    return render_template(
        "index.html",
        assets=assets,
        sort_order=sort_order,
        total_assets=total_assets,
        total_risks=total_risks,
        high_risks=high_risks,
        medium_risks=medium_risks,
        low_risks=low_risks,
        open_risks=open_risks,
        pending_treatments=pending_treatments,
        in_progress_treatments=in_progress_treatments,
        completed_treatments=completed_treatments
    )




@app.route("/risk-assessment")
def risk_assessment():
    connection = create_connection()
    assets = connection.execute(
        "SELECT id, asset_name, asset_type, environment FROM assets ORDER BY asset_name"
    ).fetchall()
    connection.close()

    return render_template("risk_assessment.html", assets=assets)

#@app.route("/risk-register")
#def risk_register():
    #connection = create_connection()

    #risks = connection.execute("""
       # SELECT
            #r.id,
            #a.asset_name,
            #a.environment,
            #r.threat_scenario,
            #r.likelihood,
            #r.impact,
            #r.risk_score,
            #r.priority,
            #r.treatment_action,
            #r.status,
            #r.created_at
        #FROM risk_assessments AS r
        #JOIN assets AS a ON a.id = r.asset_id
        #ORDER BY r.id DESC
    #""").fetchall()

    #connection.close()

    #return render_template("risk_register.html", risks=risks)



@app.route("/risk-register")
def risk_register():
    search_query = request.args.get("search", "").strip()
    selected_priority = request.args.get("priority", "")
    selected_treatment_status = request.args.get("treatment_status", "")

    connection = create_connection()

    query = """
        SELECT
            risk_assessments.id,
            assets.asset_name,
            assets.environment,
            risk_assessments.threat_scenario,
            risk_assessments.likelihood,
            risk_assessments.impact,
            risk_assessments.risk_score,
            risk_assessments.priority,
            risk_assessments.treatment_action,
            risk_assessments.status,
            risk_assessments.treatment_status,
            risk_assessments.created_at
        FROM risk_assessments
        JOIN assets ON risk_assessments.asset_id = assets.id
    """

    conditions = []
    parameters = []

    if search_query:
        conditions.append("""
            (
                CAST(risk_assessments.id AS TEXT) LIKE ?
                OR assets.asset_name LIKE ?
                OR assets.environment LIKE ?
                OR risk_assessments.threat_scenario LIKE ?
                OR risk_assessments.treatment_action LIKE ?
            )
        """)
        search_value = f"%{search_query}%"
        parameters.extend([search_value] * 5)

    if selected_priority in ("Critical", "High", "Medium", "Low"):
        conditions.append("risk_assessments.priority = ?")
        parameters.append(selected_priority)

    if selected_treatment_status in ("Pending", "In Progress", "Completed"):
        conditions.append("risk_assessments.treatment_status = ?")
        parameters.append(selected_treatment_status)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY risk_assessments.id DESC"

    risks = connection.execute(query, parameters).fetchall()

    connection.close()

    return render_template(
        "risk_register.html",
        risks=risks,
        search_query=search_query,
        selected_priority=selected_priority,
        selected_treatment_status=selected_treatment_status
    )


@app.route("/update-treatment/<int:risk_id>", methods=["GET", "POST"])
def update_treatment(risk_id):

    connection = create_connection()

    if request.method == "POST":

        treatment_status = request.form.get("treatment_status", "").strip()
        treatment_notes = request.form.get("treatment_notes", "").strip()

        valid_statuses = ["Pending", "In Progress", "Completed"]

        if treatment_status not in valid_statuses:
            connection.close()
            return "Invalid treatment status.", 400

        if treatment_status == "Completed":
            connection.execute("""
                UPDATE risk_assessments
                SET treatment_status = ?,
                    treatment_notes = ?,
                    treatment_completed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (treatment_status, treatment_notes, risk_id))

        else:
            connection.execute("""
                UPDATE risk_assessments
                SET treatment_status = ?,
                    treatment_notes = ?,
                    treatment_completed_at = NULL
                WHERE id = ?
            """, (treatment_status, treatment_notes, risk_id))

        connection.commit()
        connection.close()

        return redirect(url_for("risk_register"))

    risk = connection.execute("""
        SELECT
            risk_assessments.*,
            assets.asset_name
        FROM risk_assessments
        JOIN assets ON risk_assessments.asset_id = assets.id
        WHERE risk_assessments.id = ?
    """, (risk_id,)).fetchone()

    connection.close()

    if risk is None:
        return "Risk assessment not found.", 404

    return render_template("update_treatment.html", risk=risk)


@app.route("/treatment-report")
def treatment_report():
    sort_order = request.args.get("sort", "newest")

    connection = create_connection()

    total_treatments = connection.execute(
        "SELECT COUNT(*) FROM risk_assessments"
    ).fetchone()[0]

    pending_treatments = connection.execute(
        "SELECT COUNT(*) FROM risk_assessments WHERE treatment_status = 'Pending'"
    ).fetchone()[0]

    in_progress_treatments = connection.execute(
        "SELECT COUNT(*) FROM risk_assessments WHERE treatment_status = 'In Progress'"
    ).fetchone()[0]

    completed_treatments = connection.execute(
        "SELECT COUNT(*) FROM risk_assessments WHERE treatment_status = 'Completed'"
    ).fetchone()[0]


    treatments = connection.execute(f"""
        SELECT
            risk_assessments.id,
            assets.asset_name,
            assets.environment,
            risk_assessments.threat_scenario,
            risk_assessments.priority,
            risk_assessments.treatment_action,
            risk_assessments.status,
            risk_assessments.treatment_status,
            risk_assessments.treatment_notes,
            risk_assessments.treatment_completed_at,
            risk_assessments.created_at
        FROM risk_assessments
        JOIN assets ON risk_assessments.asset_id = assets.id
        ORDER BY risk_assessments.id {"ASC" if sort_order == "oldest" else "DESC"}
    """).fetchall()

    connection.close()


    return render_template(
    "treatment_report.html",
    treatments=treatments,
    sort_order=sort_order,
    total_treatments=total_treatments,
    pending_treatments=pending_treatments,
    in_progress_treatments=in_progress_treatments,
    completed_treatments=completed_treatments
)



@app.route("/save-risk", methods=["POST"])
def save_risk():
    asset_id = request.form.get("asset_id", "").strip()
    threat_scenario = request.form.get("threat_scenario", "").strip()
    treatment_action = request.form.get("treatment_action", "").strip()

    try:
        likelihood = int(request.form.get("likelihood", ""))
        impact = int(request.form.get("impact", ""))
        asset_id = int(asset_id)
    except (ValueError, TypeError):
        return "Please select an asset and valid risk ratings.", 400

    if not threat_scenario or not (1 <= likelihood <= 5) or not (1 <= impact <= 5):
        return "Please provide a threat scenario and ratings from 1 to 5.", 400

    risk_score = likelihood * impact

    if risk_score >= 20:
        priority = "Critical"
    elif risk_score >= 15:
        priority = "High"
    elif risk_score >= 8:
        priority = "Medium"
    else:
        priority = "Low"

    connection = create_connection()

    asset = connection.execute(
        "SELECT id FROM assets WHERE id = ?", (asset_id,)
    ).fetchone()

    if asset is None:
        connection.close()
        return "Selected asset was not found.", 400

    connection.execute(
        """
        INSERT INTO risk_assessments
        (asset_id, threat_scenario, likelihood, impact, risk_score,
         priority, treatment_action)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (asset_id, threat_scenario, likelihood, impact,
         risk_score, priority, treatment_action)
    )

    connection.commit()
    connection.close()

    return (
        f"Risk assessment saved successfully! "
        f"Risk Score: {risk_score}/25. Priority: {priority}. "
        f'<a href="{url_for("risk_assessment")}">Assess another risk</a> | '
        f'<a href="{url_for("home")}">Back to Asset Inventory</a>'
    )

@app.route("/add_asset", methods=["POST"])
def add_asset():
    asset_name = request.form.get("asset_name", "").strip()
    asset_type = request.form.get("asset_type", "").strip()
    environment = request.form.get("environment", "").strip()
    description = request.form.get("description", "").strip()

    if not asset_name or not asset_type or not environment:
        return "Asset name, type, and environment are required.", 400

    connection = create_connection()
    connection.execute(
        """
        INSERT INTO assets
        (asset_name, asset_type, environment, description)
        VALUES (?, ?, ?, ?)
        """,
        (asset_name, asset_type, environment, description)
    )
    connection.commit()
    connection.close()

    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=False)
