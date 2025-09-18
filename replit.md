# Sistema de Registro de Comités Políticos

## Overview

This is a Flask-based web application for managing political committee member registrations across Mexican states and municipalities. The system allows users to register members of different types of political committees (CDE - State Directorial Committee, CM - Municipal Committee, CS - Sectional Committee), manage their information, upload photos, and generate statistics and reports. The application includes role-based access control, advanced search capabilities, and data export functionality.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Backend Architecture
- **Framework**: Flask web framework with modular structure
- **Database**: MySQL with mysql-connector-python for database operations
- **Authentication**: Session-based authentication with werkzeug password hashing
- **Form Handling**: Flask-WTF for form validation and CSRF protection
- **File Upload**: Secure file handling for profile photos with filename sanitization

### Frontend Architecture
- **Templates**: Jinja2 templating with template inheritance using base.html
- **CSS Framework**: Bootstrap 5 for responsive design
- **JavaScript**: Modular JavaScript architecture with separate files for form validation, main application logic, and utility functions
- **Icons**: Font Awesome for consistent iconography

### Data Models
- **User Management**: Role-based system with estado_asignado (assigned state) for access control
- **Committee Records**: Flexible schema supporting different committee types (CDE, CM, CS) with conditional fields
- **File Storage**: Local file system storage for uploaded photos with UUID-based naming

### Security Features
- **Input Sanitization**: SQL injection prevention and XSS protection
- **File Upload Security**: Extension validation and secure filename handling
- **Session Management**: Secure session configuration with HttpOnly and Secure flags
- **Password Security**: Werkzeug password hashing for user authentication

### Data Processing
- **Export Functionality**: CSV export capabilities for data analysis
- **Statistics Generation**: Real-time statistics with progress tracking
- **Search and Filtering**: Advanced search functionality with multiple criteria

## External Dependencies

- **Database**: MySQL database for persistent data storage
- **Environment Variables**: python-dotenv for configuration management (.env file)
- **Frontend Libraries**: 
  - Bootstrap 5 CDN for CSS framework
  - Font Awesome CDN for icons
  - Chart.js CDN for statistics visualization
- **Python Packages**:
  - Flask for web framework
  - mysql-connector-python for database connectivity
  - python-dotenv for environment management
  - gunicorn for production deployment
- **Static Assets**: Local file system for uploaded photos and static files