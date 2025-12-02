from services.websocket.encrypt import generate_secret
from services.http.database import DataBaseUser
from config.envar import (MYSQL_USER, MYSQL_HOST, MYSQL_PASSWORD, MYSQL_DATABASE
, DEVICE_ID_POS_IN_QUERY_RETURN, SALT_POS_IN_QUERY_RETURN, SECRET_POS_IN_QUERY_RETURN)
from typing import Dict, Any
from services.websocket.global_variable_manager import add_connected_device
import json
import logging
from services.websocket.update_status import update_database_status


async def login_verify(device_id, password, ws):
    print("enter login_verify")
    try:
        db = DataBaseUser(host=MYSQL_HOST, user=MYSQL_USER, password=MYSQL_PASSWORD, name=MYSQL_DATABASE)
        device_db_information = db.query(device_id=device_id, query_devices=True)
        device_db_id = device_db_information[DEVICE_ID_POS_IN_QUERY_RETURN[0]][DEVICE_ID_POS_IN_QUERY_RETURN[1]]
        device_db_salt = device_db_information[SALT_POS_IN_QUERY_RETURN[0]][SALT_POS_IN_QUERY_RETURN[1]]
        device_db_secret = device_db_information[SECRET_POS_IN_QUERY_RETURN[0]][SECRET_POS_IN_QUERY_RETURN[1]]
        hashed_password = generate_secret(device_db_salt, password)
        # 返回 True/False 或状态信息
        if str(device_id) == str(device_db_id) and device_db_secret == hashed_password:
            response_json = {
                "jsonrpc": "2.0",
                "method": "login_response",
                "param": {
                    "status": "success",
                    "message": "Connection held"
                }
            }
            logging.info(f"[srv] Login successful for device {device_id}.")
            await add_connected_device(ws=ws, device_id=device_id)
            update_database_status(device_id=device_id,message="active")
            await ws.send(json.dumps(response_json))
        else:
            response_json = {
                "jsonrpc": "2.0",
                "method": "login_response",
                "param": {
                    "status": "failure",
                    "message": "Invalid device ID or password."
                }
            }
            logging.error(f"[srv] Login failed for device {device_id}: Invalid device ID or password.")
            await ws.send(json.dumps(response_json))
            update_database_status(device_id=device_id, message="inactive")
            await ws.close()  # 关闭连接
    except Exception as e:
        error_message = {"error": f"An unexpected exception occurs: {e}"}
        logging.error(error_message)
        await ws.send(json.dumps(error_message))
        await ws.close()  # 关闭连接
