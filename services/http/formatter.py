from datetime import datetime

def convert_datetime(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()  # ISO 8601
    raise TypeError("Type not serializable")

def get_devices_dict(devices_value):
    # devices_value is a list, now we make it a dict
    # 定义键
    keys = [
        "device_id", "device_name", "device_status", "created_at", "updated_at",
        "hardware_sn", "hardware_model", "network_type", "ipv4_address",
        "mac_address", "wifi_mac_address", "lte_imei", "salt", "secret",
        "driver_version", "driver_updated_at"
    ]

    # 创建设备字典列表
    devices_list = []
    for device in devices_value:
        devices_dict = dict(zip(keys, device))
        devices_list.append(devices_dict)

    # 删除不需要的字段
    for device in devices_list:
        device.pop("salt", None)
        device.pop("secret", None)
    # OK, devices_list is a list of dicts, each dict contains several key-value pairs
    return devices_list

def pre_get_device_group_list(device_group_value):
    keys = [
        'device_id', 'device_name', 'device_status', 'created_at', 'updated_at',
        'hardware_sn', 'hardware_model', 'network_type', 'ipv4_address',
        'mac_address', 'wifi_mac_address', 'lte_imei', 'salt', 'secret',
        'driver_version', 'driver_updated_at', 'group_id', 'group_name',
        'group_created_at', 'group_updated_at'
    ]

    device_group_list = []
    for device in device_group_value:
        device_dict = dict(zip(keys, device))
        device_group_list.append(device_dict)

    for device in device_group_list:
        device.pop("salt", None)
        device.pop("secret", None)
    
    return device_group_list

def pre_get_device_info_dict(device_group_list):
    device_info_dict = {}
    for device in device_group_list:
        device_id = device["device_id"]
        device_info_dict[device_id] = {
            "device_name": device["device_name"],
            "device_status": device["device_status"],
            "created_at": device["created_at"],
            "updated_at": device["updated_at"],
            "hardware_sn": device["hardware_sn"],
            "hardware_model": device["hardware_model"],
            "network_type": device["network_type"],
            "ipv4_address": device["ipv4_address"],
            "mac_address": device["mac_address"],
            "wifi_mac_address": device["wifi_mac_address"],
            "lte_imei": device["lte_imei"],
            "driver_version": device["driver_version"],
            "driver_updated_at": device["driver_updated_at"]
        }
    return device_info_dict

def pre_get_group_info_dict(device_group_list):
    group_info_dict = {}
    for device in device_group_list:
        group_id = device["group_id"]
        group_info_dict[group_id] = {
            "group_name": device["group_name"],
            "group_created_at": device["group_created_at"],
            "group_updated_at": device["group_updated_at"]
        }
    return group_info_dict

def get_device_groups_dict(device_group_value):
    device_group_list = pre_get_device_group_list(device_group_value)
    device_info_dict = pre_get_device_info_dict(device_group_list)
    group_info_dict = pre_get_group_info_dict(device_group_list)

    device_to_group_dict = {}
    for device in device_group_list:
        device_id = device["device_id"]
        device_to_group_dict[device_id] = []
    
    for device in device_group_list:
        device_id = device["device_id"]
        device_to_group_dict[device_id].append(device["group_id"])

    return_list = []
    for device_id, group_list in device_to_group_dict.items():
        tmp_device_dict = {"device_id": device_id}
        tmp_device_dict.update(device_info_dict[device_id])

        return_group_list = []
        for group_id in group_list:
            tmp_group_dict = {"group_id": group_id}
            tmp_group_dict.update(group_info_dict[group_id])
            return_group_list.append(tmp_group_dict)
        
        final_dict = {
            "device": tmp_device_dict,
            "group": return_group_list
        }
        return_list.append(final_dict)

    return return_list

def get_group_device_info(device_group_value):
    device_group_list = pre_get_device_group_list(device_group_value)
    device_info_dict = pre_get_device_info_dict(device_group_list)
    group_info_dict = pre_get_group_info_dict(device_group_list)

    group_to_device_dict = {}
    for device in device_group_list:
        group_id = device["group_id"]
        group_to_device_dict[group_id] = []

    for device in device_group_list:
        group_id = device["group_id"]
        group_to_device_dict[group_id].append(device["device_id"])
    
    return_list = []
    for group_id, device_list in group_to_device_dict.items():
        tmp_group_dict = {"group_id": group_id}
        tmp_group_dict.update(group_info_dict[group_id])
        
        return_device_list = []
        for device_id in device_list:
            tmp_device_dict = {"device_id": device_id}
            tmp_device_dict.update(device_info_dict[device_id])
            return_device_list.append(tmp_device_dict)
        
        final_dict = {
            "group": tmp_group_dict,
            "device": return_device_list
        }
        return_list.append(final_dict)

    return return_list


def get_device_groupsonly_dict(device_group_value):
    """
    从设备与分组的元组数据中提取分组信息并重新整理格式

    :param device_group_value: 包含设备与分组信息的元组数据
    :return: 重新整理后的字典列表
    """

    res = get_device_groups_dict(device_group_value)
    if not res:
        return res
    res[0].pop("device")
    return res

def get_group_info(group_value):
    keys = [
        'group_id', 'group_name', 'group_created_at', 'group_updated_at'
    ]

    group_list = []

    for group in group_value:
        group_dict = dict(zip(keys, group))
        group_list.append(group_dict)

    return group_list

def get_relation_info(relation_value):
    empty_list = []
    if not relation_value:
        return empty_list

    keys = [
        "relation_id", "device_id", "group_id", "created_at", "updated_at"
    ]
    
    relation_list = []

    for relation in relation_value:
        relation_dict = dict(zip(keys, relation))
        relation_list.append(relation_dict)
    
    for relation in relation_list:
        relation.pop("relation_id", None)
    
    return relation_list