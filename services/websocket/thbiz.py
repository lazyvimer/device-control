# services/websocket/thbiz.py
import json
import logging
import httpx
import os

# 设备业务数据将 POST 到这个 URL
CLOUD_FLOW_URL = os.getenv("CLOUD_FLOW_URL")   # ← 你替换成自己的 CloudFlow / SAE / FC 地址


async def th_upload_handler(params, ws):
    """
    处理温湿度(th)业务上报：
    1. 校验参数
    2. 把业务数据 POST 到 CLOUD_FLOW_URL
    3. 把 CloudFlow 的响应（或错误）写回 WebSocket
    """

    device = params.get("device")
    data = params.get("data")
    message_id = params.get("message_id")

    logging.info(
        f"[srv] [th] recv th_upload: message_id={message_id}, device={device}, data={data}"
    )

    if device is None or data is None or message_id is None:
        resp = {
            "jsonrpc": "2.0",
            "method": "response_recv",
            "param": {
                "status": "error",
                "message_id": message_id,
                "message": "Invalid th_upload parameters",
            },
        }
        await ws.send(json.dumps(resp))
        logging.error(f"[srv] [th] th_upload invalid params: {params}")
        return

    report_data = {
        "notification": [
            {"from": "UESTC", "to": "2921761604@qq.com"},
            {"from": "UESTC", "to": "2752990987@qq.com"},
            {"from": "UESTC", "to": "1130785805@qq.com"},
            # {"from": "UESTC", "to": "1563261495@qq.com"},
        ],
        "device": device,
        "data": data,
    }

    # ---------- 调用 CloudFlow ----------
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            cloudflow_resp = await client.post(
                url=CLOUD_FLOW_URL,
                json=report_data,
            )

        cloudflow_json = cloudflow_resp.json()

        logging.info(
            f"[srv] [th] CloudFlow responded: status={cloudflow_resp.status_code}, body={cloudflow_json}"
        )

        # ---------- 给客户端的 WebSocket 回执（成功） ----------
        resp = {
            "jsonrpc": "2.0",
            "method": "response_recv",
            "param": {
                "status": "success",
                "device": device,
                "data": data,
                "cloudflow_status": cloudflow_resp.status_code,
                "cloudflow_response": cloudflow_json,
                "message_id": message_id,
            },
        }

    except Exception as e:
        logging.error(f"[srv] [th] CloudFlow request failed: {e}")

        # ---------- 给客户端的 WS 回执（失败） ----------
        resp = {
            "jsonrpc": "2.0",
            "method": "response_recv",
            "param": {
                "status": "error",
                "message_id": message_id,
                "message": f"CloudFlow request failed: {e}",
            },
        }

    # ---------- 最终把响应写回 WebSocket ----------
    await ws.send(json.dumps(resp))
    logging.info(f"[srv] [th] responded to device: {resp}")

# # services/websocket/thbiz.py
# import json
# import logging
# import httpx
# import requests
#
# CLOUD_FLOW_URL="http://localhost:8080/cloudflow"
#
# async def th_upload_handler(params, ws):
#     """
#     处理温湿度(th)业务上报：
#     - 从 params 中解析 device_id / temperature / humidity / message_id
#     - 做基础校验
#     - 通过 WebSocket 回一条 JSON-RPC 响应（response_recv），
#       让客户端那边 await get_response() 能收到并匹配 message_id
#     """
#     device = params.get("device")
#     data = params.get("data")
#     message_id = params.get("message_id")
#
#     logging.info(
#         f"[srv] [th] recv th_upload: message_id={message_id},device={device}, data={data}"
#     )
#
#     # 简单参数校验
#     if device is None or data is None or message_id is None:
#         resp = {
#             "jsonrpc": "2.0",
#             "method": "response_recv",
#             "param": {
#                 "status": "error",
#                 "message_id": message_id,
#                 "message": "Invalid th_upload parameters",
#             },
#         }
#         await ws.send(json.dumps(resp))
#         logging.error(f"[srv] [th] th_upload invalid params: {params}")
#         return
#
#     report_data = {
#         "notification":[
#             {"from": "UESTC", "to": "2921761604@qq.com"},
#             # {"from": "UESTC", "to": "2752990987@qq.com"},
#             # {"from": "UESTC", "to": "1130785805@qq.com"},
#             # {"from": "UESTC", "to": "1563261495@qq.com"},
#         ],
#         "device": device,
#         "data": data,
#     }
#
#     try:
#         resp = requests.post(CLOUD_FLOW_URL, json=report_data)
#         if resp.status_code == 200:
#             print("数据上报成功")
#         else:
#             print("请求失败，状态码:", resp.status_code)
#     except requests.exceptions.RequestException as e:
#         print(f"请求过程中出现错误: {e}")
#
#
#     # 这里只做「回复」即可，不入库
#     resp = {
#         "jsonrpc": "2.0",
#         "method": "response_recv",
#         "param": {
#             "status": "success",
#             "device": device,
#             "data": data,
#             "message_id": message_id,
#         },
#     }
#
#     await ws.send(json.dumps(resp))
#     logging.info(f"[srv] [th] th_upload responded: {resp}")
