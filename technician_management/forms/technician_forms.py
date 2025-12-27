"""
Technician Management Forms
"""
from django.forms import (HiddenInput, ModelForm, RadioSelect, IntegerField)
from django.contrib.admin.widgets import FilteredSelectMultiple
from technician_management.models import Technician, TechnicianShiftNotes
from technician_management.utils.encrypt import unsign

# Optional widgets
try:
    from generics_framework.widgets import DatePickerInput
except ImportError:
    try:
        from generics.widgets import DatePickerInput
    except ImportError:
        # Fallback
        from django.forms import DateInput
        DatePickerInput = DateInput


class TechnicianForm(ModelForm):
    titleFyFields = ['first_name', 'last_name']

    pin = IntegerField(
        max_value=99999,
        min_value=10000,
        help_text="Technician pin. Changing this value may require the technician to reinstall the mobile app.",
        label="Technician Pin (used to log into the mobile app)",
        required=True)

    def clean(self):
        cleaned_data = super().clean()
        for field in self.titleFyFields:
            if field in cleaned_data:
                cleaned_data[field] = cleaned_data[field].title()

        return cleaned_data

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        instance = kwargs.get('instance')
        if instance:
            self.initial['ssn'] = unsign(instance.ssn)
            self.initial['pin'] = unsign(instance.pin)
            if user and not user.is_staff:
                self.fields['ssn'].widget = HiddenInput()

        self.fields['last_name'].required = True

    class Meta:
        model = Technician
        fields = '__all__'
        widgets = {
            "job_qualifications": FilteredSelectMultiple(is_stacked=False,
                                                         verbose_name="Job Qualifications",
                                                         attrs={"class": "form-row form-control"}),
            "po_entry": RadioSelect(),
            "invoice": RadioSelect(),
            "payments": RadioSelect()}


class TechnicianShiftNotesForm(ModelForm):

    def __init__(self, *args, **kwargs):
        tech = kwargs.pop('technician', None)
        super().__init__(*args, **kwargs)
        if tech:
            self.fields['technician'].initial = tech
            self.fields['technician'].queryset = Technician.objects.filter(
                pk=tech)
        self.fields['technician'].disabled = True

    class Meta:
        model = TechnicianShiftNotes
        fields = '__all__'
        widgets = {
            'date': DatePickerInput()
        }

