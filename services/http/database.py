from datetime import datetime
from typing import Optional,List,Any
import pymysql
class DataBase:
    def __init__(self, host: str, user: str, password: str, name: str, port: int = 3306):
        self.host = host
        self.user = user
        self.password = password
        self.name = name
        self.port = port
        self.connection: Optional[pymysql.Connection] = None

    # 连接方法
    def connect_to_database(self) -> None:
        try:
            self.connection = pymysql.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.name,
                port=self.port
            )
        except pymysql.MySQLError as e:
            raise RuntimeError(f"Error connecting to the database: {e}")

    # 执行脚本的方法
    def execute_sql_script(self, sql_script: str, params: Optional[tuple] = None) -> List[Any]:
        if self.connection is None:
            raise RuntimeError("Database connection is not established.")

        try:
            with self.connection.cursor() as cursor:
                cursor.execute(sql_script, params)
                self.connection.commit()
                return cursor.fetchall()
        except pymysql.MySQLError as e:
            raise RuntimeError(f"SQL error: {e}")

    # 关闭连接的方法
    def close_connection(self) -> None:
        if self.connection:
            self.connection.close()


class DataBaseAdmin(DataBase):
    def create_table(self, sql_file_path: str) -> None:
        self.connect_to_database()
        try:
            with open(sql_file_path, 'r', encoding='utf-8') as sql_file:
                sql_script = sql_file.read()  # 读取 SQL 文件内容
                self.execute_sql_script(sql_script)  # 执行 SQL 脚本
            print("Table created successfully.")
        except FileNotFoundError:
            raise RuntimeError(f"SQL file not found: {sql_file_path}")
        except Exception as e:
            raise RuntimeError(f"An error occurred while creating the table: {e}")
        finally:
            self.close_connection()

    def alter_table(self, sql_file_path: str) -> None:
        self.connect_to_database()
        try:
            with open(sql_file_path, 'r', encoding='utf-8') as sql_file:
                sql_script = sql_file.read()  # 读取 SQL 文件内容
                self.execute_sql_script(sql_script)  # 执行 SQL 脚本
            print("Table modified successfully.")
        except FileNotFoundError:
            raise RuntimeError(f"SQL file not found: {sql_file_path}")
        except Exception as e:
            raise RuntimeError(f"An error occurred while modifying the table: {e}")
        finally:
            self.close_connection()


class DataBaseUser(DataBase):
    def __init__(self, host: str, user: str, password: str, name: str, port: int = 3306):
        super().__init__(host,user,password,name,port)

    #查询方法
    def query(self, query_devices: bool = False, query_devicegroups: bool = False,
              query_is_in_specific_group: bool = False, query_device_with_group: bool = False,
              device_id: Optional[str] = None, hardware_model: Optional[str] = None,
              hardware_sn: Optional[str] = None, group_id: Optional[str] = None) -> List[Any]:
        self.connect_to_database()

        try:
            script = None
            params = []

            # 查询设备
            if query_devices:
                if device_id:
                    script = "SELECT * FROM devices WHERE device_id = %s"
                    params.append(device_id)
                elif hardware_model and hardware_sn:
                    script = "SELECT * FROM devices WHERE hardware_model = %s AND hardware_sn = %s"
                    params.extend([hardware_model, hardware_sn])
                elif group_id:
                    script = "SELECT d.* FROM devices d JOIN devicegrouprelations r ON d.device_id = r.device_id WHERE r.group_id = %s"
                    params.append(group_id)
                else:
                    script = "SELECT * FROM devices"

            # 查询设备分组
            elif query_devicegroups:
                if group_id:
                    script = "SELECT * FROM devicegroups WHERE group_id = %s"
                    params.append(group_id)
                else:
                    script = "SELECT * FROM devicegroups"

            # 查询特定设备与分组关系
            elif query_is_in_specific_group:
                if device_id and group_id:
                    script = "SELECT * FROM devicegrouprelations WHERE device_id = %s AND group_id = %s"
                    params.extend([device_id, group_id])
                else:
                    raise ValueError("Both device_id and group_id must be provided.")

            # 查询设备及其所属分组
            elif query_device_with_group:
                if device_id:
                    script = """  
                    SELECT d.*, g.*  
                    FROM devices d  
                    LEFT JOIN devicegrouprelations r ON d.device_id = r.device_id  
                    LEFT JOIN devicegroups g ON r.group_id = g.group_id  
                    WHERE d.device_id = %s  
                    """
                    params.append(device_id)
                elif not device_id:
                    script = """  
                    SELECT d.*, g.*  
                    FROM devices d  
                    LEFT JOIN devicegrouprelations r ON d.device_id = r.device_id  
                    LEFT JOIN devicegroups g ON r.group_id = g.group_id 
                    """
                else:
                    raise ValueError("device_id must be provided to query device with group.")

            #成功返回数据
            return self.execute_sql_script(script, tuple(params))

        finally:
            self.close_connection()

    #初次插入数据的方法，仅限于第一次插入数据库使用，一次性插入所有数据,输入为JSON对象
    def insert(self, information: dict,
               insert_devicegrouprelations: Optional[bool] = False,
               insert_devicegroups: Optional[bool] = False,
               insert_devices: Optional[bool] = False) -> List[Any]:
        self.connect_to_database()

        try:
            script = None
            params = []

            # 插入设备
            if insert_devices:
                script = """  
                INSERT INTO devices (  
                    device_id,   
                    device_name,   
                    device_status,   
                    created_at,   
                    updated_at,   
                    hardware_sn,   
                    hardware_model,   
                    network_type,   
                    ipv4_address,   
                    mac_address,   
                    wifi_mac_address,   
                    lte_imei,   
                    salt,   
                    secret,   
                    driver_version,   
                    driver_updated_at  
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)  
                """
                # 替换为需要添加的值
                params = (
                    information["device_id"],  # device_id
                    information["device_name"],  # device_name
                    information["device_status"],  # device_status
                    datetime.now(),  # created_at
                    datetime.now(),  # updated_at
                    information["hardware_sn"],  # hardware_sn
                    information["hardware_model"],  # hardware_model
                    information["network_type"],  # network_type
                    information["ipv4_address"],  # ipv4_address
                    information["mac_address"],  # mac_address
                    information["wifi_mac_address"],  # wifi_mac_address
                    information["lte_imei"],  # lte_imei
                    information["salt"],  # salt
                    information["secret"],  # secret
                    information["driver_version"],  # driver_version
                    datetime.now()  # driver_updated_at
                )

            # 插入设备分组
            elif insert_devicegroups:
                script = """  
                INSERT INTO devicegroups (  
                    group_id,   
                    group_name,   
                    created_at,   
                    updated_at  
                ) VALUES (%s, %s, %s, %s)  
                """
                params = (
                    information["group_id"],  # group_id
                    information["group_name"],  # group_name
                    datetime.now(),  # created_at
                    datetime.now()  # updated_at
                )

            # 插入设备与分组关系
            elif insert_devicegrouprelations:
                existed_result=self.query(query_is_in_specific_group=True,device_id=information["device_id"],group_id=information["group_id"])
                self.connect_to_database()
                # 应该是查询之后就自己给数据库关了
                # 所以得重新连接了才能执行脚本
                # 我草我是天才。
                # ?
                # 那这个查重没有起到作用啊
                if existed_result is not None or existed_result != ():
                    script = """  
                    INSERT INTO devicegrouprelations (    
                        device_id,   
                        group_id,   
                        created_at,   
                        updated_at  
                    ) VALUES (%s, %s, %s, %s)  
                    """
                    params = (
                        information["device_id"],  # device_id
                        information["group_id"],  # group_id
                        datetime.now(),  # created_at
                        datetime.now()  # updated_at
                    )
                else:
                    raise ValueError("relation has already existed!")

            else:
                raise ValueError("Invalid information given!")

            # 执行插入操作，成功返回一个空列表，失败返回报错信息
            return self.execute_sql_script(script, tuple(params))

        finally:
            self.close_connection()

    #后续需要修改数据时使用的方法，输入为JSON对象
    def update(self, update_information: dict, device_id: str=None, group_id: str=None,
               update_devices: Optional[bool] = False,
               update_devicegroups: Optional[bool] = False,
               update_devicegrouprelations: Optional[bool] = False,
               update_single_attribute: Optional[bool] = True) -> List[Any]:
        self.connect_to_database()

        try:
            script = None
            params = []
            current_time = datetime.now()  # 缓存当前时间以供多个地方使用

            # 判断更新设备表
            if update_devices:
                if update_single_attribute:
                    # 基于 device_id 更新单个属性
                    field_to_update = list(update_information.keys())[0]  # 获取字段名
                    new_value = update_information[field_to_update]  # 新值

                    script = f"""  
                    UPDATE devices SET  
                        {field_to_update} = %s,  
                        updated_at = %s  
                    WHERE device_id = %s  
                    """
                    params = (new_value, current_time, device_id)
                else:
                    # 更新整个设备记录
                    script = """  
                    UPDATE devices SET  
                        device_name = %s,   
                        device_status = %s,   
                        updated_at = %s,   
                        hardware_sn = %s,   
                        hardware_model = %s,   
                        network_type = %s,   
                        ipv4_address = %s,   
                        mac_address = %s,   
                        wifi_mac_address = %s,   
                        lte_imei = %s,   
                        salt = %s,   
                        secret = %s,   
                        driver_version = %s,   
                        driver_updated_at = %s  
                    WHERE device_id = %s  
                    """
                    params = (
                        update_information["device_name"],
                        update_information["device_status"],
                        current_time,
                        update_information["hardware_sn"],
                        update_information["hardware_model"],
                        update_information["network_type"],
                        update_information["ipv4_address"],
                        update_information["mac_address"],
                        update_information["wifi_mac_address"],
                        update_information["lte_imei"],
                        update_information["salt"],
                        update_information["secret"],
                        update_information["driver_version"],
                        current_time,
                        update_information["device_id"]
                    )

                    # 判断更新设备组表
            elif update_devicegroups:
                if update_single_attribute:
                    # 基于 group_id 更新单个属性
                    field_to_update = list(update_information.keys())[0]  # 获取字段名
                    new_value = update_information[field_to_update]  # 新值

                    script = f"""  
                    UPDATE devicegroups SET  
                        {field_to_update} = %s,  
                        updated_at = %s  
                    WHERE group_id = %s  
                    """
                    params = (new_value, current_time, group_id)
                else:
                    # 更新整个设备组记录
                    script = """  
                    UPDATE devicegroups SET  
                        group_name = %s,   
                        updated_at = %s  
                    WHERE group_id = %s  
                    """
                    params = (
                        update_information["group_name"],
                        current_time,
                        update_information["group_id"]
                    )

                    # print(update_information["group_name"])

                    # 判断更新设备与设备组关系表
            elif update_devicegrouprelations:
                if update_single_attribute:
                    # 基于 device_id 和 group_id 更新单个属性
                    field_to_update = list(update_information.keys())[0]  # 获取字段名
                    new_value = update_information[field_to_update]  # 新值

                    script = f"""  
                    UPDATE devicegrouprelations SET  
                        {field_to_update} = %s,  
                        updated_at = %s  
                    WHERE device_id = %s AND group_id = %s  
                    """
                    params = (new_value, current_time, device_id, group_id)
                else:
                    # 更新整个关系记录
                    script = """  
                    UPDATE devicegrouprelations SET  
                        device_id = %s,   
                        group_id = %s,   
                        updated_at = %s  
                    WHERE device_id = %s AND group_id = %s  
                    """
                    params = (
                        device_id,
                        group_id,
                        current_time,
                        device_id,
                        group_id
                    )

            else:
                raise ValueError("Invalid information given!")

                # 执行更新操作
            return self.execute_sql_script(script, tuple(params))

        finally:
            self.close_connection()

    #删除一个对象的所有字段的方法，想要重新恢复请使用insert()方法重新插入
    def delete(self, device_id: str = None, group_id: str = None,
               delete_device: Optional[bool] = False,
               delete_devicegroups: Optional[bool] = False,
               delete_devicegrouprelations: Optional[bool] = False) -> List[Any]:
        self.connect_to_database()

        try:
            script = None
            params = []

            # 基于设备编号删除设备
            if delete_device and device_id:
                script = """  
                DELETE FROM devices   
                WHERE device_id = %s  
                """
                params = (device_id,)

                # 基于设备编号删除全部所属分组
            elif delete_devicegroups and device_id:
                script = """  
                DELETE FROM devicegroups   
                WHERE group_id IN (  
                    SELECT group_id FROM devicegrouprelations   
                    WHERE device_id = %s  
                )  
                """
                params = (device_id,)

                # 基于分组编号删除分组
            elif delete_devicegroups and group_id:
                script = """  
                DELETE FROM devicegroups   
                WHERE group_id = %s  
                """
                params = (group_id,)

                # 基于分组编号删除全部对应设备
            elif delete_device and group_id:
                script = """  
                DELETE FROM devices   
                WHERE device_id IN (  
                    SELECT device_id FROM devicegrouprelations   
                    WHERE group_id = %s  
                )  
                """
                params = (group_id,)

                # 删除设备与设备组的关系
            elif delete_devicegrouprelations and device_id and group_id:
                script = """  
                DELETE FROM devicegrouprelations   
                WHERE device_id = %s AND group_id = %s  
                """
                params = (device_id, group_id)

            else:
                raise ValueError("Invalid information given for deletion!")

                # 执行删除操作
            return self.execute_sql_script(script, tuple(params))

        finally:
            self.close_connection()
