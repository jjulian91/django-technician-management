"""
Technician Manager - Custom QuerySet
"""
from django.db.models import QuerySet


class technicianManager(QuerySet):

    def active(self, order_by='first_name'):
        return self.filter(active=True).order_by(order_by, '-id')

