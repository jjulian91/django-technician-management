from django.contrib import admin
from .models import Technician, TechnicianShiftNotes, TechnicianJobQueue

# Register your models here.
admin.site.register(Technician)
admin.site.register(TechnicianShiftNotes)
admin.site.register(TechnicianJobQueue)

