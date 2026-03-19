class BehaviorTracker {
    constructor() {
        this.keystrokes = 0;
        this.clicks = 0;
        this.mouseDistance = 0;
        this.lastMousePos = null;
        this.startTime = Date.now();
        this.deviceFingerprint = this._generateFingerprint();
        
        // Check if device changed from local storage
        const prevDevice = localStorage.getItem('deviceFingerprint');
        this.deviceChangeFlag = (prevDevice && prevDevice !== this.deviceFingerprint) ? 1 : 0;
        localStorage.setItem('deviceFingerprint', this.deviceFingerprint);

        this._attachListeners();
    }

    _generateFingerprint() {
        // Simple mock fingerprint based on user agent and screen
        return btoa(navigator.userAgent + screen.width + screen.height).substring(0, 16);
    }

    _attachListeners() {
        document.addEventListener('keydown', () => this.keystrokes++);
        document.addEventListener('click', () => this.clicks++);
        document.addEventListener('mousemove', (e) => {
            if (this.lastMousePos) {
                const dx = e.clientX - this.lastMousePos.x;
                const dy = e.clientY - this.lastMousePos.y;
                this.mouseDistance += Math.sqrt(dx * dx + dy * dy);
            }
            this.lastMousePos = { x: e.clientX, y: e.clientY };
        });
    }

    getMetrics() {
        const sessionLength = (Date.now() - this.startTime) / 1000; // in seconds
        
        // Prevent division by zero
        const safeSession = sessionLength > 0 ? sessionLength : 1;
        
        return {
            typing_speed: this.keystrokes / safeSession,
            mouse_velocity: this.mouseDistance / safeSession,
            click_frequency: this.clicks / safeSession,
            session_length: sessionLength,
            device_change_flag: this.deviceChangeFlag
        };
    }
}

// Initialize globally
window.behaviorTracker = new BehaviorTracker();
