import logging
import asyncio
import json
import uuid
from services.websocket.global_variable_manager import get_ws_from_connected_device, get_response, put_response
command_list = ["reboot", "upload_log", "shutdown"]
timeout_interval = 5  # 超时时间，单位：秒


async def send_command(device_id, command, param=None):
    # 获取 WebSocket 连接
    websocket = await get_ws_from_connected_device(str(device_id))
    # 向设备端发送指令
    id = str(uuid.uuid4())
    if command in command_list:
        request_json = {
            "jsonrpc": '2.0',
            "method": "command_recv",
            "param": {
                "command": command,
                "id": id,
                "param": param
            }
        }
    else:
        raise Exception("Unknown command")

    await websocket.send(json.dumps(request_json))
    logging.info(f"[srv] send request: {request_json}")

    try:
        # 等待特定 identifier 的响应
        while True:
            response = await asyncio.wait_for(get_response(), timeout=timeout_interval)
            if response.get("id") == id:
                logging.info(f"[srv] Received command response from device {id}: {response}")
                break
            else:
                logging.info(f"[srv] Ignored unrelated response: {response}")
                await put_response(response)
    except asyncio.TimeoutError:
        logging.error(f"[srv] Command {id} timed out.")
    except Exception as e:
        logging.error(f"[srv] An error occurred: {e}")


if __name__ == "__main__":
    send_command(111, "reboot")
