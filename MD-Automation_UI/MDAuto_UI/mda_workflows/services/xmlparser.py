# Generically Prases XML to json.

import json
import xmltodict

class XmlConverter:
    def __init__(self):
        print('Instantiating XmlConverter Class...')
    
    def parse_xml_file(self, filepath):
        with open(filepath) as xml_file:
            data_dict = xmltodict.parse(xml_file.read())
        json_data = json.dumps(data_dict)
        
        return json_data

    def parse_xml_string(self, xmlstring):
        xmlstring = str(xmlstring).strip()
        data_dict = xmltodict.parse(xmlstring)
        json_data = json.dumps(data_dict)
        return json_data

if __name__ == '__main__':
    X = XmlConverter()

    # filepath = 'app/services/temp/Generic pgPLIBUOM CUBIC METER.xml'
    # d = X.parse_xml_file(filepath)
    # print(d)

    xmlstring = """
        <?xml version="1.0" ?>
        <SOAP-ENV:Envelope xmlns:SOAP-ENV="http://www.w3.org/2003/05/soap-envelope">   
            <SOAP-ENV:Body>
                <ns0:PLMDataHandlerResponse xmlns:ns0="http://www.pg.com/esb/response">
                    <ns2:extractDataResponse xmlns:ns2="http://datahandler.sogeti.com/">
                        <ns2:Response>
                            <EnoviaObjects xmlns="http://www.pg.com/Generic_v1">
                                <EnoviaObject>
                                    <Activity/>
                                    <Type>pgPLIBUOM</Type>
                                    <Name>CUBIC METER</Name>
                                    <Revision>-</Revision>
                                    <ObjectId>20336.41905.9632.17607</ObjectId>
                                    <State>Active</State>
                                    <Modified>5/16/2015 12:13:24 AM</Modified>
                                    <Originated>11/10/2012 3:16:55 AM</Originated>
                                    <Description/>
                                    <Owner>creator</Owner>
                                    <Policy>pgPicklistItem</Policy>
                                    <Attributes>
                                        <Attribute>
                                            <Name>pgShortCode</Name>
                                            <DataType>string</DataType>
                                            <Value>M3</Value>
                                        </Attribute>
                                        <Attribute>
                                            <Name>pgPLReleaseDate</Name>
                                            <DataType>timestamp</DataType>
                                            <Value>6/18/2013 11:42:48 AM</Value>
                                        </Attribute>
                                    </Attributes>
                                    <Relationships>
                                        <Relationship>
                                            <UIDisplayName/>
                                            <Name>pgPLChangeRequest</Name>
                                            <RelationshipId>20336.41905.13249.33200</RelationshipId>
                                            <FromRelationshipName/>
                                            <FromRelationshipId/>
                                            <FromType>pgPLIBUOM</FromType>
                                            <FromName>CUBIC METER</FromName>
                                            <FromRevision>-</FromRevision>
                                            <FromObjectId>20336.41905.9632.17607</FromObjectId>
                                            <ToRelationshipName/>
                                            <ToRelationshipId/>
                                            <ToType>pgPLChangeRequest</ToType>
                                            <ToName>PLCR_7523</ToName>
                                            <ToRevision/>
                                            <ToObjectId>20336.41905.13249.48583</ToObjectId>
                                            <RelationshipAttributes/>
                                        </Relationship>
                                    </Relationships>
                                    <MidRelationships/>
                                </EnoviaObject>
                            </EnoviaObjects>
                        </ns2:Response>
                    </ns2:extractDataResponse>
                </ns0:PLMDataHandlerResponse>   
            </SOAP-ENV:Body>
        </SOAP-ENV:Envelope>    
    """
    d = X.parse_xml_string(xmlstring)
    print(d)