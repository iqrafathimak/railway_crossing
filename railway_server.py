#!/usr/bin/env python3
"""
Railway Crossing Server - Fixed Version
"""

# CRITICAL: eventlet MUST be imported and patched FIRST
import eventlet
eventlet.monkey_patch()

# Now import other modules
import os
import json
import time
import threading
from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit

# Create Flask app
app = Flask(__name__, 
            static_folder='../web',
            template_folder='../web')
app.config['SECRET_KEY'] = 'railway_secret_key'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# System state
class RailwaySystem:
    def __init__(self):
        self.state = {
            'system_state': 'IDLE',
            'barrier': 'UP',
            'countdown': 9,
            'alarm': 'SILENT',
            'traffic_lights': {'green': True, 'yellow': False, 'red': False},
            'inputs': {
                'sensor_approach': 0,
                'sensor_exit': 0,
                'emergency_btn': 0,
                'maintenance_mode': 0
            }
        }
    
    def get_state_json(self):
        return {
            'system_state': self.state['system_state'],
            'barrier': self.state['barrier'],
            'countdown': self.state['countdown'],
            'alarm': self.state['alarm'],
            'traffic_lights': self.state['traffic_lights'],
            'inputs': self.state['inputs']
        }
    
    def update_input(self, input_name, value):
        if input_name in self.state['inputs']:
            self.state['inputs'][input_name] = value
            return True
        return False

# Create instance
railway = RailwaySystem()

# ========== WEB ROUTES ==========

@app.route('/')
def index():
    return "Railway Crossing Server is running! Use /api/state"

@app.route('/api/state')
def get_state():
    return jsonify(railway.get_state_json())

@app.route('/api/test')
def test():
    return jsonify({"status": "working", "message": "Server is running!"})

@app.route('/api/control', methods=['POST'])
def control_system():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'status': 'error', 'message': 'No JSON data'}), 400
            
        command = data.get('command')
        value = data.get('value', 1)
        
        print(f"API Control: {command} = {value}")
        
        if command == 'reset':
            railway.state = {
                'system_state': 'IDLE',
                'barrier': 'UP',
                'countdown': 9,
                'alarm': 'SILENT',
                'traffic_lights': {'green': True, 'yellow': False, 'red': False},
                'inputs': {key: 0 for key in railway.state['inputs']}
            }
            socketio.emit('state_update', railway.get_state_json())
            return jsonify({'status': 'success', 'state': railway.get_state_json()})
        
        elif command in ['sensor_approach', 'sensor_exit', 'emergency_btn', 'maintenance_mode']:
            success = railway.update_input(command, value)
            if success:
                # Simulate state change
                if command == 'sensor_approach' and value == 1:
                    railway.state['system_state'] = 'WARNING'
                    railway.state['traffic_lights'] = {'green': False, 'yellow': True, 'red': False}
                    railway.state['alarm'] = 'SLOW_BEEP'
                elif command == 'emergency_btn' and value == 1:
                    railway.state['system_state'] = 'EMERGENCY'
                    railway.state['barrier'] = 'UP'
                    railway.state['traffic_lights'] = {'green': True, 'yellow': False, 'red': False}
                    railway.state['alarm'] = 'CONTINUOUS'
                elif command == 'maintenance_mode':
                    railway.state['system_state'] = 'MAINTENANCE' if value == 1 else 'IDLE'
                    railway.state['traffic_lights'] = {'green': False, 'yellow': False, 'red': False} if value == 1 else {'green': True, 'yellow': False, 'red': False}
                
                socketio.emit('state_update', railway.get_state_json())
                return jsonify({'status': 'success', 'state': railway.get_state_json()})
        
        return jsonify({'status': 'error', 'message': 'Invalid command'}), 400
        
    except Exception as e:
        print(f"Error in control_system: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

# ========== WEB SOCKET EVENTS ==========

@socketio.on('connect')
def handle_connect():
    print(f"Client connected")
    emit('connected', {'message': 'Connected to Railway Server'})
    emit('state_update', railway.get_state_json())

@socketio.on('disconnect')
def handle_disconnect():
    print(f"Client disconnected")

@socketio.on('control')
def handle_control(data):
    try:
        command = data.get('command')
        value = data.get('value', 1)
        
        print(f"WebSocket control: {command} = {value}")
        
        if command == 'reset':
            railway.state = {
                'system_state': 'IDLE',
                'barrier': 'UP',
                'countdown': 9,
                'alarm': 'SILENT',
                'traffic_lights': {'green': True, 'yellow': False, 'red': False},
                'inputs': {key: 0 for key in railway.state['inputs']}
            }
            emit('state_update', railway.get_state_json(), broadcast=True)
        
        elif command in ['sensor_approach', 'sensor_exit', 'emergency_btn', 'maintenance_mode']:
            success = railway.update_input(command, value)
            if success:
                # Simulate state change
                if command == 'sensor_approach' and value == 1:
                    railway.state['system_state'] = 'WARNING'
                    railway.state['traffic_lights'] = {'green': False, 'yellow': True, 'red': False}
                    railway.state['alarm'] = 'SLOW_BEEP'
                elif command == 'emergency_btn' and value == 1:
                    railway.state['system_state'] = 'EMERGENCY'
                    railway.state['barrier'] = 'UP'
                    railway.state['traffic_lights'] = {'green': True, 'yellow': False, 'red': False}
                    railway.state['alarm'] = 'CONTINUOUS'
                
                emit('state_update', railway.get_state_json(), broadcast=True)
                
    except Exception as e:
        print(f"Error in handle_control: {e}")

# ========== BACKGROUND TASKS ==========

def start_countdown_simulator():
    """Simulate countdown in background"""
    def simulator():
        while True:
            if railway.state['system_state'] == 'WARNING':
                time.sleep(3)  # Wait in warning state
                railway.state['system_state'] = 'COUNTDOWN'
                railway.state['traffic_lights'] = {'green': False, 'yellow': False, 'red': True}
                railway.state['alarm'] = 'FAST_BEEP'
                socketio.emit('state_update', railway.get_state_json())
                
                # Countdown from 9 to 0
                for i in range(9, -1, -1):
                    railway.state['countdown'] = i
                    socketio.emit('state_update', railway.get_state_json())
                    time.sleep(1)
                
                # After countdown, barrier down
                railway.state['system_state'] = 'BARRIER_DOWN'
                railway.state['barrier'] = 'DOWN'
                railway.state['alarm'] = 'CONTINUOUS'
                socketio.emit('state_update', railway.get_state_json())
                time.sleep(2)
                
                # Train passing
                railway.state['system_state'] = 'TRAIN_PASSING'
                railway.state['alarm'] = 'SILENT'
                socketio.emit('state_update', railway.get_state_json())
                
            time.sleep(0.5)
    
    thread = threading.Thread(target=simulator, daemon=True)
    thread.start()

# ========== MAIN ==========

if __name__ == '__main__':
    print("🚂 Railway Crossing Control Server (FIXED)")
    print("=" * 50)
    print("Server starting on http://localhost:5000")
    print("Test endpoints:")
    print("  • http://localhost:5000/api/test")
    print("  • http://localhost:5000/api/state")
    print("=" * 50)
    
    # Start background tasks
    start_countdown_simulator()
    
    # Run server
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, use_reloader=False)