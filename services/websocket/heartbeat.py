# heartbeat.py

import asyncio
import logging
import time
import json

from pyexpat.errors import messages
from services.websocket.global_variable_manager import ws_lock, connected_device
from services.websocket.update_status import update_database_status

heartbeat_interval = 30  # 心跳间隔时间（秒）
heartbeat_timeout = heartbeat_interval * 3  # 超时时间（90秒）

# 存储设备的最后心跳时间
device_last_heartbeat = {}
# 新增：存储设备的最后业务时间
device_last_business_time = {}
heartbeat_lock = asyncio.Lock()


async def record_business_activity(device_id):
    """
    服务端有业务往来（例如接收到设备的业务命令、状态更新）时调用该函数更新业务时间。
    """
    async with heartbeat_lock:
        device_last_business_time[device_id] = time.time()


async def handle_heartbeat(params, ws):
    """
    处理来自客户端的心跳消息
    """
    device_id = params.get("device_id")
    timestamp = params.get("timestamp")
    message_id = params.get("message_id")
    if not device_id:
        logging.error("[srv] Heartbeat received without device_id.")
        heartbeat_response = {
           "jsonrpc": '2.0',
           "method": "response_recv",
           "param": {
               "status": "error",
               "message_id": message_id,
               "message": "Lack device_id"
           }
        }
        try:
            await ws.send(json.dumps(heartbeat_response))
        except Exception as e:
            logging.error(f"[srv] Failed to send heartbeat error response: {e}")
        return

    async with heartbeat_lock:
        device_last_heartbeat[device_id] = time.time()
        logging.info(f"[srv] Heartbeat: Received from device {device_id} at {timestamp}.")

    # 发送心跳确认回复
    heartbeat_response = {
        "jsonrpc": "2.0",
        "method": "response_recv",
        "param": {
            "status": "success",
            "device_id": device_id,
            "message_id": message_id,
        }
    }
    try:
        await ws.send(json.dumps(heartbeat_response))
        logging.debug(f"[srv] Sent heartbeat_response to device {device_id}.")
    except Exception as e:
        logging.error(f"[srv] Failed to send heartbeat_response to device {device_id}: {e}")


async def _monitor_heartbeats():
    """
    后台任务：定期检查设备的心跳状态
    """
    try:
        while True:
            await asyncio.sleep(heartbeat_interval)
            current_time = time.time()
            async with heartbeat_lock:
                for device_id, last_time in list(device_last_heartbeat.items()):
                    if current_time - last_time > heartbeat_timeout:
                        # 心跳已超时，检查最近业务往来
                        business_time = device_last_business_time.get(device_id)
                        if business_time and (current_time - business_time <= heartbeat_timeout):
                            # 最近有业务往来且未超过超时周期，用业务时间代替心跳时间
                            device_last_heartbeat[device_id] = business_time
                            logging.info(f"[srv] Device {device_id} had recent business activity, updating heartbeat time.")
                        else:
                            # 没有最近业务往来，或业务也超时了，则删除连接
                            logging.warning(f"[srv] Device {device_id} missed heartbeat. Removing connection.")
                            async with ws_lock:
                                ws = connected_device.get(device_id)
                                if ws:
                                    await ws.close()
                                # if device_id in connected_device:
                                del connected_device[device_id]
                            # if device_id in device_last_heartbeat:
                                del device_last_heartbeat[device_id]
                            # if device_id in device_last_business_time:
                                del device_last_business_time[device_id]
                                update_database_status(device_id=device_id,message="inactive")
    except asyncio.CancelledError:
        logging.info("[srv] Heartbeat monitor task cancelled.")
    except Exception as e:
        logging.error(f"[srv] Heartbeat monitor encountered an error: {e}")


async def start_heartbeat_monitor(app):
    # 使用 app.config 来存储数据
    app.config.HEARTBEAT_MONITOR = asyncio.create_task(_monitor_heartbeats())
    logging.info("[srv] Heartbeat monitor started.")


async def stop_heartbeat_monitor(app):
    # 若之前您是使用 app['heartbeat_monitor'] 可改为从 app.config 中获取
    monitor = app.config.get('HEARTBEAT_MONITOR')
    if monitor:
        monitor.cancel()
        try:
            await monitor
        except asyncio.CancelledError:
            pass
    logging.info("[srv] Heartbeat monitor stopped.")
