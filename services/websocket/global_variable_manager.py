import asyncio
import logging

# from threading import Lock
#
#
# class GlobalVariableManager:
#     _instance = None  # 存储单例实例
#     _lock = Lock()  # 确保线程安全
#
#     def __new__(cls, *args, **kwargs):
#         """实现线程安全的单例模式"""
#         if not cls._instance:
#             with cls._lock:
#                 if not cls._instance:  # 双重检查锁
#                     cls._instance = super(GlobalVariableManager, cls).__new__(cls)
#         return cls._instance
#
#     def __init__(self):
#         """初始化"""
#         if not hasattr(self, "initialized"):  # 确保初始化代码只运行一次
#             self.connected_device = {}
#             self.ws_lock = asyncio.Lock()
#             self.response_queue = asyncio.Queue(maxsize=100)
#             self.initialized = True  # 标记初始化完成
#
#     async def add_connected_device(self, ws, device_id):
#         """添加连接设备"""
#         async with self.ws_lock:
#             self.connected_device[device_id] = ws
#
#     async def get_ws_from_connected_device(self, device_id):
#         """根据设备ID获取连接"""
#         async with self.ws_lock:
#             ws = self.connected_device.get(str(device_id))
#             if ws is None:
#                 logging.error(f"[srv] no connected device with id {device_id}")
#             return ws
#
#     async def put_response(self, param):
#         """向响应队列添加数据"""
#         await self.response_queue.put(param)
#
#     async def get_response(self):
#         """从响应队列获取数据"""
#         return await self.response_queue.get()
#
#
# # 全局访问点，获取单例实例
# def get_global_variable_manager():
#     return GlobalVariableManager()
# 创建全局变量管理器实例
# global_variable_manager = GlobalVariableManager()

#
# 定义全局字典和锁
connected_device = {}
ws_lock = asyncio.Lock()

response_queue = asyncio.Queue(maxsize=100)  # 设置队列容量


async def add_connected_device(ws, device_id):
    global connected_device
    async with ws_lock:
        connected_device[device_id] = ws


async def get_ws_from_connected_device(device_id):
    async with ws_lock:
        ws = connected_device.get(device_id)
        if ws is None:
            logging.error(f"[srv] no connected device with id {device_id}")
            return None
    return ws


async def delete_ws_from_connected_device(device_id):
    async with ws_lock:
        ws = connected_device.get(device_id)
        if ws is None:
            del connected_device[device_id]
        else:
            logging.error(f"[srv] no connected device with id {device_id}")


async def put_response(param):
    await response_queue.put(param)


async def get_response():
    return await response_queue.get()
