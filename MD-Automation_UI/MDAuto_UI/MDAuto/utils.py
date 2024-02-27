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
    try:
        connection = engine = sa.create_engine(
        "mssql+pyodbc://"+key.user_azw+":"+ key.password_azw+"@"+'azw-nxautomwind.np-cloud-pg.com'+"/"+key.database+"?driver=ODBC+Driver+17+for+SQL+Server",
                echo=False)
        df.to_sql(modelName, con = connection, if_exists="append", index=False)
    except Exception as e:
        print('Exception', str(e))

# def units_pull():
#     try:
#         qs = TrnUnits.objects.all()
#         units_table = read_frame(qs)
#         units_table.set_index('ENOVIA_UNIT',inplace=True)
#         units_dict = units_table.to_dict()['LVS_UNIT']
#         return units_dict
#     except Exception as e :
#         print('Exception', str(e))
    
