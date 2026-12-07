import os
import sys
import pymongo
import pandas as pd
import numpy as np
import certifi
from networksecurity.logging.logger import logging
from networksecurity.exception.exception import NetworkSecurityException

import dotenv
dotenv.load_dotenv()
MONGO_URI = os.getenv('MONGO_DB_URL')

class NetworkDataExtract:
    def __init__(self,database,collection):
        try:
            self.mongo_client = pymongo.MongoClient(MONGO_URI,tlsCAFile=certifi.where())
            self.database = self.mongo_client[database]
            self.collection = self.database[collection]
        except Exception as e:
            raise NetworkSecurityException(e,sys)
        
    def csv_to_json_convertor(self,file_path):
        try:
            data = pd.read_csv(file_path)
            records = data.to_dict(orient='records')
            return records
        
        except Exception as e:
            raise NetworkSecurityException(e,sys)

    def insert_data_to_mongo(self,records):
        try:
            self.collection.insert_many(records)
            print(records)
            return len(records)

        except Exception as e:
            raise NetworkSecurityException(e,sys)


if __name__ =='__main__':
    file_path = r"D:\Projects\NetworkSecurity\Network_Data\phisingData.csv"
    network_data = NetworkDataExtract('test_net_db',"phising_data")
    rec = network_data.csv_to_json_convertor(file_path=file_path)
    network_data.insert_data_to_mongo(records=rec)