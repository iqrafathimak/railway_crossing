from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import time
import threading
from datetime import datetime
import json

app = Flask(__name__)
CORS(app)

# System state with proper time tracking
state = {
    'system_state': 'IDLE',
    'barrier': 'UP',
    'countdown': 9,
    'countdown_active': False,
    'countdown_start_time': None,
    'alarm': 'SILENT',
    'traffic_lights': {'green': True, 'yellow': False, 'red': False},
    'inputs': {
        'sensor_approach': 0,
        'sensor_exit': 0,
        'emergency_btn': 0,
        'maintenance_mode': 0
    },
    'train_position': -100,
    'car_position': 20,
    'last_update': datetime.now().isoformat()
}

# Lock for thread safety
import threading
state_lock = threading.Lock()

# Background thread for real-time operations
def background_updater():
    """Updates countdown and system state in real-time"""
    while True:
        try:
            with state_lock:
                now = datetime.now()
                state['last_update'] = now.isoformat()
                
                # Only update countdown if it's active
                if state['countdown_active'] and state['countdown'] > 0:
                    # Check if 1 second has passed since countdown start
                    if state['countdown_start_time']:
                        elapsed = (now - datetime.fromisoformat(state['countdown_start_time'])).total_seconds()
                        new_countdown = max(0, 9 - int(elapsed))
                        
                        if new_countdown != state['countdown']:
                            state['countdown'] = new_countdown
                            
                            # Update alarm based on countdown
                            if state['countdown'] <= 3:
                                state['alarm'] = 'FAST_BEEP'
                            elif state['countdown'] <= 6:
                                state['alarm'] = 'SLOW_BEEP'
                            
                            # When countdown reaches 0, lower barrier
                            if state['countdown'] == 0 and state['system_state'] == 'COUNTDOWN':
                                state['system_state'] = 'BARRIER_DOWN'
                                state['barrier'] = 'DOWN'
                                state['traffic_lights'] = {'green': False, 'yellow': False, 'red': True}
                                state['countdown_active'] = False
                                state['alarm'] = 'CONTINUOUS'
                    
                # Auto transition from BARRIER_DOWN to TRAIN_PASSING after 2 seconds
                if state['system_state'] == 'BARRIER_DOWN':
                    if 'barrier_down_time' not in state:
                        state['barrier_down_time'] = now.isoformat()
                    else:
                        elapsed = (now - datetime.fromisoformat(state['barrier_down_time'])).total_seconds()
                        if elapsed >= 2:  # Wait 2 seconds for barrier to lower
                            state['system_state'] = 'TRAIN_PASSING'
                            state['alarm'] = 'SILENT'
                
                # Update train position when train is passing
                if state['system_state'] == 'TRAIN_PASSING':
                    if state['train_position'] < 100:
                        state['train_position'] += 10  # Move train forward
                    else:
                        # Train has passed, wait for exit sensor
                        pass
                        
                # Update car position when safe
                if state['barrier'] == 'UP' and state['system_state'] not in ['EMERGENCY', 'COUNTDOWN', 'BARRIER_DOWN', 'TRAIN_PASSING']:
                    if state['car_position'] < 100:
                        state['car_position'] += 5
                    else:
                        state['car_position'] = -20  # Loop car
                
        except Exception as e:
            print(f"Background updater error: {e}")
        
        time.sleep(0.1)  # Update 10 times per second

# Start background thread
bg_thread = threading.Thread(target=background_updater, daemon=True)
bg_thread.start()

# Serve web files
@app.route('/')
def serve_index():
    return send_from_directory('../web', 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('../web', path)

# API endpoints
@app.route('/api/state')
def get_state():
    with state_lock:
        return jsonify(state)

@app.route('/api/test')
def test():
    return jsonify({"status": "working", "message": "Server running!"})

@app.route('/api/control', methods=['POST'])
def control():
    try:
        data = request.json
        command = data.get('command')
        value = data.get('value', 1)
        
        print(f"Command received: {command}, value: {value}")
        
        with state_lock:
            if command == 'sensor_approach':
                state['system_state'] = 'WARNING'
                state['traffic_lights'] = {'green': False, 'yellow': True, 'red': False}
                state['alarm'] = 'SLOW_BEEP'
                state['inputs']['sensor_approach'] = 1
                state['train_position'] = 0
                
            elif command == 'sensor_exit':
                if state['system_state'] == 'TRAIN_PASSING':
                    state['system_state'] = 'BARRIER_UP'
                    state['barrier'] = 'UP'
                    state['traffic_lights'] = {'green': False, 'yellow': True, 'red': False}
                    state['alarm'] = 'SLOW_BEEP'
                state['inputs']['sensor_exit'] = 1
                
            elif command == 'start_countdown':
                state['system_state'] = 'COUNTDOWN'
                state['traffic_lights'] = {'green': False, 'yellow': False, 'red': True}
                state['alarm'] = 'SLOW_BEEP'
                state['countdown'] = 9
                state['countdown_active'] = True
                state['countdown_start_time'] = datetime.now().isoformat()
                
            elif command == 'emergency_btn':
                state['system_state'] = 'EMERGENCY'
                state['barrier'] = 'UP'
                state['traffic_lights'] = {'green': False, 'yellow': False, 'red': True}
                state['alarm'] = 'CONTINUOUS'
                state['inputs']['emergency_btn'] = value
                state['countdown_active'] = False
                
            elif command == 'maintenance_mode':
                state['system_state'] = 'MAINTENANCE' if value == 1 else 'IDLE'
                state['traffic_lights'] = {'green': False, 'yellow': False, 'red': False} if value == 1 else {'green': True, 'yellow': False, 'red': False}
                state['inputs']['maintenance_mode'] = value
                state['countdown_active'] = False
                
            elif command == 'barrier_up':
                state['barrier'] = 'UP'
                state['system_state'] = 'BARRIER_UP'
                
            elif command == 'barrier_down':
                state['barrier'] = 'DOWN'
                state['system_state'] = 'BARRIER_DOWN'
                
            elif command == 'reset':
                state.update({
                    'system_state': 'IDLE',
                    'barrier': 'UP',
                    'countdown': 9,
                    'countdown_active': False,
                    'countdown_start_time': None,
                    'alarm': 'SILENT',
                    'traffic_lights': {'green': True, 'yellow': False, 'red': False},
                    'inputs': {key: 0 for key in state['inputs']},
                    'train_position': -100,
                    'car_position': 20,
                    'barrier_down_time': None
                })
            
            return jsonify({"status": "success", "state": state})
            
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400

@app.route('/api/simulate/full_sequence', methods=['POST'])
def full_sequence():
    """Simulate complete railway crossing sequence"""
    def run_sequence():
        time.sleep(1)
        
        # Step 1: Train approaches
        with state_lock:
            state['system_state'] = 'WARNING'
            state['traffic_lights'] = {'green': False, 'yellow': True, 'red': False}
            state['alarm'] = 'SLOW_BEEP'
            state['train_position'] = 0
            state['inputs']['sensor_approach'] = 1
        
        time.sleep(3)
        
        # Step 2: Start countdown
        with state_lock:
            state['system_state'] = 'COUNTDOWN'
            state['traffic_lights'] = {'green': False, 'yellow': False, 'red': True}
            state['alarm'] = 'SLOW_BEEP'
            state['countdown'] = 9
            state['countdown_active'] = True
            state['countdown_start_time'] = datetime.now().isoformat()
        
        # Wait for countdown to finish (9 seconds)
        time.sleep(10)
        
        # Step 3: Barrier down (handled by background thread)
        time.sleep(2)
        
        # Step 4: Train passes
        with state_lock:
            state['system_state'] = 'TRAIN_PASSING'
            state['alarm'] = 'SILENT'
        
        # Animate train passing
        for i in range(10):
            with state_lock:
                state['train_position'] += 10
            time.sleep(0.5)
        
        # Step 5: Train exits, barrier up
        with state_lock:
            state['system_state'] = 'BARRIER_UP'
            state['barrier'] = 'UP'
            state['traffic_lights'] = {'green': False, 'yellow': True, 'red': False}
            state['alarm'] = 'SLOW_BEEP'
            state['inputs']['sensor_exit'] = 1
        
        time.sleep(3)
        
        # Step 6: Back to idle
        with state_lock:
            state.update({
                'system_state': 'IDLE',
                'barrier': 'UP',
                'traffic_lights': {'green': True, 'yellow': False, 'red': False},
                'alarm': 'SILENT',
                'train_position': -100,
                'inputs': {key: 0 for key in state['inputs']}
            })
    
    # Run sequence in background thread
    seq_thread = threading.Thread(target=run_sequence, daemon=True)
    seq_thread.start()
    
    return jsonify({"status": "success", "message": "Full simulation sequence started"})

if __name__ == '__main__':
    print("🚂 Railway Crossing Server - WITH REAL COUNTDOWN")
    print("=" * 50)
    print("Web Interface: http://localhost:5000")
    print("API: http://localhost:5000/api/state")
    print("=" * 50)
    print("New Features:")
    print("✅ Real-time countdown (9 → 0)")
    print("✅ Auto barrier lowering at countdown 0")
    print("✅ Train animation when passing")
    print("✅ Car animation when safe")
    print("✅ Complete simulation sequence")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5000, debug=True)