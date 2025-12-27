"""
Technician Management Views
"""
from django.views.generic.edit import CreateView, UpdateView
from django.urls import reverse_lazy
from technician_management.models import Technician, TechnicianShiftNotes
from technician_management.forms import technician_forms
from technician_management.utils.encrypt import sign

# Optional dependencies
try:
    from generics_framework.views.generic_views import GenericListView, TemplateViewOverride, GenericEditView, WorkFlowView
except ImportError:
    try:
        from generics.views.generic_views import GenericListView, TemplateViewOverride, GenericEditView, WorkFlowView
    except ImportError:
        # Fallback to Django's generic views
        from django.views.generic import ListView, TemplateView, CreateView as BaseCreateView, UpdateView as BaseUpdateView
        GenericListView = ListView
        TemplateViewOverride = TemplateView
        GenericEditView = object
        WorkFlowView = object


class TechnicianCreate(TemplateViewOverride, GenericEditView, CreateView):
    model = Technician
    form_class = technician_forms.TechnicianForm
    success_url = reverse_lazy('technicians')

    def form_valid(self, form):
        if form.is_valid():
            if Technician.objects.filter(ssn=sign(form.cleaned_data['ssn'])).exists():
                form.add_error('ssn', "A technician with this SSN already exists!")
                return super().form_invalid(form)
            return super().form_valid(form)
        return super().form_invalid(form)


class TechnicianUpdate(TemplateViewOverride, GenericEditView, UpdateView):
    model = Technician
    form_class = technician_forms.TechnicianForm
    success_url = reverse_lazy('technicians')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs.update({'user': self.request.user})
        return kwargs


class TechnicianListView(GenericListView):
    model = Technician

    def getTableName(self):
        return 'Technician List'

    def getSubHeader(self):
        return ''

    def getCreateButton(self):
        return 'Technician'


class TechnicianShiftNotesListView(GenericListView, WorkFlowView):
    model = TechnicianShiftNotes

    def getTableName(self):
        return 'Technician shift notes'

    def getSubHeader(self):
        return 'Notes for technician behavior/performance'

    def getHREF(self):
        return super().getHREF(reverse_lazy('technician_shift_note_create', kwargs={'technician':
                                                                                self.kwargs.get('technician')}))

    def getCreateButton(self):
        return 'shift note'

    def get_queryset(self, **kwargs):
        qs = super().get_queryset(**kwargs)
        return qs.filter(technician_id=self.kwargs.get('technician'))


class TechnicianNoteCreate(WorkFlowView, TemplateViewOverride, GenericEditView, CreateView):
    model = TechnicianShiftNotes
    form_class = technician_forms.TechnicianShiftNotesForm

    def getTitle(self):
        return 'Technician Shift Note'

    def get_success_url(self):
        return reverse_lazy('technician_shift_note', kwargs={
            'technician': self.kwargs.get('technician')})


class TechnicianNoteUpdate(TemplateViewOverride, GenericEditView, UpdateView):
    model = TechnicianShiftNotes
    form_class = technician_forms.TechnicianShiftNotesForm

    def get_success_url(self):
        return reverse_lazy('technician_shift_note', kwargs={
            'technician': self.object.technician})

    def getTitle(self):
        return 'Technician Shift Note'

