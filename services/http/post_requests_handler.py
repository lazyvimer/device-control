import json
from typing import Optional, Any

from services.http.encrypt import generate_salt, generate_secret


class RegistrationParser:
    def __init__(self, expected_method: str, expected_params_key: str, request_body: str = None):
        """
        初始化解析器并解析请求体。

        Parameters:
            expected_method (str): 预期的请求方法。
            expected_params_key (str): 预期的参数键。
            request_body (str): JSON-RPC 请求的字符串格式，如有提供。
        """
        self.parsed_info = {}
        if request_body:
            self.parse_request(request_body, expected_method, expected_params_key)

    def parse_request(self, request_body: str, expected_method: str, expected_params_key: str) -> None:
        """解析 JSON-RPC 请求并提取相关信息。"""
        try:
            # 解析 JSON 字符串
            request = json.loads(request_body)

            # 验证 JSON-RPC 版本和方法
            if request.get("jsonrpc") != "2.0":
                raise ValueError("Invalid JSON-RPC version.")

            if request.get("method") != expected_method:
                raise ValueError("Invalid method.")

            params = request.get("params", {})
            entity_info = params.get(expected_params_key, {})

            # 提取各项信息
            self.parsed_info = self.extract_info(entity_info)

        except json.JSONDecodeError:
            self.parsed_info = {"error": "Invalid JSON format."}
        except Exception as e:
            self.parsed_info = {"error": str(e)}

    def extract_info(self, entity_info: dict) -> dict:
        """提取信息的基方法，需在子类中实现。"""
        raise NotImplementedError("Subclasses must implement this method.")

    def get_value_by_attribute(self, attribute: str) -> Optional[Any]:
        """
        根据属性名获取相应的属性值。

        Parameters:
            attribute (str): 属性的名称。

        Returns:
            Optional[Any]: 返回对应属性值，如果不存在则返回 None。
        """
        keys = attribute.split(".")
        value = self.parsed_info

        try:
            for key in keys:
                value = value[key]  # 深度递归获取属性值
            return value
        except KeyError:
            return None

class DeviceRegistrationParser(RegistrationParser):
    def __init__(self, request_body: str):
        super().__init__(expected_method="Device", expected_params_key="device_info", request_body=request_body)

    def extract_info(self, entity_info: dict) -> dict:
        password=str(entity_info.get("authentication_info", {}).get("password"))
        salt= generate_salt()
        secret= generate_secret(salt,password)
        """提取设备信息。"""
        return {
            "device_id": entity_info.get("device_id"),
            "device_name": entity_info.get("device_name"),
            "device_status": entity_info.get("device_status"),
            "created_at": entity_info.get("created_time"),
            "updated_at": entity_info.get("updated_time"),
            "hardware_sn": entity_info.get("hardware_info", {}).get("serial_number"),
            "hardware_model": entity_info.get("hardware_info", {}).get("model"),
            "network_type": entity_info.get("hardware_info", {}).get("network_card_type"),
            "ipv4_address": entity_info.get("hardware_info", {}).get("ipv4_address"),
            "mac_address": entity_info.get("hardware_info", {}).get("mac_address"),
            "wifi_mac_address": entity_info.get("hardware_info", {}).get("wifi_mac_address"),
            "lte_imei": entity_info.get("hardware_info", {}).get("lte_imei"),
            "salt": salt,
            "secret": secret,
            "driver_version": entity_info.get("software_info", {}).get("driver_version"),
            "driver_updated_at": entity_info.get("software_info", {}).get("last_update_time"),
        }

class GroupRegistrationParser(RegistrationParser):
    def __init__(self, request_body: str):
        super().__init__(expected_method="Group", expected_params_key="group_info", request_body=request_body)

    def extract_info(self, entity_info: dict) -> dict:
        """提取设备组信息。"""
        return {
            "group_id": entity_info.get("group_id"),
            "group_name": entity_info.get("group_name"),
            "created_at": entity_info.get("created_time"),
            "updated_at": entity_info.get("updated_time"),
        }

class RelationshipRegisterParser(RegistrationParser):
    def __init__(self, request_body: str):
        super().__init__(expected_method="registerRelationship", expected_params_key="relation_info", request_body=request_body)

    def extract_info(self, entity_info: dict) -> dict:
        """提取设备与设备组关系信息。"""
        return {
            "device_id": entity_info.get("device_id"),
            "group_id": entity_info.get("group_id"),
        }
