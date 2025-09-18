/**
 * Advanced Form Validation Module
 * Provides real-time validation, custom rules, and enhanced UX
 */

class FormValidationModule {
    constructor() {
        this.validators = new Map();
        this.rules = new Map();
        this.messages = new Map();
        this.debounceTimers = new Map();
        
        this.setupDefaultRules();
        this.setupDefaultMessages();
    }
    
    init() {
        this.initializeValidation();
        this.setupEventListeners();
        console.log('📋 Form validation module initialized');
    }
    
    setupDefaultRules() {
        // Basic validation rules
        this.rules.set('required', (value) => value && value.trim().length > 0);
        this.rules.set('email', (value) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value));
        this.rules.set('phone', (value) => /^[0-9]{10}$/.test(value));
        this.rules.set('alphanumeric', (value) => /^[a-zA-Z0-9\s]+$/.test(value));
        this.rules.set('alphabetic', (value) => /^[A-Za-zÁÉÍÓÚÑáéíóúñ\s]+$/.test(value));
        this.rules.set('numeric', (value) => /^[0-9]+$/.test(value));
        this.rules.set('clave_elector', (value) => /^[A-Z0-9]{18}$/.test(value));
        this.rules.set('postal_code', (value) => /^[0-9]{5}$/.test(value));
        
        // Length validators
        this.rules.set('min_length', (value, min) => value.length >= parseInt(min));
        this.rules.set('max_length', (value, max) => value.length <= parseInt(max));
        this.rules.set('exact_length', (value, length) => value.length === parseInt(length));
        
        // Comparison validators
        this.rules.set('min', (value, min) => parseFloat(value) >= parseFloat(min));
        this.rules.set('max', (value, max) => parseFloat(value) <= parseFloat(max));
        this.rules.set('matches', (value, fieldName) => {
            const otherField = document.querySelector(`[name="${fieldName}"]`);
            return otherField ? value === otherField.value : false;
        });
        
        // Custom political system rules
        this.rules.set('cargo_valido', (value, tipoComite) => {
            const cargosPorComite = window.cargosPorComite || {};
            return !tipoComite || !cargosPorComite[tipoComite] || 
                   cargosPorComite[tipoComite].includes(value) || value === 'OTROS';
        });
        
        this.rules.set('seccion_valida', (value) => {
            if (!value) return true; // Optional field
            const num = parseInt(value);
            return num >= 1 && num <= 9999;
        });
    }
    
    setupDefaultMessages() {
        this.messages.set('required', 'Este campo es obligatorio');
        this.messages.set('email', 'Ingrese un email válido');
        this.messages.set('phone', 'El teléfono debe tener exactamente 10 dígitos');
        this.messages.set('alphanumeric', 'Solo se permiten letras, números y espacios');
        this.messages.set('alphabetic', 'Solo se permiten letras y espacios');
        this.messages.set('numeric', 'Solo se permiten números');
        this.messages.set('clave_elector', 'La clave de elector debe tener 18 caracteres');
        this.messages.set('postal_code', 'El código postal debe tener 5 dígitos');
        this.messages.set('min_length', 'Mínimo {0} caracteres');
        this.messages.set('max_length', 'Máximo {0} caracteres');
        this.messages.set('exact_length', 'Debe tener exactamente {0} caracteres');
        this.messages.set('min', 'El valor mínimo es {0}');
        this.messages.set('max', 'El valor máximo es {0}');
        this.messages.set('matches', 'Los campos no coinciden');
        this.messages.set('cargo_valido', 'Cargo no válido para el tipo de comité seleccionado');
        this.messages.set('seccion_valida', 'Número de sección inválido (1-9999)');
    }
    
    initializeValidation() {
        document.querySelectorAll('form[data-validate="true"], form.validate').forEach(form => {
            this.initializeForm(form);
        });
        
        // Auto-initialize forms with validation attributes
        document.querySelectorAll('form').forEach(form => {
            if (form.querySelector('[data-rules], [required]')) {
                this.initializeForm(form);
            }
        });
    }
    
    initializeForm(form) {
        if (form.dataset.validationInitialized) return;
        
        form.dataset.validationInitialized = 'true';
        this.validators.set(form, new FormValidator(form, this));
        
        // Add real-time validation
        form.addEventListener('input', (event) => {
            this.handleInput(event);
        });
        
        form.addEventListener('blur', (event) => {
            this.handleBlur(event);
        }, true);
        
        form.addEventListener('submit', (event) => {
            this.handleSubmit(event);
        });
        
        // Initialize field states
        form.querySelectorAll('input, select, textarea').forEach(field => {
            this.initializeField(field);
        });
    }
    
    initializeField(field) {
        // Add data attributes for validation
        if (field.required && !field.dataset.rules) {
            field.dataset.rules = 'required';
        }
        
        // Add specific rules based on input type
        if (field.type === 'email' && !field.dataset.rules?.includes('email')) {
            field.dataset.rules = (field.dataset.rules || '') + '|email';
        }
        
        if (field.type === 'tel' || field.name === 'telefono') {
            field.dataset.rules = (field.dataset.rules || '') + '|phone';
        }
        
        // Add input formatters
        if (field.name === 'clave') {
            this.addClaveElectorFormatter(field);
        }
        
        if (field.type === 'tel' || field.name === 'telefono') {
            this.addPhoneFormatter(field);
        }
        
        if (field.name === 'codigo_postal') {
            this.addPostalCodeFormatter(field);
        }
    }
    
    setupEventListeners() {
        // Dynamic rule updates based on form state
        document.addEventListener('change', (event) => {
            if (event.target.name === 'tipo_comite') {
                this.updateCargoValidation(event.target);
            }
        });
        
        // Password strength indicator
        document.addEventListener('input', (event) => {
            if (event.target.type === 'password') {
                this.updatePasswordStrength(event.target);
            }
        });
    }
    
    handleInput(event) {
        const field = event.target;
        const fieldName = field.name || field.id;
        
        // Debounce validation for performance
        if (this.debounceTimers.has(fieldName)) {
            clearTimeout(this.debounceTimers.get(fieldName));
        }
        
        this.debounceTimers.set(fieldName, setTimeout(() => {
            this.validateField(field, true);
        }, 300));
    }
    
    handleBlur(event) {
        const field = event.target;
        if (field.matches('input, select, textarea')) {
            this.validateField(field, false);
        }
    }
    
    handleSubmit(event) {
        const form = event.target;
        const validator = this.validators.get(form);
        
        if (validator && !validator.validateForm()) {
            event.preventDefault();
            event.stopPropagation();
            
            // Focus first invalid field
            const firstInvalid = form.querySelector('.is-invalid');
            if (firstInvalid) {
                firstInvalid.focus();
                firstInvalid.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }
            
            // Show notification
            if (window.PoliticalSystem) {
                window.PoliticalSystem.showNotification(
                    'Por favor corrija los errores en el formulario',
                    'error'
                );
            }
        }
        
        form.classList.add('was-validated');
    }
    
    validateField(field, isRealTime = false) {
        const validator = this.validators.get(field.form);
        if (validator) {
            return validator.validateField(field, isRealTime);
        }
        return true;
    }
    
    addClaveElectorFormatter(field) {
        field.addEventListener('input', (event) => {
            let value = event.target.value.toUpperCase().replace(/[^A-Z0-9]/g, '');
            if (value.length > 18) {
                value = value.substring(0, 18);
            }
            event.target.value = value;
        });
        
        field.addEventListener('paste', (event) => {
            setTimeout(() => {
                event.target.dispatchEvent(new Event('input'));
            }, 0);
        });
    }
    
    addPhoneFormatter(field) {
        field.addEventListener('input', (event) => {
            let value = event.target.value.replace(/[^0-9]/g, '');
            if (value.length > 10) {
                value = value.substring(0, 10);
            }
            event.target.value = value;
        });
    }
    
    addPostalCodeFormatter(field) {
        field.addEventListener('input', (event) => {
            let value = event.target.value.replace(/[^0-9]/g, '');
            if (value.length > 5) {
                value = value.substring(0, 5);
            }
            event.target.value = value;
        });
    }
    
    updateCargoValidation(tipoComiteField) {
        const form = tipoComiteField.form;
        const cargoField = form.querySelector('[name="cargo"]');
        
        if (cargoField) {
            const tipoComite = tipoComiteField.value;
            cargoField.dataset.rules = cargoField.dataset.rules || '';
            
            // Update cargo validation rule
            if (!cargoField.dataset.rules.includes('cargo_valido')) {
                cargoField.dataset.rules += '|cargo_valido:' + tipoComite;
            } else {
                cargoField.dataset.rules = cargoField.dataset.rules.replace(
                    /cargo_valido:[^|]*/,
                    'cargo_valido:' + tipoComite
                );
            }
            
            // Revalidate cargo field
            this.validateField(cargoField);
        }
    }
    
    updatePasswordStrength(passwordField) {
        const password = passwordField.value;
        const strengthContainer = passwordField.parentNode.querySelector('.password-strength');
        
        if (!strengthContainer) {
            const container = document.createElement('div');
            container.className = 'password-strength mt-1';
            passwordField.parentNode.appendChild(container);
        }
        
        const strength = this.calculatePasswordStrength(password);
        const strengthElement = passwordField.parentNode.querySelector('.password-strength');
        
        strengthElement.innerHTML = `
            <div class="progress" style="height: 4px;">
                <div class="progress-bar bg-${strength.color}" 
                     style="width: ${strength.percentage}%"></div>
            </div>
            <small class="text-${strength.color}">${strength.text}</small>
        `;
    }
    
    calculatePasswordStrength(password) {
        if (!password) return { percentage: 0, color: 'secondary', text: '' };
        
        let score = 0;
        
        // Length
        if (password.length >= 8) score += 25;
        if (password.length >= 12) score += 25;
        
        // Character variety
        if (/[a-z]/.test(password)) score += 10;
        if (/[A-Z]/.test(password)) score += 10;
        if (/[0-9]/.test(password)) score += 10;
        if (/[^a-zA-Z0-9]/.test(password)) score += 20;
        
        let color, text;
        if (score < 30) {
            color = 'danger';
            text = 'Débil';
        } else if (score < 60) {
            color = 'warning';
            text = 'Regular';
        } else if (score < 90) {
            color = 'info';
            text = 'Buena';
        } else {
            color = 'success';
            text = 'Excelente';
        }
        
        return { percentage: score, color, text };
    }
    
    // Public API
    addRule(name, validator, message) {
        this.rules.set(name, validator);
        if (message) {
            this.messages.set(name, message);
        }
    }
    
    validateForm(form) {
        const validator = this.validators.get(form);
        return validator ? validator.validateForm() : false;
    }
    
    resetValidation(form) {
        form.classList.remove('was-validated');
        form.querySelectorAll('.is-invalid, .is-valid').forEach(field => {
            field.classList.remove('is-invalid', 'is-valid');
        });
        form.querySelectorAll('.invalid-feedback, .valid-feedback').forEach(feedback => {
            feedback.remove();
        });
    }
}

class FormValidator {
    constructor(form, module) {
        this.form = form;
        this.module = module;
        this.errors = new Map();
    }
    
    validateForm() {
        let isValid = true;
        this.errors.clear();
        
        this.form.querySelectorAll('input, select, textarea').forEach(field => {
            if (!this.validateField(field, false)) {
                isValid = false;
            }
        });
        
        return isValid;
    }
    
    validateField(field, isRealTime = false) {
        const rules = field.dataset.rules;
        if (!rules) return true;
        
        const value = field.value;
        const ruleList = rules.split('|').filter(rule => rule.trim());
        
        let isValid = true;
        let errorMessage = '';
        
        for (const rule of ruleList) {
            const [ruleName, ...params] = rule.split(':');
            const validator = this.module.rules.get(ruleName.trim());
            
            if (validator) {
                try {
                    const result = validator(value, ...params);
                    if (!result) {
                        isValid = false;
                        errorMessage = this.getErrorMessage(ruleName, params);
                        break;
                    }
                } catch (error) {
                    console.error(`Validation error for rule ${ruleName}:`, error);
                    isValid = false;
                    errorMessage = 'Error de validación';
                    break;
                }
            }
        }
        
        // Skip validation display for empty optional fields during real-time
        if (isRealTime && !value && !field.required) {
            this.clearFieldValidation(field);
            return true;
        }
        
        this.updateFieldValidation(field, isValid, errorMessage);
        return isValid;
    }
    
    getErrorMessage(ruleName, params) {
        let message = this.module.messages.get(ruleName) || 'Campo inválido';
        
        // Replace parameter placeholders
        params.forEach((param, index) => {
            message = message.replace(`{${index}}`, param);
        });
        
        return message;
    }
    
    updateFieldValidation(field, isValid, errorMessage) {
        // Remove existing validation classes and feedback
        field.classList.remove('is-valid', 'is-invalid');
        this.clearFieldValidation(field);
        
        if (isValid) {
            field.classList.add('is-valid');
            this.showValidFeedback(field);
        } else {
            field.classList.add('is-invalid');
            this.showInvalidFeedback(field, errorMessage);
            this.errors.set(field.name || field.id, errorMessage);
        }
    }
    
    clearFieldValidation(field) {
        const container = field.parentNode;
        container.querySelectorAll('.invalid-feedback, .valid-feedback').forEach(feedback => {
            feedback.remove();
        });
    }
    
    showValidFeedback(field) {
        const feedback = document.createElement('div');
        feedback.className = 'valid-feedback';
        feedback.textContent = '✓ Válido';
        field.parentNode.appendChild(feedback);
    }
    
    showInvalidFeedback(field, message) {
        const feedback = document.createElement('div');
        feedback.className = 'invalid-feedback';
        feedback.textContent = message;
        field.parentNode.appendChild(feedback);
    }
}

// Auto-register module when script loads
if (typeof window !== 'undefined' && window.PoliticalSystem) {
    window.PoliticalSystem.registerModule('validation', new FormValidationModule());
}

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = FormValidationModule;
}
