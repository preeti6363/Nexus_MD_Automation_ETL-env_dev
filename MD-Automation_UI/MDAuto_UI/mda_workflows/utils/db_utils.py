import socket
import logging
import time

import oracledb
import pandas as pd
from sqlalchemy import URL, create_engine, text


def get_engine(
    username, password, server, port, sid=None, dialect='oracle+oracledb',
    *, service_name=None, redact_errors: bool = False,
):
    """
    Connects to a database and creates a SQLAlchemy engine.
    
    Parameters:
        username (str):          The username for the database authentication.
        password (str):          The password for the database authentication.
        server (str):            The server address where the database is hosted.
        port (int):              The port number used for the database connection.
        sid (str):               The legacy Oracle SID.
        service_name (str):      The Oracle service name, when the database uses one.
        dialect (str, optional): The SQLAlchemy database dialect. Default is 'oracle+oracledb'.
        redact_errors (bool):    Log only the exception type on connection failure.
    """

    connection_name = service_name or sid
    if not connection_name:
        raise ValueError('Provide either an Oracle sid or service_name.')
    connection_label = 'Service' if service_name else 'SID'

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
        message = f'INFORMATION, {comment}; IP:{IP}, Server:{server}, Port:{port}, {connection_label}:{connection_name}'
        logging.critical(message)
        return IP
    
    if service_name:
        db_url = URL.create(
            dialect,
            username=username,
            password=password,
            host=server,
            port=int(port),
            query={'service_name': service_name},
        )
    else:
        db_url = URL.create(
            dialect,
            username=username,
            password=password,
            host=oracledb.makedsn(server, int(port), sid=sid),
        )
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
                if redact_errors:
                    logging.error(
                        'Database connection failed: attempt=%d error_type=%s',
                        attempt + 1,
                        type(e).__name__,
                    )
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
    query = text(sql)
    df = pd.read_sql_query(query, engine)
    df = df.rename(columns=str.lower)
    return df
