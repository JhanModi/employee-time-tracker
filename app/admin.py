from django.contrib import admin
from .models import TimeLog

@admin.register(TimeLog)
class TimeLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'date', 'login_time', 'logout_time', 'break_in_time', 'break_out_time', 'work_hours')
    list_filter = ('user', 'date')
    readonly_fields = ('work_hours',)
