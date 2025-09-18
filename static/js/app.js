// Configuración global
const App = {
    config: {
        apiUrl: '/api',
        timeout: 10000,
        maxFileSize: 5 * 1024 * 1024, // 5MB
    },
    
    // Utilidades generales
    utils: {
        // Formatear números
        formatNumber: (num) => {
            return new Intl.NumberFormat('es-MX').format(num);
        },
        
        // Validar email
        validateEmail: (email) => {
            const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            return re.test(email);
        },
        
        // Validar teléfono mexicano
        validatePhone: (phone) => {
            const re = /^[0-9]{10}$/;
            return re.test(phone);
        },
        
        // Limpiar texto para nombres de archivo
        sanitizeFileName: (text) => {
            return text.replace(/[^a-zA-Z0-9_\-]/g, '_').toUpperCase();
        },
        
        // Mostrar loading en botón
        showButtonLoading: (button) => {
            button.disabled = true;
            button.classList.add('loading');
            button.dataset.originalText = button.innerHTML;
        },
        
        // Ocultar loading en botón
        hideButtonLoading: (button) => {
            button.disabled = false;
            button.classList.remove('loading');
            if (button.dataset.originalText) {
                button.innerHTML = button.dataset.originalText;
            }
        },
        
        // Debounce function
        debounce: (func, wait) => {
            let timeout;
            return function executedFunction(...args) {
                const later = () => {
                    clearTimeout(timeout);
                    func(...args);
                };
                clearTimeout(timeout);
                timeout = setTimeout(later, wait);
            };
        }
    },
    
    // Notificaciones
    notifications: {
        show: (message, type = 'info', duration = 5000) => {
            const alertDiv = document.createElement('div');
            alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
            alertDiv.style.cssText = 'top: 20px; right: 20px; z-index: 9999; max-width: 400px;';
            
            alertDiv.innerHTML = `
                ${message}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            `;
            
            document.body.appendChild(alertDiv);
            
            // Auto-remove after duration
            setTimeout(() => {
                if (alertDiv.parentNode) {
                    alertDiv.remove();
                }
            }, duration);
        },
        
        success: (message) => App.notifications.show(message, 'success'),
        error: (message) => App.notifications.show(message, 'danger'),
        warning: (message) => App.notifications.show(message, 'warning'),
        info: (message) => App.notifications.show(message, 'info')
    },
    
    // Validación de formularios
    validation: {
        init: () => {
            // Validación en tiempo real para todos los formularios
            document.querySelectorAll('form').forEach(form => {
                form.addEventListener('submit', function(event) {
                    if (!form.checkValidity()) {
                        event.preventDefault();
                        event.stopPropagation();
                        App.notifications.error('Por favor complete todos los campos requeridos correctamente.');
                    }
                    form.classList.add('was-validated');
                });
                
                // Validación en tiempo real para campos específicos
                const phoneInputs = form.querySelectorAll('input[type="tel"], input[name="telefono"]');
                phoneInputs.forEach(input => {
                    input.addEventListener('input', App.validation.validatePhoneInput);
                });
                
                const emailInputs = form.querySelectorAll('input[type="email"]');
                emailInputs.forEach(input => {
                    input.addEventListener('blur', App.validation.validateEmailInput);
                });
            });
        },
        
        validatePhoneInput: (event) => {
            const input = event.target;
            let value = input.value.replace(/[^0-9]/g, '');
            
            if (value.length > 10) {
                value = value.substring(0, 10);
            }
            
            input.value = value;
            
            if (value.length === 10) {
                input.setCustomValidity('');
                input.classList.remove('is-invalid');
                input.classList.add('is-valid');
            } else if (value.length > 0) {
                input.setCustomValidity('El teléfono debe tener exactamente 10 dígitos');
                input.classList.remove('is-valid');
                input.classList.add('is-invalid');
            } else {
                input.setCustomValidity('');
                input.classList.remove('is-valid', 'is-invalid');
            }
        },
        
        validateEmailInput: (event) => {
            const input = event.target;
            const value = input.value.trim();
            
            if (value && !App.utils.validateEmail(value)) {
                input.setCustomValidity('Por favor ingrese un email válido');
                input.classList.remove('is-valid');
                input.classList.add('is-invalid');
            } else if (value) {
                input.setCustomValidity('');
                input.classList.remove('is-invalid');
                input.classList.add('is-valid');
            } else {
                input.setCustomValidity('');
                input.classList.remove('is-valid', 'is-invalid');
            }
        }
    },
    
    // Manejo de archivos
    fileHandler: {
        init: () => {
            const fileInputs = document.querySelectorAll('input[type="file"]');
            fileInputs.forEach(input => {
                input.addEventListener('change', App.fileHandler.validateFile);
            });
        },
        
        validateFile: (event) => {
            const input = event.target;
            const file = input.files[0];
            
            if (!file) return;
            
            // Validar tamaño
            if (file.size > App.config.maxFileSize) {
                App.notifications.error('El archivo es demasiado grande. Máximo 5MB.');
                input.value = '';
                return;
            }
            
            // Validar tipo
            const allowedTypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif'];
            if (!allowedTypes.includes(file.type)) {
                App.notifications.error('Tipo de archivo no permitido. Solo se permiten imágenes.');
                input.value = '';
                return;
            }
            
            // Preview de imagen
            App.fileHandler.showImagePreview(file, input);
        },
        
        showImagePreview: (file, input) => {
            const reader = new FileReader();
            reader.onload = (e) => {
                let preview = input.parentNode.querySelector('.image-preview');
                if (!preview) {
                    preview = document.createElement('div');
                    preview.className = 'image-preview mt-2';
                    input.parentNode.appendChild(preview);
                }
                
                preview.innerHTML = `
                    <img src="${e.target.result}" class="img-thumbnail" style="max-width: 150px; max-height: 150px;">
                    <button type="button" class="btn btn-sm btn-outline-danger ms-2" onclick="this.parentNode.remove(); document.getElementById('${input.id}').value='';">
                        <i class="fas fa-trash"></i>
                    </button>
                `;
            };
            reader.readAsDataURL(file);
        }
    },
    
    // Auto-guardado (para formularios largos)
    autoSave: {
        interval: null,
        formData: {},
        
        init: (formId, intervalMs = 30000) => {
            const form = document.getElementById(formId);
            if (!form) return;
            
            // Cargar datos guardados
            App.autoSave.loadSavedData(form);
            
            // Configurar auto-guardado
            App.autoSave.interval = setInterval(() => {
                App.autoSave.saveFormData(form);
            }, intervalMs);
            
            // Limpiar al enviar el formulario
            form.addEventListener('submit', () => {
                App.autoSave.clearSavedData(form);
            });
        },
        
        saveFormData: (form) => {
            const formData = new FormData(form);
            const data = {};
            
            for (let [key, value] of formData.entries()) {
                if (value && typeof value === 'string') {
                    data[key] = value;
                }
            }
            
            localStorage.setItem(`autoSave_${form.id}`, JSON.stringify(data));
        },
        
        loadSavedData: (form) => {
            const savedData = localStorage.getItem(`autoSave_${form.id}`);
            if (savedData) {
                try {
                    const data = JSON.parse(savedData);
                    Object.keys(data).forEach(key => {
                        const input = form.querySelector(`[name="${key}"]`);
                        if (input && input.type !== 'file') {
                            input.value = data[key];
                        }
                    });
                    App.notifications.info('Se han restaurado datos guardados automáticamente.');
                } catch (e) {
                    console.error('Error loading saved data:', e);
                }
            }
        },
        
        clearSavedData: (form) => {
            localStorage.removeItem(`autoSave_${form.id}`);
            if (App.autoSave.interval) {
                clearInterval(App.autoSave.interval);
            }
        }
    },
    
    // Búsqueda y filtrado
    search: {
        init: () => {
            const searchInputs = document.querySelectorAll('[data-search-target]');
            searchInputs.forEach(input => {
                input.addEventListener('input', App.utils.debounce((e) => {
                    App.search.filterTable(e.target);
                }, 300));
            });
        },
        
        filterTable: (input) => {
            const targetTable = document.querySelector(input.dataset.searchTarget);
            if (!targetTable) return;
            
            const searchTerm = input.value.toLowerCase();
            const rows = targetTable.querySelectorAll('tbody tr');
            
            rows.forEach(row => {
                const text = row.textContent.toLowerCase();
                row.style.display = text.includes(searchTerm) ? '' : 'none';
            });
        }
    },
    
    // Confirmaciones elegantes
    confirmDialog: {
        show: (message, onConfirm, onCancel = null) => {
            const modal = document.createElement('div');
            modal.className = 'modal fade';
            modal.innerHTML = `
                <div class="modal-dialog modal-dialog-centered">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">Confirmación</h5>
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
                onConfirm();
                bootstrapModal.hide();
            });
            
            modal.addEventListener('hidden.bs.modal', () => {
                modal.remove();
                if (onCancel) onCancel();
            });
            
            bootstrapModal.show();
        }
    }
};

// Inicialización cuando el DOM está listo
document.addEventListener('DOMContentLoaded', function() {
    // Inicializar módulos
    App.validation.init();
    App.fileHandler.init();
    App.search.init();
    
    // Auto-guardado para formulario principal
    if (document.getElementById('registroForm')) {
        App.autoSave.init('registroForm');
    }
    
    // Tooltips de Bootstrap
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Smooth scrolling para enlaces internos
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
    
    // Mejorar confirmaciones de eliminación
    document.querySelectorAll('a[onclick*="confirm"]').forEach(link => {
        const originalOnclick = link.getAttribute('onclick');
        link.removeAttribute('onclick');
        
        link.addEventListener('click', function(e) {
            e.preventDefault();
            
            App.confirmDialog.show(
                '¿Está seguro de que desea eliminar este registro? Esta acción no se puede deshacer.',
                () => {
                    window.location.href = this.href;
                }
            );
        });
    });
    
    console.log('🚀 Sistema de Registro - Aplicación inicializada correctamente');
});

// Exportar App para uso global
window.App = App;
