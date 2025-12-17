from flask import Flask, render_template, request
import pandas as pd
import pymysql
import os 
import openpyxl

dir_path = 'C:/Users/Chinmay/Desktop/backup/demo'
app = Flask(__name__)

# Configure MySQL connection
db = pymysql.connect(host='localhost',
                     user='root',
                     password='Chinmay@6996',
                     database='large_data')
print('Successfully connected to DB')

# Function to insert data into MySQL table 
def insert_data_to_db(data, table_name):
    cursor = db.cursor()
    for index, row in data.iterrows():
        # Assuming 'your_table' has columns named 'column1' and 'column2'
        sql = f"""
            INSERT INTO {table_name} (UserId, ID, MSISDN, message_state, description,
            submission_date, done_date, message_pdu, message_text) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(sql, (row['UserId'], row['ID'], row['MSISDN'], row['message_state'], row['description'], row['submission_date'], row['done_date'], row['message_pdu'], row['message_text']))
    db.commit()
    cursor.close()


# Route to handle file upload and processing
@app.route('/', methods=['GET', 'POST'])
def upload_file():
    if request.method == 'POST':
        file = request.files['file']
        if file:
            # Read the Excel file
            df = pd.read_excel(file)
            print(df.head())
            print(df.columns)

            # Insert data into MySQL table
            table_name = 'paragsir'
            insert_data_to_db(df, table_name)
            df.to_excel(f'{dir_path}/{table_name}.xlsx', index=False)
            print(f'File is saved to {dir_path}/{table_name}.xlsx')

            return 'File uploaded successfully and data imported to MySQL table!'
    return render_template('import.html')

if __name__ == '__main__':

    app.run(debug=True)