import json
import logging
import aiomysql

from config.envar import MYSQL_USER, MYSQL_HOST, MYSQL_PASSWORD, MYSQL_DATABASE


async def device_sys_status_update(param, ws):
    """
    处理设备状态上传。
    """
    # logging.info(f"[srv] Received device status update: {param}")
    result = await store_device_sys_status(param)  # 调用存储服务
    await ws.send(json.dumps(result))
    # logging.info(f"[srv] Database update result: {result}")

async def store_device_sys_status(params):
    """
    接收并存储客户端上报的设备状态信息。
    """
    device_id = params.get("device_id", None)
    status = params.get("status", None)
    message_id = params.get("message_id", None)

    if not device_id or not status:
        return {
            "jsonrpc": '2.0',
            "method": "response_recv",
            "param": {
                "status": "error",
                "message_id": message_id,
                "message": "Invalid parameters"
            }
        }

    try:
        # 数据库连接配置
        conn = await aiomysql.connect(
            host=MYSQL_HOST,
            port=3306,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            db=MYSQL_DATABASE
        )

        async with conn.cursor() as cursor:
            query = """
            INSERT INTO device_system_status (device_id, cpu, mem, disk)
            VALUES (%s, %s, %s, %s) as new_values
            ON DUPLICATE KEY UPDATE
            cpu=new_values.cpu, mem=new_values.mem, disk=new_values.disk, updated_at=CURRENT_TIMESTAMP
            """
            # 格式化数据为 JSON
            cpu_json = json.dumps(status.get("cpu", {}))
            mem_json = json.dumps(status.get("mem", {}))
            disk_json = json.dumps(status.get("disk", {}))

            # 执行插入或更新操作
            await cursor.execute(query, (device_id, cpu_json, mem_json, disk_json))
            await conn.commit()

        return {
            "jsonrpc": '2.0',
            "method":  "response_recv",
            "param": {
                "status": "success",
                "message_id": message_id
            }

        }
    except Exception as e:
        return {
            "jsonrpc": '2.0',
            "method": "response_recv",
            "param": {
                "status": "error",
                "message_id": message_id,
                "message": str(e)
            }
        }
    finally:
        conn.close()