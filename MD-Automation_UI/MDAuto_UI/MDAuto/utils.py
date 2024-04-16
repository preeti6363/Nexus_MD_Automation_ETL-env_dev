import sqlalchemy as sa


import pyodbc
# from .models import TrnUnits
from django_pandas.io import read_frame

def store_data(df, modelName, key):
    try:
        connection = engine = sa.create_engine(
        "mssql+pyodbc://"+key.user_azw+":"+ key.password_azw+"@"+key.server+"/"+key.database+"?driver=ODBC+Driver+17+for+SQL+Server",
                echo=False)
        df.to_sql(modelName, con = connection, if_exists="replace", index=False)
    except Exception as e:
        print('Exception', str(e))

def store_data_append(df, modelName, key):
    print("append started")
    try:
        print("append started connection")
        connection = engine = sa.create_engine(
        "mssql+pyodbc://"+key.user_azw+":"+ key.password_azw+"@"+key.server+"/"+key.database+"?driver=ODBC+Driver+17+for+SQL+Server",
                echo=False)
        df.to_csv('C:\Cycle6\dev_setting\dfpnew_arr.csv')
        df.to_sql(modelName, con = connection, if_exists="append", index=False)
    except Exception as e:
        print("append Exception")
        print('Exception', str(e))

    
