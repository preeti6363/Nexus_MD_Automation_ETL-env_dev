import labvantage
import config
import pandas as pd


def test_create_product_endpoint():
    C = config.MdmaConfig()
    LV = labvantage.Services(mdma_config=C)

    s_productid = 'MDMA_Test_JF_2023_Jun_01_1'
    s_productversionid = '1'
    u_revisionnumber = '001'
    productdesc = 'MDMA Test'
    productclassification = 'Finished Product Part'
    productmodeflag = 'F'
    sampletypeid = 'Finished'
    checkinsdiflag = 'Y'

    data = [
        s_productid,
        s_productversionid,
        u_revisionnumber,
        productdesc,
        productclassification,
        productmodeflag,
        sampletypeid,
        checkinsdiflag,
    ]

    cols = [
        's_productid',
        's_productversionid',
        'u_revisionnumber',
        'productdesc',
        'productclassification',
        'productmodeflag',
        'sampletypeid',
        'checkinsdiflag',
    ]

    df = pd.DataFrame([data], columns=cols)
    print(f'NEXUS Environment: {C.environment}')
    print(f'NEXUS Token: {C.labvantage_rest_token[:4]}...')
    print(f'URL: {LV.addsdi_url}')

    LV.create_products(df)
    LV.conn.close()

def test_query_database_endpoint():
    C = config.MdmaConfig()
    LV = labvantage.Services(mdma_config=C)

    sql = "SELECT departmentid, departmentdesc FROM LV_SENSORY_PROD.department WHERE ROWNUM < 3"

    df = LV.query_oracle_to_df(sql)
    
    LV.conn.close()

if __name__ == '__main__':
    test_create_product_endpoint()
    #test_query_database_endpoint()