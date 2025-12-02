import websockets
import json
import logging
from sanic import Blueprint
from services.websocket.global_variable_manager import put_response
from services.websocket.login_service import login_verify
from services.websocket.device_sys_status_service import device_sys_status_update
from services.websocket.heartbeat import handle_heartbeat, record_business_activity
from services.websocket.global_variable_manager import delete_ws_from_connected_device
from services.websocket.update_status import update_database_status
from services.websocket.thbiz import th_upload_handler


bp_websocket = Blueprint('bp_ws')


async def response_recv(param):
    logging.info(f"[srv] [recv] recv response: {param}")
    # 当接收到 response，也可认为是业务往来
    device_id = param.get("device_id")
    if device_id:
        await record_business_activity(device_id)
    await put_response(param)


async def disconnected(param):
    logging.info(f"[srv] [dis] recv disconnected sigh")
    device_id = param.get("device_id")
    update_database_status("inactive", device_id)
    await delete_ws_from_connected_device(device_id)

METHOD_MAP = {
    "response_recv": response_recv,
    "disconnected": disconnected
}


@bp_websocket.websocket("/api/v1/devices/auth/ws")
async def websocket_handler(_request, ws):
    logging.info(f"[srv] [recv] <WebSocket> : enter websocket_handler ")
    """处理 WebSocket 连接"""
    try:
        async for message in ws:
            try:
                message_data = json.loads(message)
                logging.info(f"[srv] [recv] <WebSocket> : {message_data} ")
                params = message_data.get("param", {})
                device_id = params.get("device_id")
                device_password = params.get("password")

                if message_data["method"] == "login":
                    await login_verify(device_id, device_password, ws)
                elif message_data["method"] == "device_sys_status_update":
                    await device_sys_status_update(params, ws)
                    if device_id:
                        await record_business_activity(device_id)
                elif message_data["method"] == "handle_heartbeat":
                    await handle_heartbeat(params, ws)
                    # heartbeat本身可看作业务往来，更新一下业务时间，防止空闲误判
                    if device_id:
                        await record_business_activity(device_id)
                elif message_data["method"] == "th_upload":
                    # 完成函数
                    await th_upload_handler(params, ws)
                    if device_id:
                        await record_business_activity(device_id)
                elif message_data["method"] in METHOD_MAP:
                    func = METHOD_MAP[message_data["method"]]
                    await func(params)
                    if device_id:
                        await record_business_activity(device_id)
                else:
                    logging.error(f"[srv] Invalid method {message_data['method']}")

            except json.JSONDecodeError:
                logging.error(f"[srv] Invalid JSON received: {message}")
    except websockets.ConnectionClosed:
        logging.error("[srv] Connection closed.")
    except Exception as e:
        logging.error(f"[srv] Unexpected error: {e}")
