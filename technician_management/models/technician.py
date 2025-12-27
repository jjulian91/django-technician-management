"""
Technician Management Models
"""
from django.db import models
from django.utils import timezone
from datetime import datetime, time, timedelta
import os
import json
import pytz

# Optional dependencies
try:
    from auditlog.models import AuditlogHistoryField
except ImportError:
    # Fallback if auditlog not available
    class AuditlogHistoryField(models.TextField):
        pass

try:
    from phone_field import PhoneField
except ImportError:
    # Fallback to CharField if phone_field not available
    PhoneField = models.CharField

# Base models - try generics_framework first, then generics
try:
    from generics_framework.models.generic_models import (
        ListViewModelFunctions, NameAbstract, Address, ReportableMain, BreakModelMixin
    )
except ImportError:
    try:
        from generics.generic_models import (
            ListViewModelFunctions, NameAbstract, Address, ReportableMain, BreakModelMixin
        )
    except ImportError:
        # Minimal fallbacks
        class ListViewModelFunctions:
            pass
        class NameAbstract(models.Model):
            first_name = models.CharField(max_length=100)
            last_name = models.CharField(max_length=100)
            class Meta:
                abstract = True
        class Address(models.Model):
            address = models.CharField(max_length=255, blank=True)
            city = models.CharField(max_length=100, blank=True)
            state = models.ForeignKey('generics.States', on_delete=models.SET_NULL, null=True, blank=True)
            zip_code = models.CharField(max_length=10, blank=True)
            class Meta:
                abstract = True
        class ReportableMain:
            pass
        class BreakModelMixin:
            pass

# Encryption utilities
from technician_management.utils.encrypt import sign, unsign

# Validators
from technician_management.utils.validators import no_emojis

# Enums
from technician_management.utils.enums import BOOL_CHOICES

# Manager
from technician_management.models.technician_manager import technicianManager

# Optional JobType model
try:
    from settings_management.models import JobType
except ImportError:
    try:
        from invoiceManager.models.settings import JobType
    except ImportError:
        JobType = None

# Optional communication functions
try:
    from generics.CommunicationFunctions.texts import dispatchTechnician, sendText
    from generics.CommunicationFunctions.notification import sendNotification
except ImportError:
    def dispatchTechnician(*args, **kwargs):
        pass
    def sendText(*args, **kwargs):
        pass
    def sendNotification(*args, **kwargs):
        pass

# Optional utilities
try:
    from generics.utilities import toUTC
except ImportError:
    def toUTC(dt):
        return dt

# Optional shortcuts
try:
    from technician_management.utils.shortcuts import TECHNICIAN_BUTTONS
except ImportError:
    TECHNICIAN_BUTTONS = []

# Optional DEFAULT_DOMAIN
try:
    from django.conf import settings
    DEFAULT_DOMAIN = getattr(settings, 'DEFAULT_DOMAIN', '')
except:
    DEFAULT_DOMAIN = ''


class Technician(NameAbstract, Address, ListViewModelFunctions, BreakModelMixin):
    active = models.BooleanField(
        default=True, verbose_name="Technician Works Here", choices=BOOL_CHOICES)
    employee_id = models.CharField(max_length=20, verbose_name="Technician Employee ID", unique=True,
                                   help_text="Shows on Payroll", null=True, blank=True)
    pin = models.CharField(
        max_length=100, verbose_name='Pin', unique=True)
    ssn = models.CharField(
        max_length=100, verbose_name='Social Security Number', unique=True, help_text="###-##-####")
    notes = models.TextField(
        verbose_name='Notes about technician (not visible to tech)', blank=True, null=True)
    
    # Job qualifications - use string reference for flexibility
    job_qualifications = models.ManyToManyField(
        'settings_management.JobType', verbose_name='Qualified to complete:', blank=True)
    
    strict = models.BooleanField(verbose_name="Only allow technicians to interact during their scheduled hours",
                                 choices=BOOL_CHOICES, default=False)
    po_entry = models.BooleanField(
        default=False, verbose_name='Can Technician Enter Purchase Order Data', choices=BOOL_CHOICES)
    invoice = models.BooleanField(
        default=False, verbose_name='Can Technician Create and Send Invoices', choices=BOOL_CHOICES)
    hic = models.BooleanField(
        default=False, verbose_name='Can Technician Execute HIC scope of work?', choices=BOOL_CHOICES)
    payments = models.BooleanField(
        default=False, verbose_name='Can Technician Accept Payments', choices=BOOL_CHOICES)
    schedule = models.BooleanField(
        default=False, verbose_name='Does this technician use a schedule/hourly?', choices=BOOL_CHOICES)
    phone_number = PhoneField(
        verbose_name='Technician Mobile Number')
    history = AuditlogHistoryField()
    fire_base_token = models.TextField(editable=False, null=True)
    objects = technicianManager.as_manager()

    class Meta:
        db_table = 'technicians'
        verbose_name = ('Technician')
        constraints = [
            models.UniqueConstraint(
                fields=['first_name', 'last_name', 'ssn'], name='unique tech'),
        ]
        ordering = ['-active', 'first_name', 'last_name']

    class Breaks:
        firstForcedBreak = timedelta(hours=4, minutes=15)
        firstBreakMax = timedelta(hours=5)
        secondForcedBreak = timedelta(hours=9, minutes=15)
        secondBreakMax = timedelta(hours=10)

    class Reportable(ReportableMain):
        reportable = True
        shortcutFK = True
        removedFields = ['fire_base_token', 'pin', 'ssn']
        excludedM2Ms = ['technicianjobqueue', 'recallchargebacks', 'payperiod',
                        'technicianschedule', 'technicianpayperiod', 'techniciantimeclock', 'technicianmeetings']
        name = ['first_name', 'last_name']

    def checkPin(self, pin):
        while len(str(pin)) < 5:
            pin = '0' + str(pin)
        return unsign(self.pin) == str(pin)

    def onJob(self, item):
        return self.technicianjobqueue_set.exclude(technician_dispatch_record=item).filter(current_job=True).exists()

    def checkQueuePositions(self, item):
        # check for a job in progress that isn't finished -- if it exists no need to juggle
        if not self.technicianjobqueue_set.filter(current_job=True,
                                                  technician_dispatch_record__drive_start__isnull=False).exists():
            if self.technicianjobqueue_set.filter(
                    current_job=True,
                    technician_dispatch_record__job_start_time__gt=item.job_start_time).exists():
                self.technicianjobqueue_set.filter(
                    current_job=True,
                    technician_dispatch_record__job_start_time__gt=item.job_start_time).update(
                    current_job=False)
                self.technicianjobqueue_set.filter(
                    technician_dispatch_record=item).update(current_job=True)

    def sendAlert(self, alert):
        if os.getenv('DEBUG') == 'True':
            print(self.phone_number, alert)
        elif (self.fire_base_token is None):
            sendText(self.phone_number, alert)
        else:
            sendNotification(self.fire_base_token, "Job Change!", alert, None)

    def dispatchNextJob(self):
        nextJob = self.technicianjobqueue_set.filter(technician_dispatch_record__end__isnull=True,
                                                     technician_dispatch_record__accepted=True).order_by(
            'technician_dispatch_record__job_start_time').first()
        if nextJob:
            self.technicianjobqueue_set.filter(
                id=nextJob.id).update(current_job=True)
            if nextJob.technician_dispatch_record.accepted:
                nextJob.authentication_object.updateURLParams(
                    'job-start-drive', {'pk': nextJob.technician_dispatch_record.id})
            dispatchTechnician(nextJob.authentication_object.createURL(
                self.id), nextJob.technician_dispatch_record)

    def getJobsForDate(self, date: datetime.date):
        try:
            minDate = datetime.combine(
                date, time.min)
            minDate = toUTC(minDate)
            maxDate = datetime.combine(
                date, time.max)
            maxDate = toUTC(maxDate)

            driveDateQuery = models.Q(drive_start__range=[minDate, maxDate])
            endDateQuery = models.Q(end__range=[minDate, maxDate])
            return self.techniciandispatchrecord_set.filter(models.Q(endDateQuery | driveDateQuery)).order_by('start')
        except:
            return self.techniciandispatchrecord_set.none()

    def getSVJobsForReport(self, startDate: datetime.date, endDate: datetime.date):
        try:
            return self.techniciandispatchrecord_set.filter(
                invoice__deferredinvoices__deferred_date_removed__lte=endDate,
                invoice__deferredinvoices__deferred_date_removed__gte=startDate,
                invoice__deferredinvoices__deferred_date__lt=startDate)
        except:
            return self.techniciandispatchrecord_set.none()

    @classmethod
    def getSearchFields(self):
        return super().getSearchFields() + ['ssn']

    @classmethod
    def getListOfHeaders(self):
        return ['first_name', 'last_name', 'phone_number']

    def all_buttons(self):
        try:
            from technician_management.utils.shortcuts import TECHNICIAN_BUTTONS
            return self.buttonsFromDict(TECHNICIAN_BUTTONS)
        except:
            return []

    def __str__(self) -> str:
        if self.active:
            try:
                searchParams = models.Q(
                    accepted=True,
                    dispatch_date=timezone.localdate(),
                    end__isnull=True)
                allRecords = self.techniciandispatchrecord_set.filter(
                    searchParams)
                currentJob = self.technicianjobqueue_set.filter(current_job=True)
                name = getattr(self, 'name', f'{self.first_name} {self.last_name}')
                returnString = f'{name}'
            nextJob = None
            if currentJob:
                currentJob = currentJob.first().technician_dispatch_record
                time = currentJob.estimated_completion_time
                if time:
                    time = time.replace(
                        tzinfo=pytz.timezone("America/Los_Angeles"))
                    returnString = f'{returnString} ETA: {time}'
                    nextJob = allRecords.order_by('job_start_time').exclude(
                        id=currentJob.id).values_list(
                        'job_start_time', flat=True)
            if not nextJob:
                nextJob = allRecords.order_by('job_start_time').values_list(
                    'job_start_time', flat=True)

            if nextJob:
                nextJobs = ', '.join([job.strftime("%H:%M")
                                     for job in nextJob])
                returnString = f'{returnString} Next: {nextJobs}'
            return returnString
        name = getattr(self, 'name', f'{self.first_name} {self.last_name}')
        return f"**No Longer Works Here** - {name}"

    def save(self):
        self.ssn = sign(self.ssn)
        if len(self.pin) == 5:
            self.pin = sign(self.pin)
        super().save()

    def getJobQueue(self):
        return self.technicianjobqueue_set.filter(
            technician_dispatch_record__accepted=True,
            technician_dispatch_record__drive_start__isnull=True).exclude(
                current_job=True).order_by(
                    'technician_dispatch_record__dispatch_date',
                    'technician_dispatch_record__job_start_time').distinct()

    def getCurrentJob(self):
        try:
            return self.technicianjobqueue_set.get(current_job=True,
                                                   technician_dispatch_record__accepted__isnull=False,
                                                   technician_dispatch_record__accepted=True)
        except (self.technicianjobqueue_set.field.model.MultipleObjectsReturned,
                self.technicianjobqueue_set.field.model.DoesNotExist):
            NewCurrent = self.technicianjobqueue_set.filter(current_job=True,
                                                            technician_dispatch_record__accepted=True).order_by(
                'technician_dispatch_record__job_start_time').first()
            if NewCurrent:
                self.technicianjobqueue_set.exclude(
                    id=NewCurrent.id).update(current_job=False)
                return NewCurrent
            else:
                NewCurrent = self.technicianjobqueue_set.filter(technician_dispatch_record__accepted=True).order_by(
                    'technician_dispatch_record__job_start_time').first()
                if NewCurrent:
                    self.technicianjobqueue_set.filter(
                        id=NewCurrent.id).update(current_job=True)
                    return NewCurrent
            return None

    def getJobOffers(self):
        return self.technicianjobqueue_set.filter(technician_dispatch_record__accepted__isnull=True)

    def getExistingURL(self):
        return self.technicianjobqueue_set.get(
            current_job=True).authentication_object.createURL(
            self.id)

    def checkWorkTimeForDate(self, date):
        jobs = self.getJobsForDate(date)
        totalTime = timedelta(0)
        for j in jobs:
            totalTime += getattr(j, 'total_time', timedelta(0))
        
        try:
            meetings = self.technicianmeetings_set.filter(date=date)
            for m in meetings:
                totalTime += getattr(m, 'totalTime', timedelta(0))
        except:
            pass

        return totalTime

    def getMeetingsForDate(self, date):
        try:
            return self.technicianmeetings_set.filter(date=date)
        except:
            return []

    def checkIfMealTimeSatisfied(self, date, totalTimeWorked=None):
        if not totalTimeWorked:
            totalTimeWorked = self.checkWorkTimeForDate(date)
        try:
            mealPeriodsLoggedForDate = self.break_set.filter(
                date=date, meal_period=True).count()
        except:
            mealPeriodsLoggedForDate = 0
        # CA Law, meal must be taken before 5 hours of work
        oneBreakNeeded = self.Breaks.firstForcedBreak <= totalTimeWorked <= self.Breaks.firstBreakMax
        # CA Law, 2nd meal must be taken before 10 hours of work
        twoBreaksNeeded = self.Breaks.secondForcedBreak <= totalTimeWorked <= self.Breaks.secondBreakMax
        if oneBreakNeeded:
            if mealPeriodsLoggedForDate >= 1:
                return False
            return 1
        elif twoBreaksNeeded:
            if mealPeriodsLoggedForDate >= 2:
                return False
            return 2 - mealPeriodsLoggedForDate
        elif date != timezone.localdate():
            if totalTimeWorked > self.Breaks.secondBreakMax:
                return False
        return False

    def onBreak(self, date):
        try:
            return self.break_set.filter(
                date=date, end_time__gte=timezone.now()).exists()
        except:
            return False

    def breakEndTime(self, date):
        try:
            breakTime = self.break_set.filter(
                date=date, end_time__gte=timezone.now()).first()
            if not breakTime:
                return None
            return timezone.localtime(breakTime.end_time).strftime('%m/%d/%y %H:%M:%S')
        except:
            return None

    def setStandByBreak(self, date):
        try:
            jobs = self.getJobsForDate(date).exclude(
                end__isnull=True).order_by('-end')

            if jobs.exists():
                lastJob = jobs.first()
                currentStandbyTime = timezone.now()-lastJob.end

                if currentStandbyTime > timedelta(minutes=1) and currentStandbyTime < timedelta(hours=7):
                    if not self.break_set.filter(date=date, end_time__isnull=True).exists():
                        self.break_set.update_or_create(date=date,
                                                        stand_by=True,
                                                        start_time=lastJob.end)
                    totalTimeWorked = self.checkWorkTimeForDate(date)

                    self._checkBreakForCutOff(date, totalTimeWorked)
        except:
            pass

    def _checkBreakForCutOff(self, date, totalTimeWorked):
        try:
            currentBreakTime = self.break_set.filter(
                date=date, end_time__isnull=True)
            if currentBreakTime.exists():
                cutoff = self._getCutoffTime(totalTimeWorked)
                currentBreak = currentBreakTime.first()
                mealsNeeded = self.checkIfMealTimeSatisfied(date, totalTimeWorked)

                if cutoff and getattr(currentBreak, 'totalTime', timedelta(0)) >= cutoff and mealsNeeded:
                    currentBreak.end_time = (currentBreak.start_time +
                                             timedelta(minutes=30))
                    currentBreak.meal_period = True
                else:
                    currentBreak.end_time = timezone.now()
                currentBreak.save()
        except:
            pass

    def checkMealPenalties(self, date, totalTimeWorked):
        try:
            mealPeriodsLoggedForDate = self.break_set.filter(
                date=date, meal_period=True).count()
            jobsForDate = self.getJobsForDate(date)
            manualBreaks = [int(getattr(x, 'break_time', 0))
                            for x in jobsForDate if int(getattr(x, 'break_time', 0)) > 30]
            mealPeriodsLoggedForDate += len(manualBreaks)
            if totalTimeWorked > self.Breaks.secondBreakMax:
                if mealPeriodsLoggedForDate < 2:
                    return 2 - mealPeriodsLoggedForDate
            elif totalTimeWorked > self.Breaks.firstBreakMax:
                if mealPeriodsLoggedForDate < 1:
                    return 1 - mealPeriodsLoggedForDate
            return 0
        except:
            return 0

    def _getCutoffTime(self, totalTimeWorked):
        if totalTimeWorked < self.Breaks.firstForcedBreak:
            if totalTimeWorked > timedelta(hours=4):
                return timedelta(minutes=5)
            elif totalTimeWorked > timedelta(hours=3, minutes=30):
                return timedelta(minutes=10)
            elif totalTimeWorked > timedelta(hours=3):
                return timedelta(minutes=15)
            elif totalTimeWorked > timedelta(hours=2, minutes=30):
                return timedelta(minutes=20)
            else:
                return timedelta(minutes=25)
        elif totalTimeWorked < self.Breaks.secondForcedBreak:
            if totalTimeWorked > timedelta(hours=2):
                return timedelta(minutes=5)
            elif totalTimeWorked > timedelta(hours=2):
                return timedelta(minutes=10)
            elif totalTimeWorked > timedelta(hours=2):
                return timedelta(minutes=15)
            elif totalTimeWorked > timedelta(hours=2):
                return timedelta(minutes=20)
            else:
                return timedelta(minutes=25)
        return None

    def getMealBreaksForDay(self, date):
        try:
            return self.break_set.filter(date=date,
                                         meal_period=True,
                                         dispatch_record__isnull=True)
        except:
            return []


class TechnicianShiftNotes(models.Model, ListViewModelFunctions):
    technician = models.ForeignKey(
        Technician, verbose_name='Technician', on_delete=models.CASCADE)
    date = models.DateField(verbose_name='Date of shift')
    note = models.TextField(
        verbose_name='Technician Notes', validators=[no_emojis])
    history = AuditlogHistoryField()

    @classmethod
    def getListOfHeaders(self):
        return ['technician__first_name', 'technician__last_name', 'date']

    class Meta:
        db_table = 'tech_shift_notes'
        verbose_name = 'Technician Shift Note'
        verbose_name_plural = 'Technician Shift Notes'


class TechnicianJobQueue(models.Model, ListViewModelFunctions):
    technician = models.ForeignKey(Technician, on_delete=models.CASCADE)
    
    # Optional dependency on invoice_management
    try:
        from invoice_management.models import TechnicianDispatchRecord
        technician_dispatch_record = models.ForeignKey(
            TechnicianDispatchRecord, on_delete=models.CASCADE)
    except ImportError:
        technician_dispatch_record = models.ForeignKey(
            'invoice_management.TechnicianDispatchRecord', on_delete=models.CASCADE)
    
    # Optional dependency on generics authenticator
    try:
        from generics.authenticatorredirect import AuthenticatorRedirect
        authentication_object = models.ForeignKey(
            AuthenticatorRedirect, on_delete=models.CASCADE)
    except ImportError:
        authentication_object = models.ForeignKey(
            'generics.authenticatorredirect', on_delete=models.CASCADE)
    
    current_job = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.technician_dispatch_record.__str__()}'

    def toJSON(self):
        record = self.technician_dispatch_record
        baseDict = {'url': self.authentication_object.createURL(self.technician.id),
                    "job_info": f'{record.dispatch_date} {record.job_start_time} {record.__str__(),}',
                    }
        if DEFAULT_DOMAIN == "demo.autoops.pro":
            baseDict.update({"id": record.id})
            if record.start and not record.end and not record.onPORun:
                baseDict.update(
                    {'geofence': record.invoice.property.full_address})
        return json.dumps(baseDict)

    def toEditedJSON(self):
        jobInfoStr = f'{self.technician_dispatch_record.dispatch_date} '
        jobInfoStr += f'{self.technician_dispatch_record.job_start_time} '
        jobInfoStr += f'Job #{self.technician_dispatch_record.invoice.id} '
        jobInfoStr += f'City: {self.technician_dispatch_record.invoice.property.city}'
        return json.dumps({'url': self.authentication_object.createURL(self.technician.id),
                          "job_info": jobInfoStr})

    class Meta:
        db_table = 'technician_job_queue'
        verbose_name = "Technician Job Queue"
        verbose_name_plural = "Technician Job Queue"

