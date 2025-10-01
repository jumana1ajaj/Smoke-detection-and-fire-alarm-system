import socket
import json
import random
import time
import threading


class HomeGateway:
    def __init__(self, cloud_host='localhost', cloud_port=8888):
        self.cloud_host = cloud_host
        self.cloud_port = cloud_port
        self.sensors = {
            'FIRE_1201768_R1': {'type': 'fire', 'room': 'Room1', 'value': 0},
            'SMOKE_1201768_R1': {'type': 'smoke', 'room': 'Room1', 'value': 0},
            'CO2_1201768_R1': {'type': 'co2', 'room': 'Room1', 'value': 0},
            'FIRE_1201768_R2': {'type': 'fire', 'room': 'Room2', 'value': 0},
            'SMOKE_1201768_R2': {'type': 'smoke', 'room': 'Room2', 'value': 0},
            'CO2_1201768_R2': {'type': 'co2', 'room': 'Room2', 'value': 0}
        }
        self.connected = self.setup_connection()

    def setup_connection(self):
        self.cloud_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.cloud_socket.connect((self.cloud_host, self.cloud_port))
            print("Connected to cloud server")
            return True
        except Exception as e:
            print(f"Failed to connect to cloud server: {e}")
            return False

    def simulate_normal_data(self):
        for sensor_id, sensor_info in self.sensors.items():
            if sensor_info['type'] == 'smoke':
                base_value = random.randint(5, 30)
            elif sensor_info['type'] == 'fire':
                base_value = random.randint(20, 45)
            else:
                base_value = random.randint(300, 600)
            variation = random.randint(-5, 5)
            sensor_info['value'] = max(0, base_value + variation)

    def trigger_emergency(self):
        sensor_id = random.choice(list(self.sensors.keys()))
        sensor = self.sensors[sensor_id]
        if sensor['type'] == 'smoke':
            sensor['value'] = random.randint(60, 100)
            print(f"SMOKE DETECTED in {sensor['room']} by {sensor_id}")
        elif sensor['type'] == 'fire':
            sensor['value'] = random.randint(70, 120)
            print(f"FIRE DETECTED in {sensor['room']} by {sensor_id}")
            print(f"ACTIVATING SPRINKLERS in {sensor['room']}")
        else:
            sensor['value'] = random.randint(1200, 2000)
            print(f"HIGH CO2 in {sensor['room']} by {sensor_id}")
        return sensor_id

    def send_to_cloud(self, sensor_id):
        sensor = self.sensors[sensor_id]
        message = {
            'sensor_id': sensor_id,
            'sensor_type': sensor['type'],
            'value': sensor['value'],
            'room': sensor['room'],
            'timestamp': time.strftime("%Y-%m-%d %H:%M:%S")
        }
        try:
            self.cloud_socket.send(json.dumps(message).encode('utf-8'))
            print(f"Sent: {sensor_id} = {sensor['value']} {sensor['type']}")
        except Exception as e:
            print(f"Failed to send data: {e}")
            self.connected = False
            if self.setup_connection():
                self.cloud_socket.send(json.dumps(message).encode('utf-8'))

    def run(self):
        print("Starting gateway simulation...")
        print(f"ID: 1201768")
        print(f"Monitoring {len(self.sensors)} sensors")
        print("=" * 50)
        emergency_count = 0
        cycle = 0
        try:
            while True:
                cycle += 1
                print(f"\nCycle {cycle} - Normal operation")
                self.simulate_normal_data()
                for sensor_id in self.sensors:
                    self.send_to_cloud(sensor_id)
                if random.random() < 0.2 and emergency_count < 3:
                    print("\nEMERGENCY SITUATION DETECTED!")
                    emergency_sensor = self.trigger_emergency()
                    self.send_to_cloud(emergency_sensor)
                    emergency_count += 1
                    print(f"Emergency count: {emergency_count}/3")
                time.sleep(5)
        except KeyboardInterrupt:
            print("\nShutting down gateway...")
        finally:
            if self.connected:
                self.cloud_socket.close()


if __name__ == "__main__":
    gateway = HomeGateway()
    gateway.run()
