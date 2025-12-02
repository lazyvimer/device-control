from services.http.database import DataBaseUser
from config.envar import MYSQL_USER,MYSQL_HOST,MYSQL_PASSWORD,MYSQL_DATABASE

def update_database_status(message,device_id):
    db=DataBaseUser(host=MYSQL_HOST,user=MYSQL_USER,password=MYSQL_PASSWORD,name=MYSQL_DATABASE)
    try:
        if message == "active" or message == "inactive":
            new_status={"device_status":message}
            db.update(update_single_attribute=True,update_devices=True,device_id=device_id,update_information=new_status)
        else:
            raise Exception("status update failed!")
    finally:
        return "status successfully update!"


