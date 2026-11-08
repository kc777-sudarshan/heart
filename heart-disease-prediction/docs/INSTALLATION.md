# Installation & Local Setup Guide

## Prerequisites
- Python 3.9+ installed
- pip (Python package manager)
- (Optional) MySQL Server, only if you want to switch off the default SQLite

## 1. Get the project
Unzip the project folder (or `git clone` if you've pushed it to a repo), then
open a terminal inside the project's root folder (`heart-disease-prediction/`).

## 2. Create a virtual environment (recommended)
```bash
python3 -m venv venv

# Activate it:
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows
```

## 3. Install dependencies
```bash
pip install -r requirements.txt
```

## 4. (Re)train the ML model — optional, a trained model is already included
```bash
# Only needed if you want to regenerate the sample dataset or retrain models
python ml/generate_dataset.py     # creates/overwrites data/heart.csv
python ml/train_model.py          # trains 5 models, saves the best to models/
```
This prints Accuracy/Precision/Recall/F1/Confusion Matrix for every model,
and saves EDA + evaluation charts into `docs/eda_charts/`.

> **To use the real UCI dataset instead of the bundled sample data:** download
> it from https://archive.ics.uci.edu/dataset/45/heart+disease or
> https://www.kaggle.com/datasets/redwankarimsony/heart-disease-data, save it
> as `data/heart.csv` with columns
> `age,sex,cp,trestbps,chol,fbs,restecg,thalach,exang,oldpeak,slope,ca,thal,target`,
> then re-run `python ml/train_model.py`.

## 5. Set up email OTP (optional)
If you want password reset OTP delivery via Gmail, create a `.env` file in the project root from `.env.example` and fill in your settings.

Example values:
```text
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-gmail-app-password
MAIL_DEFAULT_SENDER=your-email@gmail.com
ADMIN_EMAIL=admin@example.com
SECRET_KEY=your-secret-key
```

If your Gmail account uses 2FA, generate an app password and put that value in `MAIL_PASSWORD`.

Then run the Flask app as normal.

## 6. Set up SMS OTP (optional)
To send password reset codes to the phone number entered on the form, copy
`.env.example` to `.env` and set the Twilio values:

```text
TWILIO_ACCOUNT_SID=your-twilio-account-sid
TWILIO_AUTH_TOKEN=your-twilio-auth-token
TWILIO_FROM_NUMBER=your-twilio-phone-number
```

Alternatively, set `TWILIO_MESSAGING_SERVICE_SID` instead of
`TWILIO_FROM_NUMBER`. The number must be entered as a Nepal number such as
`9812345678` or in E.164 format such as `+9779812345678`.

## 7. Run the Flask app
```bash
cd backend
python app.py
```
The app starts at **http://127.0.0.1:5000/** — open it in your browser.
A SQLite database file is created automatically at
`database/heart_disease.db` on first run (no manual DB setup needed).

## 8. (Optional) Switch to MySQL
1. `pip install mysql-connector-python`
2. Create a database: `CREATE DATABASE heart_disease_db;`
3. Run the MySQL section of `database/schema.sql` against it
4. Set environment variables before running the app:
   ```bash
   export DB_ENGINE=mysql
   export MYSQL_HOST=localhost
   export MYSQL_USER=root
   export MYSQL_PASSWORD=yourpassword
   export MYSQL_DB=heart_disease_db
   ```
5. Update `backend/database.py`'s `get_connection()` to use
   `mysql.connector.connect(...)` and change `?` placeholders to `%s`
   throughout the file (documented inline).

## 9. Using the app
1. Go to **Register**, create an account
2. Go to **Check Risk**, fill in the 13 fields, click **Predict My Risk**
3. View the color-coded result, confidence %, and recommendation
4. Download a **PDF Report** of that result
5. Visit **Dashboard** for charts, or **History** to manage past records

## Troubleshooting
- **`ModuleNotFoundError`**: make sure your virtual environment is activated
  and you ran `pip install -r requirements.txt` from the project root.
- **Port already in use**: run `python app.py` with a different port, e.g.
  edit the last line of `backend/app.py` to `app.run(debug=True, port=5001)`.
- **Model file not found**: run `python ml/train_model.py` from the project
  root first — it populates `models/`.
