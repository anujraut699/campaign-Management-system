from datetime import datetime
import pymysql as pymysql
from flask import Flask, render_template, request, redirect, url_for, send_file
import re
import pandas as pd
from werkzeug.utils import secure_filename
from sqlalchemy import create_engine, text, inspect
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

app = Flask(__name__)

# Dummy user data for demonstration (Replace this with your actual user authentication logic)
users = {
    "user1@example.com": "password1",
    "user2@example.com": "password2",
}

# Regular expression pattern for email validation
email_pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
table_name = 'chinmay'

def create_dao_conn_object():
    username = 'root'
    password = ('Chinmay6699')
    host = 'localhost'
    port = '3306'
    db_name = 'address_book'
    engine = create_engine(f'mysql+pymysql://{username}:{password}@{host}:{port}/{db_name}')
    return engine

db = create_dao_conn_object()

# Function to insert data into MySQL table
def insert_data_to_db(data, book_name):
    cursor = db.cursor()
    for index, row in data.iterrows():
        # Insert only name, email, and phone
        sql = f"""
            INSERT IGNORE INTO {book_name} (name, email, phone) VALUES (%s, %s, %s)
        """
        cursor.execute(sql, (row['name'], row['email'], row['phone']))
    db.commit()
    cursor.close()

# Function to send email to users
def send_email_to_user(to_email, user_name):
    # Your email details (sender email and password)
    sender_email = "your_email@gmail.com"
    sender_password = "your_password"  # Use app-specific password if 2FA is enabled

    # Set up the MIME structure for the email
    message = MIMEMultipart()
    message['From'] = sender_email
    message['To'] = to_email
    message['Subject'] = "Campaign Update"

    # The body of the email (you can customize this as needed)
    body = f"Hello {user_name},\n\nThis is a message regarding the campaign.\n\nBest regards,\nYour Team"
    message.attach(MIMEText(body, 'plain'))

    # Send the email via Gmail's SMTP server
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, to_email, message.as_string())
            print(f"Email sent to {to_email}")
    except Exception as e:
        print(f"Failed to send email to {to_email}: {e}")

# Route to handle file upload and processing
@app.route('/upload', methods=['GET', 'POST'])
def upload_file():
    if request.method == 'POST':
        file = request.files['file']
        if file:
            # Read the Excel file
            filename = secure_filename(file.filename)
            file.save(filename)

            # Ensure the file is a valid Excel file
            if filename.endswith('.xlsx'):
                df = pd.read_excel(filename, engine='openpyxl')
            elif filename.endswith('.xls'):
                df = pd.read_excel(filename, engine='xlrd')
            else:
                return "Unsupported file format. Please upload an Excel file."

            # Insert data into MySQL table
            book_name = request.form['bookName']
            insert_data_to_db(df, book_name)

            # Send emails to the addresses in the uploaded file
            for index, row in df.iterrows():
                send_email_to_user(row['email'], row['name'])

            return 'File uploaded successfully, data imported to MySQL table, and emails sent!'

    return render_template('index.html')

@app.route('/')
def index():
    return render_template('login.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        # Check if username matches email pattern
        if not re.match(email_pattern, username):
            return render_template('login.html', error='Invalid email format')

        if username in users and users[username] == password:
            # Authentication successful, redirect to some page
            return render_template('address.html')
        else:
            # Authentication failed, show error message
            return render_template('console.html', error='Invalid username or password')

    return render_template('login.html', error=None)

@app.route('/create_address_book', methods=['POST', 'GET'])
def create_address_book():
    if request.method == 'POST':
        book_name = request.form['bookName']
        excel_file = request.files['excelFile']
        if excel_file:
            # Save the Excel file
            filename = secure_filename(excel_file.filename)
            excel_file.save(filename)

            # Read the Excel file into a DataFrame
            if filename.endswith('.xlsx'):
                df = pd.read_excel(filename, engine='openpyxl')
            elif filename.endswith('.xls'):
                df = pd.read_excel(filename, engine='xlrd')
            else:
                return "Unsupported file format. Please upload an Excel file."

            # Insert data into MySQL table
            df.to_sql(name=book_name, con=db, if_exists='append', index=False)
            return "Address book created successfully."

    return render_template('create.html', error='Invalid email format')

@app.route('/list_address_books', methods=['POST', 'GET'])
def list_address_books():
    if request.method == 'POST':
        table_to_download = request.form['table_name']
        df = pd.read_sql_table(table_to_download, db)
        excel_file = f'{table_to_download}.xlsx'
        df.to_excel(excel_file, index=False)

        return send_file(excel_file, as_attachment=True)

    with db.connect() as conn:
        result = conn.execute(text("show tables ;"))
        tables = [row[0] for row in result.fetchall()]

    return render_template('campaign_list.html', tables=tables)

@app.route('/create_campaign', methods=['POST', 'GET'])
def create_campaign():
    emails_sent = False
    email_error = False

    if request.method == 'POST':
        promo_message = request.form["promo_message"]
        address_book = request.form["addressbook"]
        start_date = request.form["start_date"]

        with db.connect() as conn:
            drop_statement = text(f"select distinct(email) from {address_book};")
            result = conn.execute(drop_statement)
            emails = [row[0] for row in result.fetchall()]

        try:
            # Send promo message to all the emails
            for email in emails:
                send_email_to_user(email, "User")

            emails_sent = True  # Success

        except Exception as e:
            email_error = True  # Error sending emails

        return render_template('create_campaign.html', tables=tables, emails_sent=emails_sent, email_error=email_error)

    with db.connect() as conn:
        result = conn.execute(text("show tables ;"))
    tables = [row[0] for row in result.fetchall()]

    return render_template('create_campaign.html', tables=tables, emails_sent=emails_sent, email_error=email_error)


@app.route('/delete_address_book', methods=['POST', 'GET'])
def delete_address_book():
    if request.method == 'POST':
        table_to_delete = request.form['campaignName']
        with db.connect() as conn:
            drop_statement = text(f"DROP TABLE IF EXISTS `{table_to_delete}`;")
            conn.execute(drop_statement)
            return f"Table '{table_to_delete}' deleted successfully."

    with db.connect() as conn:
        result = conn.execute(text("SHOW TABLES;"))
        campaigns = [row[0] for row in result.fetchall()]

    return render_template('delete.html', campaigns=campaigns)

@app.route('/dashboard')
def dashboard():
    return render_template('index.html')

@app.route('/newuser')
def selection():
    return render_template('newuser.html')

@app.route('/add_user', methods=['GET', 'POST'])
def add_new_user():
    if request.method == 'POST':
        msisdn = int(request.form['msisdn'])

        if msisdn:
            UserId = '3ipromo'
            ID = None
            message_state = 'SUBMISSION_ACCEPTED'
            description = 'sample'
            submission_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            done_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            message_pdu = 1
            message_text = 'Exciting news! BPCL has joined hands with RailTel to bring u FREE WiFi@ 6,110+ railway stations Enjoy browsing wherever ur journey takes you. Stay tuned! NBPIPO'

            sql = f"""
            select max(ID) from {table_name} ;
            """
            cursor = db.cursor()
            cursor.execute(sql)
            ID = cursor.fetchone()[0] + 1

            sql = f"""
                INSERT INTO {table_name} (UserId, ID, MSISDN, message_state, description,
                submission_date, done_date, message_pdu, message_text) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(sql, (UserId, ID, msisdn, message_state, description, submission_date, done_date, message_pdu, message_text))
            db.commit()
            cursor.close()
        else:
            return render_template('newuser.html', error='Invalid input')

        return render_template('newuser.html', error='User added successfully')

if __name__ == '__main__':
    app.run(debug=True)
