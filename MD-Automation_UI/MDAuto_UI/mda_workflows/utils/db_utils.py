import socket
import logging
import time

import pandas as pd
from sqlalchemy import create_engine, text


def get_engine(username, password, server, port, sid, dialect='oracle+oracledb'):
    """
    Connects to a database and creates a SQLAlchemy engine.
    
    Parameters:
        username (str):          The username for the database authentication.
        password (str):          The password for the database authentication.
        server (str):            The server address where the database is hosted.
        port (int):              The port number used for the database connection.
        sid (str):               The System Identifier (SID) or service name of the database.
        dialect (str, optional): The SQLAlchemy database dialect. Default is 'oracle+oracledb'.
    """

    def get_ip(comment):
        # Provided by Ops.
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0)
        try:
            # doesn't even have to be reachable
            s.connect((f'{server}', 1))
            IP = s.getsockname()[0]
        except Exception:
            IP = '127.0.0.1'
        s.close()
        message = f'INFORMATION, {comment}; IP:{IP}, Server:{server}, Port:{port}, SID:{sid}'
        logging.critical(message)
        return IP
    
    db_url = f"{dialect}://{username}:{password}@{server}:{port}/{sid}"
    engine = create_engine(db_url)
    for attempt in range(3):
        try:
            with engine.connect():
                print(f"Attempt {attempt + 1}: Connection successful!")
            return engine
        except Exception as e:
            if attempt < 2:
                print(f"Attempt {attempt + 1}: Connection failed.")
                time.sleep(2)
            else:
                print(f"Attempt {attempt + 1}: \n{e}")
                get_ip('Conection failed')
                raise

def query_str_to_df(sql, engine):
    """
    Executes a SQL query against the specified database engine and returns the result as a Pandas DataFrame.

    Parameters:
        sql (str):                              The SQL query string to execute against the database.
        engine (sqlalchemy.engine.base.Engine): The SQLAlchemy engine to execute the query.

    """
    print('*** SQL USED FOR QUERY AGAINST DATABASE')
    print(sql)
    query = text(sql)
    df = pd.read_sql_query(query, engine)
    df = df.rename(columns=str.lower)
    print('*** PANDAS DATAFRAME OF RECORDS RETURNED')
    print(df)
    return df
