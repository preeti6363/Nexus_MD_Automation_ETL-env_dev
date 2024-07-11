import pandas as pd
import pyodbc
import time

# Class for Querying Against the CDL for EBOM.
class StcAnatlyics:
    # Constructor
    def __init__(self):
        print('Instantiating CDL class')
        # Connection to the STC Analytics Server.
        self.conn = self.__get_connection()

    # Method for connecting to the CDL.  Returns a SQL Server Database Connection    
    def __get_connection(self):
        conn_str = (
            r'Driver={ODBC Driver 17 for SQL Server};'
            r'Server=stcanalyticsdiy.pg.com;'
            r'Database=WMW;'
            r'Trusted_Connection=yes;'
        )
        
        max_tries = 3
        for i in range (0,max_tries,1):
            try:
                conn = pyodbc.connect(conn_str)
                return conn
            except Exception as e:
                if(i == max_tries-1):
                    print('Unable to connect to CDL')
                    print(e)
                    quit()
                time.sleep(i*5)
            # return conn

    # Query CDL returning the results in a pandas DataFrame.
    def query_df(self,sql):
        print(sql)
        df = pd.read_sql(sql,con=self.conn)
        df = df.reset_index(drop=True)
        return df    

if __name__ == '__main__':
    stc = StcAnatlyics()
    print(stc.conn)

    sql = """
        SELECT DISTINCT
            LEFT(mep.Name,3) AS equivalent_type	
            , mep.Parent_Name AS mat_name
            , mep.Parent_Revision AS mat_revision
            , mep.Parent_State AS mat_state
            , mep.Parent_Type AS mat_type
            , mep.Parent_Description AS mat_description
            , mep.Name AS equivalent_name
            , mep.Revision AS equivalent_revision
            , mep.State AS equivalent_state
            , mep.Type AS equivalent_type
            , mep.Description equivalent_description
            , mep.xVendorID AS vendor_code
            , mep.xVendor AS vendor_name
            , pqr.Name AS pqr_name
            , pqr.Revision AS pqr_revision
            , pqr.State AS pqr_state
            , pqr.Plant_ID pqr_plant_code
            , pqr.PlantTitle pqr_plant_name
            , mfg.pgisactivated activated
            , mfg.pgisauthdtoproduce authorized_to_produce
            , mfg.pgisauthdtouse authroized_to_use
            , mfg.pgisauthdtoview authroized
        FROM DIY.DSM.ManufacturerEquivalentPart_MEP mep
        LEFT JOIN DIY.DSM.PartQualificationReport_PQR pqr
            ON mep.MEP_SID = pqr.MEP_SID
        LEFT JOIN WMW.GBL_PLM.mfgresponsibility_l mfg 
            ON CONCAT(pqr.PlantTitle,'~',pqr.Plant_ID) = mfg.from_name
            AND pqr.Name = mfg.to_name
            AND pqr.Revision = mfg.to_revision
        WHERE mep.Parent_Name = '10045214' and mep.Parent_Revision = '013'
        ORDER BY mep.Name, pqr.Name    
    """
    df = stc.query_df(sql)
    print(df)