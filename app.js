class RailwayController {
    constructor() {
        this.serverUrl = 'http://localhost:5000';
        this.state = null;
        this.updateCount = 0;
        this.isConnected = false;
        this.autoSimInterval = null;
        this.isLogPaused = false;
        
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.startPolling();
        this.addLog('Web interface initialized');
    }

    setupEventListeners() {
        // Train controls
        document.getElementById('btn-train-approach').addEventListener('click', () => {
            this.sendCommand('sensor_approach');
            this.addLog('Train approaching signal sent');
        });
        
        document.getElementById('btn-train-exit').addEventListener('click', () => {
            this.sendCommand('sensor_exit');
            this.addLog('Train exit signal sent');
        });
        
        // Emergency controls
        document.getElementById('btn-emergency').addEventListener('click', () => {
            this.sendCommand('emergency_btn', 1);
            this.addLog('EMERGENCY STOP activated');
        });
        
        document.getElementById('btn-reset').addEventListener('click', () => {
            this.sendCommand('reset');
            this.addLog('System reset requested');
        });
        
        // Maintenance controls
        document.getElementById('toggle-maintenance').addEventListener('change', (e) => {
            const value = e.target.checked ? 1 : 0;
            this.sendCommand('maintenance_mode', value);
            this.addLog(`Maintenance mode ${value ? 'enabled' : 'disabled'}`);
        });
        
        // Barrier manual controls
        document.getElementById('btn-barrier-up').addEventListener('click', () => {
            this.sendCommand('barrier_up');
            this.addLog('Manual: Barrier raised');
        });
        
        document.getElementById('btn-barrier-down').addEventListener('click', () => {
            this.sendCommand('barrier_down');
            this.addLog('Manual: Barrier lowered');
        });
        
        // NEW: Countdown button
        document.getElementById('btn-countdown').addEventListener('click', () => {
            this.sendCommand('start_countdown');
            this.addLog('Countdown sequence started');
        });
        
        // Simulation controls
        document.getElementById('btn-auto-sim').addEventListener('click', () => {
            this.startAutoSimulation();
        });
        
        document.getElementById('btn-stop-sim').addEventListener('click', () => {
            this.stopAutoSimulation();
        });
        
        // Log controls
        document.getElementById('btn-clear-log').addEventListener('click', () => {
            this.clearLog();
        });
        
        document.getElementById('btn-pause-log').addEventListener('click', (e) => {
            this.toggleLogPause(e.target);
        });
    }

    async sendCommand(command, value = 1) {
        try {
            const response = await fetch(`${this.serverUrl}/api/control`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({command, value})
            });
            
            const data = await response.json();
            if (data.status === 'success') {
                this.state = data.state;
                this.updateUI();
                this.addLog(`Command "${command}" executed successfully`);
            } else {
                this.addLog(`Error: ${data.message}`);
            }
        } catch (error) {
            this.addLog(`Connection error: ${error.message}`);
            this.updateConnectionStatus(false);
        }
    }

    async startAutoSimulation() {
        try {
            const response = await fetch(`${this.serverUrl}/api/simulate/full_sequence`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'}
            });
            
            const data = await response.json();
            if (data.status === 'success') {
                this.addLog('Full simulation sequence started');
                // Update button state
                document.getElementById('btn-auto-sim').disabled = true;
                document.getElementById('btn-stop-sim').disabled = false;
                
                // Auto disable after 20 seconds
                setTimeout(() => {
                    document.getElementById('btn-auto-sim').disabled = false;
                    document.getElementById('btn-stop-sim').disabled = true;
                }, 20000);
            }
        } catch (error) {
            this.addLog(`Simulation error: ${error.message}`);
        }
    }

    stopAutoSimulation() {
        this.sendCommand('reset');
        document.getElementById('btn-auto-sim').disabled = false;
        document.getElementById('btn-stop-sim').disabled = true;
        this.addLog('Auto simulation stopped');
    }

    async fetchState() {
        try {
            const response = await fetch(`${this.serverUrl}/api/state`);
            this.state = await response.json();
            this.updateCount++;
            this.updateUI();
            this.updateConnectionStatus(true);
            this.updateLastUpdate();
        } catch (error) {
            this.updateConnectionStatus(false);
        }
    }

    startPolling() {
        // Fetch state every 200ms for smoother animation
        setInterval(() => this.fetchState(), 200);
        this.fetchState(); // Initial fetch
    }

    updateUI() {
        if (!this.state) return;
        
        // Update system state
        const stateElement = document.getElementById('system-state');
        stateElement.textContent = this.state.system_state;
        stateElement.className = `state-${this.state.system_state.toLowerCase()}`;
        
        // Update traffic lights
        const lights = this.state.traffic_lights;
        document.getElementById('light-green').classList.toggle('active', lights.green);
        document.getElementById('light-yellow').classList.toggle('active', lights.yellow);
        document.getElementById('light-red').classList.toggle('active', lights.red);
        
        // Update barrier
        const barrierElement = document.getElementById('barrier-visual');
        const barrierText = document.getElementById('barrier-text');
        const isDown = this.state.barrier === 'DOWN';
        barrierElement.classList.toggle('down', isDown);
        barrierText.textContent = this.state.barrier;
        barrierText.className = isDown ? 'barrier-down' : 'barrier-up';
        
        // Update countdown with animation
        const countdownElement = document.getElementById('countdown-display');
        const currentCountdown = parseInt(countdownElement.textContent);
        const newCountdown = this.state.countdown;
        
        if (currentCountdown !== newCountdown) {
            // Add animation for countdown change
            countdownElement.style.transform = 'scale(1.2)';
            countdownElement.style.color = '#e74c3c';
            setTimeout(() => {
                countdownElement.style.transform = 'scale(1)';
                countdownElement.style.color = '#3498db';
            }, 300);
            
            // Update the number
            countdownElement.textContent = newCountdown;
            
            // Add log entry for countdown changes during COUNTDOWN state
            if (this.state.system_state === 'COUNTDOWN' && newCountdown < 9 && newCountdown > 0) {
                this.addLog(`Countdown: ${newCountdown}`);
            }
        }
        
        // Update alarm
        const alarmElement = document.getElementById('alarm-display');
        alarmElement.innerHTML = this.getAlarmIcon() + ' ' + this.state.alarm;
        alarmElement.classList.toggle('alarm-active', this.state.alarm !== 'SILENT');
        
        // Blink alarm when active
        if (this.state.alarm !== 'SILENT') {
            alarmElement.style.animation = 'blink 1s infinite';
        } else {
            alarmElement.style.animation = 'none';
        }
        
        // Update sensor status
        document.getElementById('sensor-approach').textContent = 
            this.state.inputs.sensor_approach ? 'ON' : 'OFF';
        document.getElementById('sensor-approach').className = 
            this.state.inputs.sensor_approach ? 'sensor-on' : 'sensor-off';
            
        document.getElementById('sensor-exit').textContent = 
            this.state.inputs.sensor_exit ? 'ON' : 'OFF';
        document.getElementById('sensor-exit').className = 
            this.state.inputs.sensor_exit ? 'sensor-on' : 'sensor-off';
        
        // Update emergency status
        document.getElementById('emergency-status').textContent = 
            this.state.inputs.emergency_btn ? 'ACTIVE' : 'INACTIVE';
        document.getElementById('emergency-status').className = 
            this.state.inputs.emergency_btn ? 'control-on' : 'control-off';
        
        // Update maintenance status
        document.getElementById('maintenance-status').textContent = 
            this.state.inputs.maintenance_mode ? 'ENABLED' : 'DISABLED';
        document.getElementById('maintenance-status').className = 
            this.state.inputs.maintenance_mode ? 'control-on' : 'control-off';
        
        // Update toggle switch
        const maintenanceToggle = document.getElementById('toggle-maintenance');
        maintenanceToggle.checked = this.state.inputs.maintenance_mode === 1;
        document.getElementById('maintenance-label').textContent = 
            this.state.inputs.maintenance_mode ? 'ON' : 'OFF';
        
        // Update visual simulation
        this.updateVisualSimulation();
        
        // Update connection info
        document.getElementById('update-count').textContent = this.updateCount;
        
        // Update last update time
        if (this.state.last_update) {
            const time = new Date(this.state.last_update).toLocaleTimeString();
            document.getElementById('last-update').textContent = time;
        }
    }

    updateVisualSimulation() {
        // Train movement
        const train = document.getElementById('train-visual');
        if (train) {
            train.style.left = `${this.state.train_position}%`;
            
            // Show/hide train based on position
            if (this.state.train_position < -10 || this.state.train_position > 110) {
                train.style.opacity = '0';
            } else {
                train.style.opacity = '1';
            }
        }
        
        // Car movement
        const car = document.getElementById('car-visual');
        if (car) {
            car.style.left = `${this.state.car_position}%`;
            
            // Stop car when barrier is down or train is passing
            if (this.state.barrier === 'DOWN' || 
                this.state.system_state === 'TRAIN_PASSING' ||
                this.state.system_state === 'COUNTDOWN' ||
                this.state.system_state === 'EMERGENCY') {
                car.style.animationPlayState = 'paused';
            } else {
                car.style.animationPlayState = 'running';
            }
        }
        
        // Barriers animation
        const barrierLeft = document.getElementById('barrier-left');
        const barrierRight = document.getElementById('barrier-right');
        if (barrierLeft && barrierRight) {
            if (this.state.barrier === 'DOWN') {
                barrierLeft.style.transform = 'rotate(45deg)';
                barrierRight.style.transform = 'rotate(-45deg)';
            } else {
                barrierLeft.style.transform = 'rotate(0deg)';
                barrierRight.style.transform = 'rotate(0deg)';
            }
        }
    }

    getAlarmIcon() {
        switch(this.state.alarm) {
            case 'SILENT': return '<i class="fas fa-volume-mute"></i>';
            case 'SLOW_BEEP': return '<i class="fas fa-volume-down"></i>';
            case 'FAST_BEEP': return '<i class="fas fa-volume-up"></i>';
            case 'CONTINUOUS': return '<i class="fas fa-exclamation-triangle"></i>';
            default: return '<i class="fas fa-volume-mute"></i>';
        }
    }

    updateConnectionStatus(connected) {
        const indicator = document.getElementById('status-indicator');
        const text = document.getElementById('status-text');
        
        if (connected) {
            indicator.className = 'status-indicator status-online';
            indicator.style.animation = 'pulse 2s infinite';
            text.textContent = 'Connected to server';
            text.style.color = '#2ecc71';
            this.isConnected = true;
        } else {
            indicator.className = 'status-indicator status-offline';
            indicator.style.animation = 'none';
            text.textContent = 'Disconnected from server';
            text.style.color = '#e74c3c';
            this.isConnected = false;
        }
    }

    updateLastUpdate() {
        const now = new Date();
        const timeString = now.toLocaleTimeString();
        document.getElementById('last-update').textContent = timeString;
    }

    addLog(message) {
        if (this.isLogPaused) return;
        
        const logContainer = document.getElementById('log-container');
        const now = new Date();
        const timeString = now.toLocaleTimeString();
        
        const logEntry = document.createElement('div');
        logEntry.className = 'log-entry';
        logEntry.innerHTML = `<span class="log-time">[${timeString}]</span> ${message}`;
        
        logContainer.appendChild(logEntry);
        logContainer.scrollTop = logContainer.scrollHeight;
        
        while (logContainer.children.length > 100) {
            logContainer.removeChild(logContainer.firstChild);
        }
    }

    clearLog() {
        const logContainer = document.getElementById('log-container');
        logContainer.innerHTML = '<div class="log-entry">Log cleared</div>';
        this.addLog('Log cleared by user');
    }

    toggleLogPause(button) {
        this.isLogPaused = !this.isLogPaused;
        if (this.isLogPaused) {
            button.innerHTML = '<i class="fas fa-play"></i> Resume';
            button.classList.add('btn-resume');
            this.addLog('Log paused');
        } else {
            button.innerHTML = '<i class="fas fa-pause"></i> Pause';
            button.classList.remove('btn-resume');
            this.addLog('Log resumed');
        }
    }
}

// Initialize when page loads
let railwayController;
window.addEventListener('DOMContentLoaded', () => {
    railwayController = new RailwayController();
});