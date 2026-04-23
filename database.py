import mysql.connector
import os
from dotenv import load_dotenv
from mysql.connector import Error

# This pulls the password from your .env file
load_dotenv()

def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host=os.getenv('DB_HOST'),
            user=os.getenv('DB_USER'),
            password=os.getenv('DB_PASSWORD'),
            database=os.getenv('DB_NAME')
        )
        return connection
    except Error as e:
        print(f"❌ Database Connection Error: {e}")
        return None