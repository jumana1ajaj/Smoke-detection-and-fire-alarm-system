import socket
import threading
import json
from datetime import datetime
import csv
import os
import matplotlib.pyplot as plt
import pandas as pd


class CloudServer:
    def __init__(self, host='0.0.0.0', port=8888):
        self.host = host
        self.port = port
        self.sensors_data = {}
        self.alarms = []
        self.csv_file = "sensor_data.csv"
        self.setup_csv()
        self.setup_server()

    def setup_csv(self):
        if not os.path.exists(self.csv_file):
            with open(self.csv_file, 'w', newline='') as file:
                writer = csv.writer(file)
                writer.writerow(['timestamp', 'sensor_id', 'sensor_type', 'value', 'room', 'status'])

    def save_to_csv(self, data, is_alarm=False):
        status = "ALARM" if is_alarm else "NORMAL"
        with open(self.csv_file, 'a', newline='') as file:
            writer = csv.writer(file)
            writer.writerow([
                data['timestamp'],
                data['sensor_id'],
                data['sensor_type'],
                data['value'],
                data['room'],
                status
            ])

    def setup_server(self):
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        print(f"Cloud Server listening on {self.host}:{self.port}")

    def handle_client(self, client_socket, address):
        print(f"Connected to gateway: {address}")
        try:
            while True:
                try:
                    data = client_socket.recv(1024).decode('utf-8')
                    if not data:
                        print(f"No data from {address}, closing connection")
                        break
                    print(f"Received data from {address}: {data}")
                    message = json.loads(data)
                    self.process_message(message)
                except json.JSONDecodeError:
                    print(f"Invalid JSON from {address}")
                except ConnectionResetError:
                    print(f"Connection reset by {address}")
                    break
                except Exception as e:
                    print(f"Error processing data from {address}: {e}")
                    break
        except Exception as e:
            print(f"Connection error with {address}: {e}")
        finally:
            try:
                client_socket.close()
            except:
                pass
            print(f"Disconnected from {address}")

    def process_message(self, message):
        try:
            sensor_id = message.get('sensor_id')
            sensor_type = message.get('sensor_type')
            value = message.get('value')
            room = message.get('room')
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if not all([sensor_id, sensor_type, value, room]):
                print("Invalid message format")
                return

            if sensor_id not in self.sensors_data:
                self.sensors_data[sensor_id] = []

            sensor_data = {
                'value': value,
                'timestamp': timestamp,
                'type': sensor_type,
                'room': room,
                'sensor_id': sensor_id
            }

            self.sensors_data[sensor_id].append(sensor_data)
            self.save_to_csv(sensor_data)

            alarm = self.check_for_alarms(sensor_type, value, sensor_id, room, timestamp)
            if alarm:
                self.alarms.append(alarm)
                self.notify_fire_department(alarm)
                self.activate_siren(alarm)
                print(f"ALARM: {alarm['message']}")
                self.save_to_csv(alarm, is_alarm=True)

            self.display_dashboard()

            if len(self.sensors_data[sensor_id]) % 5 == 0:
                self.generate_plots()
        except Exception as e:
            print(f"Error processing message: {e}")

    def check_for_alarms(self, sensor_type, value, sensor_id, room, timestamp):
        thresholds = {'smoke': 50, 'fire': 60, 'co2': 1000}
        if sensor_type == 'smoke' and value > thresholds['smoke']:
            return {
                'type': 'smoke', 'sensor_id': sensor_id, 'value': value,
                'room': room, 'timestamp': timestamp,
                'message': f'SMOKE DETECTED in {room}'
            }
        elif sensor_type == 'fire' and value > thresholds['fire']:
            return {
                'type': 'fire', 'sensor_id': sensor_id, 'value': value,
                'room': room, 'timestamp': timestamp,
                'message': f'FIRE DETECTED in {room}'
            }
        elif sensor_type == 'co2' and value > thresholds['co2']:
            return {
                'type': 'co2', 'sensor_id': sensor_id, 'value': value,
                'room': room, 'timestamp': timestamp,
                'message': f'HIGH CO2 in {room}'
            }
        return None

    def notify_fire_department(self, alarm):
        print(f"Notifying Fire Department: {alarm['message']}")

    def activate_siren(self, alarm):
        print("Siren activated")

    def generate_plots(self):
        try:
            df = pd.read_csv(self.csv_file)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            if not os.path.exists('plots'):
                os.makedirs('plots')
            plt.figure(figsize=(12, 8))
            for sensor_type in ['smoke', 'fire', 'co2']:
                sensor_data = df[df['sensor_type'] == sensor_type]
                if not sensor_data.empty:
                    plt.plot(sensor_data['timestamp'], sensor_data['value'],
                             label=f'{sensor_type.upper()}', marker='o')
            plt.title('Sensor Values Over Time')
            plt.xlabel('Time')
            plt.ylabel('Value')
            plt.legend()
            plt.xticks(rotation=45)
            plt.grid(True)
            plt.tight_layout()
            plt.savefig('plots/sensor_values.png')
            plt.close()

            alarm_data = df[df['status'] == 'ALARM']
            if not alarm_data.empty:
                plt.figure(figsize=(10, 6))
                alarm_counts = alarm_data['sensor_type'].value_counts()
                plt.bar(alarm_counts.index, alarm_counts.values)
                plt.title('Alarm Count by Sensor Type')
                plt.xlabel('Sensor Type')
                plt.ylabel('Number of Alarms')
                plt.savefig('plots/alarm_counts.png')
                plt.close()
            print("Plots updated")
        except Exception as e:
            print(f"Error generating plots: {e}")

    def display_dashboard(self):
        print("\n" + "=" * 60)
        print("CLOUD DASHBOARD - Fire Alarm System Monitoring")
        print("=" * 60)
        for sensor_id, data in self.sensors_data.items():
            if data:
                latest = data[-1]
                status = "ALARM" if latest['value'] > 50 else "OK"
                print(f"{status} {sensor_id}: {latest['value']} {latest['type']} in {latest['room']}")
        print(f"\nRecent Alarms ({len(self.alarms)} total):")
        for alarm in self.alarms[-5:]:
            print(f"   {alarm['timestamp']}: {alarm['message']}")
        print("=" * 60)

    def start(self):
        try:
            while True:
                client_socket, address = self.server_socket.accept()
                client_thread = threading.Thread(
                    target=self.handle_client,
                    args=(client_socket, address)
                )
                client_thread.daemon = True
                client_thread.start()
        except KeyboardInterrupt:
            print("\nShutting down cloud server...")
            self.generate_plots()
        finally:
            self.server_socket.close()


if __name__ == "__main__":
    print("Starting Cloud Server for Fire Alarm System")
    print("ID: 1201768")
    server = CloudServer()
    server.start()
