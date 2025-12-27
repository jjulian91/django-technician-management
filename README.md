# Django Technician Management

A reusable Django app for technician/employee management with support for scheduling, job queues, shift notes, and break tracking.

## Features

- **Technician Management**: Complete technician CRUD operations with employee information
- **Job Queue Management**: Track and manage technician job assignments
- **Shift Notes**: Record and manage technician shift notes
- **Break Tracking**: Automatic break and meal period tracking (CA labor law compliant)
- **Job Qualifications**: Link technicians to job types they're qualified for
- **Mobile App Support**: PIN-based authentication and Firebase token support
- **Scheduling Integration**: Support for hourly/scheduled technicians

## Installation

### From Git Repository (Recommended)

```bash
pip install git+https://github.com/jjulian91/django-technician-management.git
```

For private repositories:
```bash
pip install git+ssh://git@github.com:jjulian91/django-technician-management.git
```

### From Local Directory

```bash
cd /path/to/technician_management
pip install -e .
```

## Requirements

- Django >= 3.2, < 5.0
- Python >= 3.8
- pytz >= 2021.1

### Optional Dependencies

- `django-auditlog` - For audit logging
- `django-phone-field` - For phone number fields
- `emoji` - For emoji validation
- `django-generics-framework` - For enhanced admin interface
- `django-settings-management` - For JobType model
- `django-invoice-management` - For TechnicianDispatchRecord integration

## Configuration

### 1. Add to INSTALLED_APPS

```python
INSTALLED_APPS = [
    # ...
    'technician_management',
    # ...
]
```

### 2. Configure Model Dependencies

The package uses configurable model paths for external dependencies. Set these in your `settings.py`:

```python
# JobType model (optional - for job qualifications)
TECHNICIAN_MANAGEMENT_JOB_TYPE_MODEL = 'settings_management.JobType'

# Invoice/Job models (optional - for job queue)
TECHNICIAN_MANAGEMENT_TECHNICIAN_DISPATCH_RECORD_MODEL = 'invoice_management.TechnicianDispatchRecord'
```

## Models

### Technician
Main technician model with:
- Personal information (name, address, phone)
- Employee ID and SSN (encrypted)
- PIN for mobile app authentication
- Job qualifications (ManyToMany to JobType)
- Permissions (PO entry, invoice creation, payments, HIC execution)
- Schedule flag
- Break tracking configuration

### TechnicianShiftNotes
Shift notes for technicians:
- Technician reference
- Date of shift
- Note text (with emoji validation)

### TechnicianJobQueue
Job queue management:
- Technician reference
- TechnicianDispatchRecord reference
- Authentication object for mobile app
- Current job flag

## Usage

### Creating a Technician

```python
from technician_management.models import Technician
from technician_management.utils.encrypt import sign

technician = Technician.objects.create(
    first_name='John',
    last_name='Doe',
    ssn=sign('123-45-6789'),
    pin=sign('12345'),
    phone_number='555-1234',
    active=True
)
```

### Working with Job Queue

```python
from technician_management.models import Technician, TechnicianJobQueue

technician = Technician.objects.get(pk=1)
current_job = technician.getCurrentJob()
job_queue = technician.getJobQueue()
```

### Break Tracking

```python
from datetime import date

technician = Technician.objects.get(pk=1)
today = date.today()

# Check if meal time is satisfied
meal_status = technician.checkIfMealTimeSatisfied(today)

# Check work time for date
total_time = technician.checkWorkTimeForDate(today)

# Check meal penalties
penalties = technician.checkMealPenalties(today, total_time)
```

## Forms

The package provides forms for all models:

```python
from technician_management.forms import (
    TechnicianForm,
    TechnicianShiftNotesForm,
)
```

## Views

The package provides views for CRUD operations:

```python
from technician_management.views import (
    TechnicianCreate,
    TechnicianUpdate,
    TechnicianListView,
    TechnicianShiftNotesListView,
    TechnicianNoteCreate,
    TechnicianNoteUpdate,
)
```

## Break Management

The package includes CA labor law compliant break tracking:

- **First Break**: Required before 5 hours of work
- **Second Break**: Required before 10 hours of work
- **Standby Breaks**: Automatic tracking of standby time between jobs
- **Meal Penalties**: Calculation of missing meal periods

## Mobile App Integration

Technicians can authenticate using a PIN:

```python
technician = Technician.objects.get(pk=1)
is_valid = technician.checkPin('12345')
```

Firebase tokens are supported for push notifications.

## Migration

After installation, run migrations:

```bash
python manage.py migrate technician_management
```

## License

MIT License

## Repository

https://github.com/jjulian91/django-technician-management

