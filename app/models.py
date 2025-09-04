from django.db import models
from django.contrib.auth.models import User

class TimeLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.DateField()  # Removed unique=True
    login_time = models.TimeField(null=True, blank=True)
    logout_time = models.TimeField(null=True, blank=True)
    break_in_time = models.TimeField(null=True, blank=True)
    break_out_time = models.TimeField(null=True, blank=True)
    work_hours = models.DurationField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'date')  # Enforces uniqueness per user-date pair
        # Alternatively (recommended in modern Django):
        # constraints = [
        #     models.UniqueConstraint(fields=['user', 'date'], name='unique_user_date')
        # ]

    def save(self, *args, **kwargs):
        from datetime import datetime

        if self.login_time and self.logout_time and self.break_in_time and self.break_out_time:
            login_dt = datetime.combine(self.date, self.login_time)
            logout_dt = datetime.combine(self.date, self.logout_time)
            break_in_dt = datetime.combine(self.date, self.break_in_time)
            break_out_dt = datetime.combine(self.date, self.break_out_time)

            self.work_hours = (logout_dt - login_dt) - (break_out_dt - break_in_dt)

        super().save(*args, **kwargs)

    def _str_(self):
        return f"{self.user.username} - {self.date}"