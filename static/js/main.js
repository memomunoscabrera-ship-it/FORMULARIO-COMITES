/**
 * Main JavaScript file for the Political Committee Registration System
 * Handles initialization and coordination of all modules
 */

// Global application namespace
window.PoliticalSystem = {
    version: '2.0.0',
    debug: true,
    
    // Configuration
    config: {
        apiEndpoint: '/api',
        uploadMaxSize: 5 * 1024 * 1024, // 5MB
        sessionTimeout: 3600000, // 1 hour
        autoSaveInterval: 30000, // 30 seconds
        searchDelay: 500, // Search debounce delay
        animationDuration: 300,
        dateFormat: 'DD/MM/YYYY',
        timeFormat: 'HH:mm:ss'
    },
    
    // State management
    state: {
        currentUser: null,
        activeForm: null,
        searchFilters: {},
        selectedRecords: [],
        isDirty: false
    },
    
    // Module registry
    modules: new Map(),
    
    // Initialize the application
    init() {
        console.log(`🚀 Political System v${this.version} initializing...`);
        
        // Set up global error handling
        this.setupErrorHandling();
        
        // Initialize core modules
        this.initializeModules();
        
        // Set up event listeners
        this.setupEventListeners();
        
        // Initialize UI components
        this.initializeUI();
        
        // Start background tasks
        this.startBackgroundTasks();
        
        console.log('✅ Political System initialized successfully');
    },
    
    // Register a module
    registerModule(name, module) {
        this.modules.set(name, module);
        if (this.debug) {
            console.log(`📦 Module registered: ${name}`);
        }
    },
    
    // Get a registered module
    getModule(name) {
        return this.modules.get(name);
    },
    
    // Setup global error handling
    setupErrorHandling() {
        window.addEventListener('error', (event) => {
            console.error('Global error:', event.error);
            this.showNotification('Ha ocurrido un error inesperado', 'error');
        });
        
        window.addEventListener('unhandledrejection', (event) => {
            console.error('Unhandled promise rejection:', event.reason);
            this.showNotification('Error de conexión detectado', 'warning');
        });
    },
    
    // Initialize core modules
    initializeModules() {
        // Form validation module
        this.registerModule('validation', new FormValidationModule());
        
        // File upload module  
        this.registerModule('upload', new FileUploadModule());
        
        // Search module
        this.registerModule('search', new SearchModule());
        
        // Notification module
        this.registerModule('notifications', new NotificationModule());
        
        // Security module
        this.registerModule('security', new SecurityModule());
        
        // Initialize all modules
        this.modules.forEach((module, name) => {
            if (typeof module.init === 'function') {
                module.init();
                if (this.debug) {
                    console.log(`✅ Module initialized: ${name}`);
                }
            }
        });
    },
    
    // Setup global event listeners
    setupEventListeners() {
        // Handle page visibility changes
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                this.onPageHidden();
            } else {
                this.onPageVisible();
            }
        });
        
        // Handle beforeunload for unsaved changes
        window.addEventListener('beforeunload', (event) => {
            if (this.state.isDirty) {
                event.preventDefault();
                event.returnValue = '¿Está seguro de salir? Hay cambios sin guardar.';
                return event.returnValue;
            }
        });
        
        // Handle keyboard shortcuts
        document.addEventListener('keydown', (event) => {
            this.handleKeyboardShortcuts(event);
        });
        
        // Handle form changes to track dirty state
        document.addEventListener('input', (event) => {
            if (event.target.form) {
                this.markFormDirty();
            }
        });
    },
    
    // Initialize UI components
    initializeUI() {
        // Initialize tooltips
        this.initializeTooltips();
        
        // Initialize modals
        this.initializeModals();
        
        // Initialize dropdowns
        this.initializeDropdowns();
        
        // Initialize progress indicators
        this.initializeProgress();
        
        // Apply theme preferences
        this.applyTheme();
    },
    
    // Initialize Bootstrap tooltips
    initializeTooltips() {
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl, {
                delay: { show: 500, hide: 100 }
            });
        });
    },
    
    // Initialize Bootstrap modals
    initializeModals() {
        document.querySelectorAll('.modal').forEach(modal => {
            modal.addEventListener('show.bs.modal', (event) => {
                this.onModalShow(event);
            });
            
            modal.addEventListener('hidden.bs.modal', (event) => {
                this.onModalHidden(event);
            });
        });
    },
    
    // Initialize Bootstrap dropdowns
    initializeDropdowns() {
        const dropdownElementList = [].slice.call(document.querySelectorAll('.dropdown-toggle'));
        dropdownElementList.map(function (dropdownToggleEl) {
            return new bootstrap.Dropdown(dropdownToggleEl);
        });
    },
    
    // Initialize progress indicators
    initializeProgress() {
        document.querySelectorAll('.progress-bar').forEach(bar => {
            const targetWidth = bar.dataset.width || bar.style.width;
            if (targetWidth) {
                bar.style.width = '0%';
                setTimeout(() => {
                    bar.style.width = targetWidth;
                }, 100);
            }
        });
    },
    
    // Apply theme preferences
    applyTheme() {
        const savedTheme = localStorage.getItem('theme') || 'light';
        document.documentElement.setAttribute('data-theme', savedTheme);
    },
    
    // Start background tasks
    startBackgroundTasks() {
        // Auto-save for forms
        setInterval(() => {
            this.autoSaveForms();
        }, this.config.autoSaveInterval);
        
        // Session heartbeat
        setInterval(() => {
            this.sendSessionHeartbeat();
        }, 300000); // 5 minutes
        
        // Clean up temporary data
        setInterval(() => {
            this.cleanupTempData();
        }, 600000); // 10 minutes
    },
    
    // Handle keyboard shortcuts
    handleKeyboardShortcuts(event) {
        // Ctrl+S: Save form
        if (event.ctrlKey && event.key === 's') {
            event.preventDefault();
            this.saveCurrentForm();
        }
        
        // Ctrl+F: Focus search
        if (event.ctrlKey && event.key === 'f' && !event.target.matches('input, textarea')) {
            event.preventDefault();
            const searchInput = document.querySelector('#globalSearch, .search-input');
            if (searchInput) {
                searchInput.focus();
            }
        }
        
        // Escape: Close modals or clear focus
        if (event.key === 'Escape') {
            const activeModal = document.querySelector('.modal.show');
            if (activeModal) {
                bootstrap.Modal.getInstance(activeModal).hide();
            } else if (document.activeElement) {
                document.activeElement.blur();
            }
        }
    },
    
    // Event handlers
    onPageHidden() {
        if (this.debug) {
            console.log('📱 Page hidden - pausing non-essential tasks');
        }
        // Auto-save before page becomes hidden
        this.autoSaveForms();
    },
    
    onPageVisible() {
        if (this.debug) {
            console.log('📱 Page visible - resuming tasks');
        }
        // Check for updates or refresh data if needed
        this.refreshDataIfNeeded();
    },
    
    onModalShow(event) {
        const modal = event.target;
        // Add fade-in animation to modal content
        const modalDialog = modal.querySelector('.modal-dialog');
        if (modalDialog) {
            modalDialog.style.transform = 'scale(0.8)';
            modalDialog.style.opacity = '0';
            
            setTimeout(() => {
                modalDialog.style.transition = 'all 0.3s ease-out';
                modalDialog.style.transform = 'scale(1)';
                modalDialog.style.opacity = '1';
            }, 10);
        }
    },
    
    onModalHidden(event) {
        const modal = event.target;
        // Reset any form validation states
        const form = modal.querySelector('form');
        if (form) {
            form.classList.remove('was-validated');
        }
    },
    
    // Utility methods
    markFormDirty() {
        this.state.isDirty = true;
        this.updateSaveIndicator();
    },
    
    markFormClean() {
        this.state.isDirty = false;
        this.updateSaveIndicator();
    },
    
    updateSaveIndicator() {
        const indicator = document.querySelector('.save-indicator');
        if (indicator) {
            indicator.textContent = this.state.isDirty ? 'Cambios sin guardar' : 'Guardado';
            indicator.className = `save-indicator ${this.state.isDirty ? 'text-warning' : 'text-success'}`;
        }
    },
    
    autoSaveForms() {
        const activeForm = document.querySelector('form.auto-save');
        if (activeForm && this.state.isDirty) {
            this.saveFormData(activeForm);
        }
    },
    
    saveFormData(form) {
        try {
            const formData = new FormData(form);
            const data = Object.fromEntries(formData.entries());
            
            // Save to localStorage as backup
            localStorage.setItem(`autoSave_${form.id}`, JSON.stringify({
                data: data,
                timestamp: Date.now()
            }));
            
            if (this.debug) {
                console.log('💾 Form data auto-saved');
            }
        } catch (error) {
            console.error('Failed to auto-save form data:', error);
        }
    },
    
    saveCurrentForm() {
        const activeForm = document.querySelector('form:focus-within, form.active');
        if (activeForm) {
            const submitButton = activeForm.querySelector('button[type="submit"]');
            if (submitButton) {
                submitButton.click();
            }
        }
    },
    
    sendSessionHeartbeat() {
        fetch('/api/heartbeat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                timestamp: Date.now()
            })
        }).catch(error => {
            if (this.debug) {
                console.warn('Session heartbeat failed:', error);
            }
        });
    },
    
    cleanupTempData() {
        try {
            // Clean up old auto-save data (older than 24 hours)
            const cutoff = Date.now() - (24 * 60 * 60 * 1000);
            
            for (let i = localStorage.length - 1; i >= 0; i--) {
                const key = localStorage.key(i);
                if (key && key.startsWith('autoSave_')) {
                    try {
                        const data = JSON.parse(localStorage.getItem(key));
                        if (data.timestamp < cutoff) {
                            localStorage.removeItem(key);
                        }
                    } catch (e) {
                        localStorage.removeItem(key);
                    }
                }
            }
        } catch (error) {
            console.error('Failed to cleanup temp data:', error);
        }
    },
    
    refreshDataIfNeeded() {
        // Check if we need to refresh any data (implementation depends on specific needs)
        const lastRefresh = localStorage.getItem('lastDataRefresh');
        const now = Date.now();
        
        if (!lastRefresh || (now - parseInt(lastRefresh)) > 300000) { // 5 minutes
            // Refresh critical data if needed
            localStorage.setItem('lastDataRefresh', now.toString());
        }
    },
    
    // Public API methods
    showNotification(message, type = 'info', duration = 5000) {
        const notificationModule = this.getModule('notifications');
        if (notificationModule) {
            notificationModule.show(message, type, duration);
        } else {
            // Fallback to simple alert
            alert(message);
        }
    },
    
    showConfirmDialog(message, onConfirm, onCancel = null) {
        return new Promise((resolve) => {
            const modal = document.createElement('div');
            modal.className = 'modal fade';
            modal.innerHTML = `
                <div class="modal-dialog modal-dialog-centered">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">Confirmación</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            <p>${message}</p>
                        </div>
                        <div class="modal-footer">
                            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancelar</button>
                            <button type="button" class="btn btn-primary confirm-btn">Confirmar</button>
                        </div>
                    </div>
                </div>
            `;
            
            document.body.appendChild(modal);
            const bootstrapModal = new bootstrap.Modal(modal);
            
            modal.querySelector('.confirm-btn').addEventListener('click', () => {
                resolve(true);
                if (onConfirm) onConfirm();
                bootstrapModal.hide();
            });
            
            modal.addEventListener('hidden.bs.modal', () => {
                resolve(false);
                if (onCancel) onCancel();
                modal.remove();
            });
            
            bootstrapModal.show();
        });
    },
    
    toggleTheme() {
        const currentTheme = document.documentElement.getAttribute('data-theme') || 'light';
        const newTheme = currentTheme === 'light' ? 'dark' : 'light';
        
        document.documentElement.setAttribute('data-theme', newTheme);
        localStorage.setItem('theme', newTheme);
        
        this.showNotification(`Tema cambiado a ${newTheme === 'light' ? 'claro' : 'oscuro'}`, 'info', 2000);
    },
    
    // Debugging helpers
    getDebugInfo() {
        return {
            version: this.version,
            modules: Array.from(this.modules.keys()),
            state: this.state,
            config: this.config,
            performance: {
                memory: performance.memory ? performance.memory.usedJSHeapSize : 'N/A',
                timing: performance.timing
            }
        };
    }
};

// Auto-initialize when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    PoliticalSystem.init();
});

// Make it available globally for debugging
window.PS = PoliticalSystem;
