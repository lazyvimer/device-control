from sanic.helpers import json_dumps
from sanic.request import Request
from sanic import Blueprint, response, Sanic
import json
import logging
from sanic.response import json as sanic_json
from datetime import datetime
from config.envar import MYSQL_USER, MYSQL_HOST, MYSQL_PASSWORD, MYSQL_DATABASE
from services.http.database import DataBaseUser
from services.http.post_requests_handler import DeviceRegistrationParser, GroupRegistrationParser, \
    RelationshipRegisterParser, RegistrationParser
from services.websocket.command_service import send_command
from services.http.formatter import convert_datetime, get_devices_dict, get_device_groups_dict, \
    get_device_groupsonly_dict, get_group_info, get_group_device_info, get_relation_info, pre_get_device_group_list
from services.websocket.update_status import update_database_status
from services.websocket.global_variable_manager import get_ws_from_connected_device

bp_http = Blueprint("http")


@bp_http.post("/api/v1/devices")
async def register_devices(request: Request):
    logging.info(f"[srv] [recv] {request} : {request.json})")
    message = request.json
    try:
        db = DataBaseUser(host=MYSQL_HOST, user=MYSQL_USER, password=MYSQL_PASSWORD, name=MYSQL_DATABASE)
        new_device = DeviceRegistrationParser(request_body=json.dumps(message))
        db.insert(new_device.parsed_info, insert_devices=True)
    except Exception as e:
        logging.error(f"[srv] register_devices error: {e}")
        return response.json(
            {
                "status": 0,
                "message": f"[srv] register_devices error: {e}"
            }
        )
    logging.info(f"[srv] register_devices success")
    return response.json(
        {
            "status": 1,
            "message": "device registration succeeded."
        }
    )

@bp_http.get("/api/v1/devices/<device_id>")
async def get_device_by_id(request, device_id):
    logging.info(f"[srv] [recv] GET device by id: {device_id}")

    db = DataBaseUser(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        name=MYSQL_DATABASE
    )

    devices_value = db.query(query_devices=True, device_id=device_id)
    devices_list = get_devices_dict(devices_value)

    if not devices_list:
        return response.json({
            "status": 0,
            "message": f"device with id: {device_id} not found."
        })

    return sanic_json(
        {
            "status": 1,
            "message": f"device with id: {device_id} found.",
            "device": devices_list[0]
        },
        dumps=lambda obj: json.dumps(obj, default=convert_datetime)
    )

@bp_http.get("/api/v1/devices")
async def get_devices(request):
    logging.info(f"[srv] [recv] args = {request.args}")

    model_str = request.args.get("model")
    sn_str = request.args.get("sn")

    db = DataBaseUser(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        name=MYSQL_DATABASE
    )

    # 查询逻辑：如果提供 model+sn → 筛选；否则 → 查全部
    if model_str and sn_str:
        devices_value = db.query(
            query_devices=True,
            hardware_model=model_str,
            hardware_sn=sn_str
        )
        query_mode = "model_sn"
    elif model_str or sn_str:
        return response.json({
            "status": 0,
            "message": "Both 'model' and 'sn' must be provided together."
        })
    else:
        devices_value = db.query(query_devices=True)
        query_mode = "all"

    devices_list = get_devices_dict(devices_value)

    # 没查到
    if not devices_list:
        if query_mode == "all":
            return response.json({
                "status": 0,
                "message": "There is no device yet. Add some devices first."
            })
        else:
            return response.json({
                "status": 0,
                "message": f"No device found for model={model_str}, sn={sn_str}"
            })

    # 查 model+sn：单资源 or 多资源都支持
    if query_mode == "model_sn":
        return sanic_json(
            {
                "status": 1,
                "message": f"device(s) with model={model_str} and sn={sn_str} found.",
                "devices": devices_list
            },
            dumps=lambda obj: json.dumps(obj, default=convert_datetime)
        )

    # 查全部
    return sanic_json(
        {
            "status": 1,
            "message": f"{len(devices_list)} devices found.",
            "devices": devices_list
        },
        dumps=lambda obj: json.dumps(obj, default=convert_datetime)
    )

from sanic import response

@bp_http.delete("/api/v1/devices/<device_id>")
async def delete_device(request, device_id):
    logging.info(f"[srv] [DELETE] /api/v1/devices/{device_id}")

    # 1. 先检查设备是否存在，避免误报删除成功
    db_check = DataBaseUser(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        name=MYSQL_DATABASE,
    )
    devices = db_check.query(query_devices=True, device_id=device_id)
    if not devices:
        return response.json(
            {
                "status": 0,
                "message": f"device with id='{device_id}' not found.",
            }
        )

    # 2. 真正执行删除：先删 device_system_status，再删 devices
    db = DataBaseUser(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        name=MYSQL_DATABASE,
    )

    try:
        db.connect_to_database()

        # 删除设备系统状态
        db.execute_sql_script(
            "DELETE FROM device_system_status WHERE device_id = %s",
            (device_id,),
        )

        # 删除设备本身
        db.execute_sql_script(
            "DELETE FROM devices WHERE device_id = %s",
            (device_id,),
        )

    except RuntimeError as e:
        logging.exception("[srv] [DELETE] failed to delete device")
        return response.json(
            {
                "status": 0,
                "message": f"failed to delete device with id='{device_id}': {e}",
            }
        )
    finally:
        db.close_connection()

    # 3. 删除成功
    return response.json(
        {
            "status": 1,
            "message": f"device with id='{device_id}' deleted successfully.",
        }
    )


@bp_http.put("/api/v1/devices")
async def update_device(request):
    logging.info(f"[srv] [recv] {request} : {request.json})")
    message = request.json
    db = DataBaseUser(host=MYSQL_HOST, user=MYSQL_USER, password=MYSQL_PASSWORD, name=MYSQL_DATABASE)
    upd_device = DeviceRegistrationParser(request_body=json.dumps(message))
    db.update(update_devices=True, update_single_attribute=False, update_information=upd_device.parsed_info)

    return response.json(
        {
            "status": 1,
            "message": "device information updated."
        }
    )

@bp_http.get(f"/api/v1/devices/command/<command_name>/<device_id>")
async def command(request: Request, command_name: str, device_id: str):
    logging.info(f"[srv] [recv] {request} : {request.json})")
    code = 1
    msg = "success"
    try:
        # 获取查询参数 params
        params_str = request.args.get("params", "{}")  # 默认值为 "{}"

        # 调用 send_command 函数
        await send_command(device_id=device_id, command=command_name, param=params_str)
    except Exception as e:
        code = 0
        msg = str(e)
    response_json = {
        "status": code,
        "message": msg
    }
    logging.info(f"[srv] [resp] {response_json}")
    return response.json(response_json)


@bp_http.post(f"/api/v1/devices/send_data/<device_id>")
async def data(request: Request, device_id: str):
    logging.info(f"[srv] [recv] {request} : {request.json})")
    message_json = request.json
    message = message_json["param"]
    code = 1
    msg = "success"
    try:
        data_json = {
            "jsonrpc": "2.0",
            "method": "data_recv",
            "param": message
        }
        ws = await get_ws_from_connected_device(device_id)
        # 调用 send 函数
        await ws.send(json_dumps(data_json))
    except Exception as e:
        code = 0
        msg = str(e)
    response_json = {
        "status": code,
        "message": msg
    }
    logging.info(f"[srv] [resp] {response_json}")
    return response.json(response_json)


