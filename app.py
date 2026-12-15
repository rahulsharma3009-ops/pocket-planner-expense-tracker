from flask import Flask, render_template, request, redirect, url_for, flash, send_file
import sqlite3, os
from datetime import date
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

app = Flask(__name__)
app.secret_key = "pocket-planner-bca"
ROOT = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(ROOT, "expenses.db")
CHART = os.path.join(ROOT, "static", "chart.png")
EXPENSES = ["Food", "Travel", "Shopping", "Bills", "Education", "Health", "Entertainment", "Personal", "Other"]
INCOMES = ["Pocket Money", "Salary", "Scholarship", "Gift", "Other"]

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def setup():
    con = db()
    con.execute("""CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
        amount REAL NOT NULL, category TEXT NOT NULL, kind TEXT NOT NULL,
        tx_date TEXT NOT NULL, notes TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS settings (
        name TEXT PRIMARY KEY, value TEXT NOT NULL)""")
    con.execute("INSERT OR IGNORE INTO settings VALUES ('budget','10000')")
    con.execute("INSERT OR IGNORE INTO settings VALUES ('goal','3000')")
    con.commit()
    con.close()

def setting(name):
    con = db()
    row = con.execute("SELECT value FROM settings WHERE name=?", (name,)).fetchone()
    con.close()
    return float(row["value"]) if row else 0

def chart(month):
    con = db()
    rows = con.execute("""SELECT category, SUM(amount) total FROM transactions
        WHERE kind='Expense' AND substr(tx_date,1,7)=?
        GROUP BY category ORDER BY total DESC""", (month,)).fetchall()
    con.close()
    plt.figure(figsize=(6,4))
    if rows:
        plt.pie([r["total"] for r in rows], labels=[r["category"] for r in rows],
                autopct="%1.0f%%", startangle=90)
        plt.title("Expenses by Category")
    else:
        plt.text(.5,.5,"No expense data for this month",ha="center",va="center")
        plt.axis("off")
    plt.tight_layout()
    plt.savefig(CHART, dpi=120)
    plt.close()

@app.route("/")
def home():
    month = request.args.get("month", date.today().strftime("%Y-%m"))
    search = request.args.get("search","").strip()
    category = request.args.get("category","")
    kind = request.args.get("kind","")
    con = db()
    totals = con.execute("""SELECT
        COALESCE(SUM(CASE WHEN kind='Income' THEN amount ELSE 0 END),0) income,
        COALESCE(SUM(CASE WHEN kind='Expense' THEN amount ELSE 0 END),0) spent
        FROM transactions WHERE substr(tx_date,1,7)=?""",(month,)).fetchone()
    sql = "SELECT * FROM transactions WHERE substr(tx_date,1,7)=?"
    args = [month]
    if search:
        sql += " AND (title LIKE ? OR notes LIKE ?)"
        args += ["%"+search+"%", "%"+search+"%"]
    if category:
        sql += " AND category=?"
        args.append(category)
    if kind in ["Income","Expense"]:
        sql += " AND kind=?"
        args.append(kind)
    sql += " ORDER BY tx_date DESC,id DESC"
    records = con.execute(sql,args).fetchall()
    breakdown = con.execute("""SELECT category,SUM(amount) total FROM transactions
        WHERE kind='Expense' AND substr(tx_date,1,7)=?
        GROUP BY category ORDER BY total DESC""",(month,)).fetchall()
    con.close()
    income, spent = float(totals["income"]), float(totals["spent"])
    budget, goal = setting("budget"), setting("goal")
    chart(month)
    # Pandas creates the category summary displayed on the page.
    summary = pd.DataFrame([dict(x) for x in breakdown]).to_dict("records") if breakdown else []
    return render_template("home.html", month=month, records=records, search=search,
        category=category, kind=kind, categories=EXPENSES+INCOMES,
        income=income, spent=spent, balance=income-spent, budget=budget, goal=goal,
        summary=summary)

@app.route("/add", methods=["GET","POST"])
def add():
    if request.method == "POST":
        return save_record()
    return render_template("form.html", heading="Add a record", item=None,
        expenses=EXPENSES, incomes=INCOMES, today=date.today().isoformat())

def save_record(item_id=None):
    title=request.form.get("title","").strip()
    kind=request.form.get("kind","Expense")
    category=request.form.get("category","Other")
    tx_date=request.form.get("tx_date","")
    notes=request.form.get("notes","").strip()
    try:
        amount=float(request.form.get("amount","0"))
        if amount <= 0: raise ValueError
    except ValueError:
        flash("Enter an amount greater than zero.","error")
        return redirect(url_for("edit", item_id=item_id)) if item_id else redirect(url_for("add"))
    if not title or not tx_date:
        flash("Please enter a title and date.","error")
        return redirect(url_for("edit", item_id=item_id)) if item_id else redirect(url_for("add"))
    if kind not in ["Income","Expense"]: kind="Expense"
    con=db()
    if item_id:
        con.execute("""UPDATE transactions SET title=?,amount=?,category=?,kind=?,tx_date=?,notes=? WHERE id=?""",
            (title,amount,category,kind,tx_date,notes,item_id))
        message="Record updated."
    else:
        con.execute("""INSERT INTO transactions(title,amount,category,kind,tx_date,notes)
            VALUES(?,?,?,?,?,?)""",(title,amount,category,kind,tx_date,notes))
        message="Record added."
    con.commit(); con.close()
    flash(message,"success")
    return redirect(url_for("home",month=tx_date[:7]))

@app.route("/edit/<int:item_id>", methods=["GET","POST"])
def edit(item_id):
    con=db()
    item=con.execute("SELECT * FROM transactions WHERE id=?",(item_id,)).fetchone()
    con.close()
    if not item:
        flash("Record not found.","error"); return redirect(url_for("home"))
    if request.method=="POST": return save_record(item_id)
    return render_template("form.html",heading="Edit record",item=item,
        expenses=EXPENSES,incomes=INCOMES,today=date.today().isoformat())

@app.route("/delete/<int:item_id>",methods=["POST"])
def delete(item_id):
    con=db(); con.execute("DELETE FROM transactions WHERE id=?",(item_id,))
    con.commit(); con.close()
    flash("Record deleted.","success")
    return redirect(url_for("home"))

@app.route("/targets",methods=["POST"])
def targets():
    try:
        budget=float(request.form.get("budget","0"))
        goal=float(request.form.get("goal","0"))
        if budget<=0 or goal<0: raise ValueError
    except ValueError:
        flash("Enter a valid budget and savings goal.","error")
        return redirect(url_for("home"))
    con=db()
    con.execute("UPDATE settings SET value=? WHERE name='budget'",(str(budget),))
    con.execute("UPDATE settings SET value=? WHERE name='goal'",(str(goal),))
    con.commit(); con.close()
    flash("Your targets were saved.","success")
    return redirect(url_for("home"))

@app.route("/export")
def export():
    month=request.args.get("month","")
    con=db()
    if month:
        rows=con.execute("SELECT * FROM transactions WHERE substr(tx_date,1,7)=? ORDER BY tx_date DESC",(month,)).fetchall()
        filename="transactions_"+month+".csv"
    else:
        rows=con.execute("SELECT * FROM transactions ORDER BY tx_date DESC").fetchall()
        filename="all_transactions.csv"
    con.close()
    columns=["id","title","amount","category","kind","tx_date","notes"]
    df=pd.DataFrame([dict(r) for r in rows],columns=columns)
    path=os.path.join(ROOT,"export.csv"); df.to_csv(path,index=False)
    return send_file(path,as_attachment=True,download_name=filename)

setup()

if __name__ == "__main__":
    app.run(debug=True)