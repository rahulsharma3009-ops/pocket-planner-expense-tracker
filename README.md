# Pocket Planner - BCA 2nd Year Project

A beginner-friendly income and expense tracker built with Python, Flask, SQLite, Pandas, Matplotlib, HTML and CSS.

## Features
- Add, edit and delete income and expense records.
- Month-wise dashboard and monthly income/expense/balance totals.
- Search by transaction title or notes.
- Filter by transaction type and category.
- Set a monthly spending limit and savings goal.
- Budget warning when expenses cross the limit.
- Category-wise expense summary and pie chart.
- Export one month's records or all records to CSV.

## Run on Mac
1. Extract this ZIP file.
2. Open VS Code and choose **File > Open Folder**.
3. Select the extracted `Expense_Tracker_BCA_Enhanced` folder.
4. Open **Terminal > New Terminal** and run:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

5. Visit `http://127.0.0.1:5000` in your browser.

## Run on Windows
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Then visit `http://127.0.0.1:5000`.

## Database
`expenses.db` is created automatically. The `transactions` table stores each record and the `settings` table stores the monthly budget and savings goal.

## Project files
- `app.py`: Flask routes, SQLite queries, calculations, Pandas CSV export and Matplotlib chart.
- `templates/`: HTML pages.
- `static/style.css`: website design.
- `requirements.txt`: Python packages.

This is a local educational project, not a banking application. Keep the terminal open while using it; press Ctrl+C to stop the server.
